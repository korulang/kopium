#!/usr/bin/env python3
"""probe_bridge.py — zero-spend verification of the reasoning bridge.

Feeds synthetic chat-completions response fixtures through the marshal's
response-handling path (kopium_agent.bridge_chat_completion /
bridge_wire_text). No live API calls — every fixture is authored here.

  (a) empty content + reasoning present  -> note-folded output, no crash
  (b) normal content + no reasoning      -> byte-identical passthrough
  (c) thin content + reasoning           -> content preserved + note added
  (d) bridge disabled via env            -> original starvation passthrough

Run: python3 bench/probe_bridge.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import kopium_agent as ka


def fixture(content, reasoning_field=None, reasoning_value=None, model="deepseek-reasoner"):
    msg = {"role": "assistant", "content": content}
    if reasoning_field is not None:
        msg[reasoning_field] = reasoning_value
    return {
        "id": "chatcmpl-synthetic",
        "model": model,
        "choices": [{"index": 0, "message": msg, "finish_reason": "stop"}],
    }


LONG_REASONING = (
    "Let me think through this cancellation. The user has two reservations, "
    "XEHM4B and 59XX6W. Both need verification before any mutation. "
    "I should call get-reservation-details on each first, because the wire "
    "refuses cancel-reservation with unverified facts. " * 30
    + "Final plan: verify both, confirm with the user, then cancel both."
)


def check(name: str, ok: bool, detail: str) -> bool:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    return ok


def main() -> int:
    passed = True
    os.environ.pop(ka.BRIDGE_ENV, None)  # default-on for a/b/c

    print("== (a) empty content + reasoning_content present ==")
    fa = fixture("", "reasoning_content", LONG_REASONING)
    out = ka.bridge_chat_completion(fa)
    wire = out["choices"][0]["message"]["content"]
    passed &= check("activated", wire != "", f"wire carries {len(wire)} chars (was empty)")
    passed &= check("note-folded", wire.startswith('note(text: "'), wire[:60] + "...")
    passed &= check("tail-capped",
                    len(wire) < ka.REASONING_TAIL_CAP + 40,
                    f"reasoning_len={len(LONG_REASONING)} wire_len={len(wire)} cap={ka.REASONING_TAIL_CAP}")
    passed &= check("tail-is-the-end", "then cancel both." in wire,
                    "the reasoning's final sentence survives the tail cut")
    passed &= check("fixture-unmutated", fa["choices"][0]["message"]["content"] == "",
                    "original fixture content still empty")

    print("== (a2) empty content + `reasoning` bare-string variant ==")
    fa2 = fixture(None, "reasoning", "short reasoning: verify first, then act.")
    wire2 = ka.bridge_chat_completion(fa2)["choices"][0]["message"]["content"]
    passed &= check("variant-folded", wire2.startswith('note(text: "'), wire2[:70])

    print("== (a3) empty content + `reasoning` object variant ==")
    fa3 = fixture(None, "reasoning", {"content": "object-shaped reasoning payload."})
    wire3 = ka.bridge_chat_completion(fa3)["choices"][0]["message"]["content"]
    passed &= check("object-variant-folded", "object-shaped reasoning payload." in wire3, wire3[:70])

    print("== (b) normal content + no reasoning ==")
    program = ('get-reservation-details(reservation_id: "XEHM4B")\n'
               '    | found r1 |> say(text: "I have the details.")\n'
               '    | missing m |> say(text: "Not found.")\n'
               '    | error e |> say(text: "Error.")   -- padding to clear the thin gate')
    assert len(program.strip()) >= ka.THIN_CONTENT_CHARS
    fb = fixture(program)
    outb = ka.bridge_chat_completion(fb)
    passed &= check("same-object", outb is fb, "passthrough returns the fixture object itself")
    passed &= check("byte-identical",
                    outb["choices"][0]["message"]["content"] == program,
                    "content unchanged")

    print("== (b2) normal content + reasoning present but content NOT thin ==")
    fb2 = fixture(program, "reasoning_content", LONG_REASONING)
    outb2 = ka.bridge_chat_completion(fb2)
    passed &= check("no-fold-on-full-content", outb2 is fb2,
                    "reasoning alone does not trigger the gate")

    print("== (c) thin content + reasoning ==")
    thin = 'say(text: "one moment")'
    fc = fixture(thin, "reasoning_content", LONG_REASONING)
    outc = ka.bridge_chat_completion(fc)
    wirec = outc["choices"][0]["message"]["content"]
    passed &= check("content-preserved", wirec.startswith(thin), "original content intact at the head")
    passed &= check("note-appended", '\nnote(text: "' in wirec, "note line appended after content")
    passed &= check("no-overwrite", wirec.count(thin) == 1, "real content neither overwritten nor duplicated")

    print("== (c2) text-level entry: bridge_wire_text ==")
    w, act = ka.bridge_wire_text("", LONG_REASONING, model="muse")
    passed &= check("wire-text-empty", act and w.startswith("note(text:"), f"activated={act}")
    w, act = ka.bridge_wire_text(program, None)
    passed &= check("wire-text-passthrough", not act and w == program, f"activated={act}")

    print("== (d) bridge disabled via env ==")
    os.environ[ka.BRIDGE_ENV] = "off"
    fd = fixture("", "reasoning_content", LONG_REASONING)
    outd = ka.bridge_chat_completion(fd)
    passed &= check("disabled-passthrough", outd is fd,
                    "starvation shape passes through untouched — original behavior")
    passed &= check("disabled-content-still-empty",
                    outd["choices"][0]["message"]["content"] == "",
                    "empty stays empty (the starvation the bridge exists for)")
    os.environ.pop(ka.BRIDGE_ENV)

    print("== (e) escaping: quotes, backslashes, newlines in reasoning ==")
    nasty = 'he said "cancel it" and \\ then\na newline\tand\ttabs'
    we, acte = ka.bridge_wire_text("", nasty)
    passed &= check("escaped-one-line", "\n" not in we, "the note wire line is a single line")
    passed &= check("escapes-present", '\\"' in we and "\\\\" in we and "\\n" in we,
                    we[:90])
    print()
    print(f"activations logged this probe: {ka.bridge_activation_count}")
    print("sample activation log lines appeared on stderr above (grep-able as '[reasoning-bridge]')")
    print()
    print("RESULT:", "ALL PASS" if passed else "FAILURES — see above")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
