#!/usr/bin/env python3
"""
KopiumAgent — the tau2 marshal, nothing more.

The agent is bench/tau-agent.k (Koru): it owns the model call, the
transcript, the prompt, the gate, retries, and usage accounting. This file
is the in-process shim tau2 requires; it copies lines.

  in : {"kind":"init","policy":...} once, then
       {"kind":"user","text":...} for a UserMessage,
       {"kind":"result","id":...,"content":...} per ToolMessage.
  out: exactly one line per generate_next_message —
       {"kind":"say","text":...,"usage":{...},"cost":X|null} or
       {"kind":"call","id":...,"name":...,"arguments":{...}, ...}

A dead process, EOF, or a malformed line raises. There is no fallback reply:
if the wire is broken the run is broken.
"""

from __future__ import annotations

import json
import os
import select
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import Optional

from tau2.agent.base_agent import HalfDuplexAgent
from tau2.data_model.message import (
    AssistantMessage,
    Message,
    UserMessage,
    ToolCall,
    ToolMessage,
    MultiToolMessage,
)
from tau2.environment.toolkit import Tool

from guide_engine import GuideEngine

HERE = Path(__file__).parent

# A silent wire is a wedged wire: a dead agent whose stdout stays open (a
# grandchild inheriting the fd) blocks a bare readline() forever — measured
# 2026-09-28 when one such hang wedged a whole sweep in as_completed. A
# streamed model call may legitimately take minutes between turns, so the
# bound is generous; beyond it the run fails loudly instead of hanging.
READ_TIMEOUT_S = 900.0


# ============================================================================
# REASONING BRIDGE — experimental, best-effort, backwards-compatible.
#
# Reasoning-first models (deepseek-reasoner, Muse) emit substance in the
# response's reasoning_content / reasoning field and return EMPTY or thin
# content. Measured 2026-11-30 (/tmp/pro-t7.log): a deepseek-reasoner run
# died at step 32 to `AssistantMessage must have either content or
# tool_calls` — the harness starves an entire model class.
#
# The bridge is the kopium-native fold: when starvation is detected, the
# reasoning tail is folded into a `note(text: "...")` wire line — reasoning
# lands in the observer lane where reasoning belongs — and whatever real
# content the model emitted rides intact ahead of it. Real content is never
# overwritten or discarded.
#
# Gate: activates ONLY when reasoning fields are present AND content is
# empty/thin. Models that emit normal content (deepseek-chat, gpt-4o-mini,
# Inkling) pass through byte-identical. KOPIUM_REASONING_BRIDGE=off
# disables entirely. Default: on.
#
# Architectural note (measured 2026-11-30, zero-spend): in the live harness
# the chat-completions stream is read inside the Koru agent binary —
# handle-delta in tau-agent.k reads `delta.content` and drops
# `reasoning_content` — so the extraction point for live activation is the
# Koru transport. This module is the universal, provider-variant-tolerant
# transform that path (or any Python transport) calls; probe_bridge.py
# verifies it against synthetic fixtures with no live API calls.
# ============================================================================

# Reasoning is prose; the tail carries the conclusion the model was heading
# for when the budget or the channel split cut it off. 1500 chars ≈ the
# last few paragraphs — enough to reconstruct intent, small enough that the
# observer lane is not flooded.
REASONING_TAIL_CAP = 1500

# "Thin" content: the model emitted something, but not enough to carry a
# real wire turn. Tunable — the honest signal is that reasoning vastly
# outweighs content, but a length floor is the simple first cut.
THIN_CONTENT_CHARS = 120

BRIDGE_ENV = "KOPIUM_REASONING_BRIDGE"

bridge_activation_count = 0


def _bridge_enabled() -> bool:
    return os.environ.get(BRIDGE_ENV, "on").strip().lower() not in ("off", "0", "false")


def extract_reasoning(message: dict) -> Optional[str]:
    """Provider-variant-tolerant reasoning extraction.

    OpenRouter/deepseek: `reasoning_content` (string). Some providers:
    `reasoning` as a bare string, or as an object carrying content/text.
    """
    if not isinstance(message, dict):
        return None
    rc = message.get("reasoning_content")
    if isinstance(rc, str) and rc.strip():
        return rc
    r = message.get("reasoning")
    if isinstance(r, str) and r.strip():
        return r
    if isinstance(r, dict):
        for key in ("content", "text"):
            v = r.get(key)
            if isinstance(v, str) and v.strip():
                return v
    return None


def _koru_escape(text: str) -> str:
    """Escape prose for embedding inside a koru wire string literal.

    The wire parser resolves the model's escapes to real bytes
    (tau_wire.kz:713 — JSON-style escapes), so this is the inverse: the
    minimal set that keeps the literal one-line and unambiguous.
    """
    out = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        else:
            out.append(ch)
    return "".join(out)


def fold_reasoning_note(reasoning: str) -> str:
    """The observer-lane wire line: reasoning tail inside note(text: ...)."""
    tail = reasoning[-REASONING_TAIL_CAP:] if len(reasoning) > REASONING_TAIL_CAP else reasoning
    return f'note(text: "{_koru_escape(tail)}")'


def bridge_wire_text(content: Optional[str], reasoning: Optional[str],
                     model: str = "") -> tuple[str, bool]:
    """The kopium-native fold, on assembled reply text.

    Returns (wire_text, activated). Passthrough — byte-identical content,
    activated=False — unless reasoning is present AND content is empty or
    thin. Never overwrites or discards real content: thin content rides
    intact ahead of the appended note line.
    """
    if not _bridge_enabled() or not reasoning or not reasoning.strip():
        return (content or "", False)
    body = (content or "").strip()
    empty = not body
    thin = not empty and len(body) < THIN_CONTENT_CHARS
    if not empty and not thin:
        return (content or "", False)

    global bridge_activation_count
    bridge_activation_count += 1
    note = fold_reasoning_note(reasoning)
    folded = min(len(reasoning), REASONING_TAIL_CAP)
    kind = "empty" if empty else "thin"
    print(
        f"[reasoning-bridge] activated kind={kind} model={model or 'unknown'} "
        f"reasoning_len={len(reasoning)} folded={folded} content_len={len(body)}",
        file=sys.stderr,
    )
    if empty:
        return (note, True)
    return (f"{content}\n{note}", True)


def bridge_chat_completion(resp: dict) -> dict:
    """The universal response-path entry: a parsed chat-completions response
    in, a response out whose message content carries the folded wire text.

    Untriggered responses pass through untouched — the same object, no copy,
    no mutation. Triggered responses return a shallow copy chain so the
    caller's original fixture is never mutated either.
    """
    if not _bridge_enabled() or not isinstance(resp, dict):
        return resp
    try:
        message = resp["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        return resp
    reasoning = extract_reasoning(message)
    content = message.get("content")
    wire, activated = bridge_wire_text(
        content if isinstance(content, str) else "",
        reasoning,
        model=str(resp.get("model") or ""),
    )
    if not activated:
        return resp
    out = dict(resp)
    choices = list(resp["choices"])
    choice = dict(choices[0])
    msg = dict(message)
    msg["content"] = wire
    choice["message"] = msg
    choices[0] = choice
    out["choices"] = choices
    return out



class KopiumAgentState:
    """tau2 requires a state object; the conversation lives in Koru."""

    def __init__(self, messages: list[Message]):
        self.messages = messages


class KopiumAgent(HalfDuplexAgent[KopiumAgentState]):
    """Half-duplex marshal to the Koru agent process."""

    def __init__(
        self,
        tools: list[Tool],
        domain_policy: str,
        domain: str = "airline",
        gate_binary: Optional[Path] = None,
        llm: str = "unset/no-default-model",
        llm_args: Optional[dict] = None,
    ):
        super().__init__(tools=tools, domain_policy=domain_policy)
        self.domain = domain
        self.binary = Path(gate_binary) if gate_binary else HERE / "tau-agent-binary"
        # Reaches the binary as KOPIUM_MODEL in the spawned env — the agent
        # model is the litellm slug minus its "openrouter/" provider prefix.
        self.llm = llm
        self.call_count = 0
        self._proc: Optional[subprocess.Popen] = None
        self._buf = b""
        self.guide_engine = GuideEngine(self.binary.parent / "guide_table.txt")

    # ------------------------------------------------------------ the pipe
    def _ensure_proc(self) -> subprocess.Popen:
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        if self._proc is not None:
            raise RuntimeError(
                f"kopium agent exited (rc={self._proc.returncode}) before init"
            )
        if not self.binary.exists():
            raise FileNotFoundError(
                f"kopium agent binary missing: {self.binary} "
                f"(build with `koruc tau-agent.k` in {HERE})"
            )
        # bufsize=0: raw unbuffered stdout so _recv owns the bytes itself —
        # a select() on the fd then answers "will this read ever finish".
        self._proc = subprocess.Popen(
            [str(self.binary)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            cwd=HERE,
            bufsize=0,
            env={
                **os.environ,
                "KOPIUM_MODEL": self.llm.removeprefix("openrouter/"),
                # separate transport key from the user-sim's OpenRouter key:
                # KOPIUM_TRANSPORT_KEY overrides what the wire sends as Bearer
                **({"OPENROUTER_API_KEY": os.environ["KOPIUM_TRANSPORT_KEY"]}
                   if os.environ.get("KOPIUM_TRANSPORT_KEY") else {}),
            },
        )
        self._send({"kind": "init", "policy": self.domain_policy, "guide_layer": True})
        return self._proc

    def _send(self, obj: dict) -> None:
        assert self._proc is not None and self._proc.stdin is not None
        self._proc.stdin.write(json.dumps(obj).encode() + b"\n")
        self._proc.stdin.flush()

    def _readline(self) -> bytes:
        assert self._proc is not None and self._proc.stdout is not None
        fd = self._proc.stdout.fileno()
        deadline = time.monotonic() + READ_TIMEOUT_S
        while True:
            nl = self._buf.find(b"\n")
            if nl >= 0:
                line, self._buf = self._buf[:nl], self._buf[nl + 1:]
                return line
            if self._proc.poll() is not None:
                r, _, _ = select.select([fd], [], [], 0)
                if not r:
                    return b""
            else:
                r, _, _ = select.select(
                    [fd], [], [], max(0.0, deadline - time.monotonic()))
                if not r:
                    raise RuntimeError(
                        f"kopium agent silent for {READ_TIMEOUT_S:.0f}s — "
                        "the wire is wedged, not slow"
                    )
            chunk = os.read(fd, 65536)
            if not chunk:
                line, self._buf = self._buf, b""
                return line
            self._buf += chunk

    def _answer_guide_context(self, obj: dict) -> None:
        """Render and return the guide batch for one structured wire event."""
        guides = self.guide_engine.guides_for_context(obj)
        for guide in guides:
            self._send({"kind": "guide", "key": guide.key, "text": guide.text})
        self._send({"kind": "guide-end", "seq": obj.get("seq", 0)})

    def _recv(self) -> dict:
        assert self._proc is not None and self._proc.stdout is not None
        while True:
            line = self._readline().decode("utf-8", errors="replace")
            rc = self._proc.poll()
            if not line:
                raise RuntimeError(
                    f"kopium agent produced no output (process rc={rc}); "
                    "stderr above is the wire's own account"
                )
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise RuntimeError(f"kopium agent emitted a non-JSON line: {line!r}") from e
            if not isinstance(obj, dict):
                raise RuntimeError(f"kopium agent emitted a malformed line: {line!r}")
            if obj.get("kind") == "guide-context":
                self._answer_guide_context(obj)
                continue
            if obj.get("kind") not in ("say", "call"):
                raise RuntimeError(f"kopium agent emitted a malformed line: {line!r}")
            return obj

    # ------------------------------------------------------------ the turn
    def get_init_state(
        self, message_history: Optional[list[Message]] = None
    ) -> KopiumAgentState:
        return KopiumAgentState(messages=list(message_history) if message_history else [])

    def generate_next_message(
        self, message: UserMessage, state: KopiumAgentState
    ) -> tuple[AssistantMessage, KopiumAgentState]:
        self.call_count += 1
        proc = self._ensure_proc()
        assert proc.stdin is not None

        if isinstance(message, MultiToolMessage):
            for tm in message.tool_messages:
                self._send({"kind": "result", "id": tm.id or "",
                            "content": tm.content or "",
                            "error": bool(tm.error)})
        elif isinstance(message, ToolMessage):
            self._send({"kind": "result", "id": message.id or "",
                        "content": message.content or "",
                        "error": bool(message.error)})
        elif isinstance(message, UserMessage):
            self._send({"kind": "user", "text": message.content or ""})
        else:
            raise TypeError(f"kopium marshal cannot carry {type(message).__name__}")

        obj = self._recv()
        usage = obj.get("usage")
        cost = obj.get("cost")
        if obj["kind"] == "say":
            out = AssistantMessage.text(obj["text"], usage=usage, cost=cost)
        else:
            out = AssistantMessage(
                role="assistant",
                content=None,
                tool_calls=[ToolCall(
                    id=obj["id"], name=obj["name"],
                    arguments=obj.get("arguments") or {},
                )],
                usage=usage,
                cost=cost,
            )
        state.messages.append(out)
        return out, state

    def stop(
        self,
        message: Optional[Message] = None,
        state: Optional[KopiumAgentState] = None,
    ) -> None:
        """EOF on stdin is the conversation-over signal."""
        if self._proc is None:
            return
        if self._proc.stdin is not None and self._proc.poll() is None:
            with suppress(BrokenPipeError):
                self._proc.stdin.close()
        try:
            self._proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()
        self._proc = None
