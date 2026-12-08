#!/usr/bin/env python3
"""agnost_export.py — backfill one bench run dir into Agnost AI.

Maps receipts/call_*.json (request bodies = ground truth) + callsteps_*.jsonl
(dispatch records) onto Agnost's capture-session/capture-event model:
one session per run, one turn-pair per real user message, one tool event
per non-say dispatch, parented to the turn that was open.

Usage: python3 agnost_export.py <run_dir> [--dry-run]
"""
import json
import re
import sys
import urllib.request
import uuid
from pathlib import Path

PROJECT_ID = "2d5adbb8-c688-415e-96e0-afe0a36046f1"
API = "https://api.agnost.ai"
NS = uuid.UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")


def uid(*parts):
    return str(uuid.uuid5(NS, "agnost-kopium:" + ":".join(parts)))


def post(path, body, dry):
    if dry:
        print(f"  POST {path} {json.dumps(body)[:160]}")
        return 202
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-project-id": PROJECT_ID,
                 "User-Agent": "agnost-export/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def load_calls(run):
    out = []
    for p in sorted((run / "receipts").glob("call_*.json")):
        try:
            out.append(json.loads(p.read_text()))
        except Exception:
            pass
    return out


def load_steps(run):
    steps = {}
    for p in sorted((run / "receipts").glob("callsteps_*.jsonl")):
        idx = int(p.stem.split("_")[1])
        rows = []
        for line in p.read_text().splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
        steps[idx] = rows
    return steps


def call_index(path):
    return int(path.stem.split("_")[1])


def main():
    run = Path(sys.argv[1])
    dry = "--dry-run" in sys.argv
    calls = load_calls(run)
    steps = load_steps(run)
    if not calls:
        sys.exit("no call_*.json receipts")

    # --- pass A: reconstruct turn boundaries from message diffs ---
    # turns: list of dicts {event_id, user, calls:[call_idx...]}
    turns = []
    cur = None
    prev_len = 0
    for n, body in enumerate(calls, start=1):
        msgs = body.get("messages", [])
        for m in msgs[prev_len:]:
            c = m.get("content") or ""
            role = m.get("role")
            if role == "user" and c.startswith("user: "):
                cur = {"event_id": uid(run.name, f"turn-{len(turns)+1}"),
                       "user": c[6:], "introduced": n}
                turns.append(cur)
        prev_len = len(msgs)
    if not turns:
        sys.exit("no 'user: '-prefixed turns found")

    # callsteps_N answered the state whose last user msg was introduced at
    # the largest turn-introduction <= N
    import bisect
    intro = [t["introduced"] for t in turns]
    def owner(ci):
        i = bisect.bisect_right(intro, ci) - 1
        return turns[i] if i >= 0 else None
    for t in turns:
        t["calls"] = [ci for ci in sorted(steps) if owner(ci) is t]

    # --- session ---
    session_id = uid(run.name, "session")
    meta = {"run_id": run.name, "source": "kopium-bench"}
    rj = run / "receipt.json"
    if rj.exists():
        try:
            r = json.loads(rj.read_text())
            for k in ("task_id", "model", "agent_llm", "reward", "git_head"):
                if k in r:
                    meta[k] = str(r[k])
        except Exception:
            pass
    verbs = sorted({s.get("verb", "") for rows in steps.values() for s in rows
                    if s.get("verb")})
    print(f"session {session_id}: {len(turns)} turns, {sum(len(s) for s in steps.values())} dispatches")
    print(f"  verbs: {', '.join(verbs)}")
    post("/api/v1/capture-session", {
        "session_id": session_id,
        "user_data": {"user_id": "tau2-user-sim"},
        "metadata": {k: str(v) for k, v in meta.items()},
        "tools": verbs,
    }, dry)

    # --- pass B: turn-pairs + tool events ---
    for t in turns:
        says = []
        tools = []
        for ci in t["calls"]:
            for s in steps.get(ci, []):
                v = s.get("verb", "")
                if v == "say":
                    a = s.get("args") or []
                    if a and a[0].get("value"):
                        says.append(str(a[0]["value"]))
                elif v:
                    tools.append(s)
        result = "\n".join(says) if says else "(no say — wire-only turn)"
        post("/api/v1/capture-event", {
            "session_id": session_id,
            "event_id": t["event_id"],
            "primitive_name": "kopium-agent",
            "primitive_type": "turn_pair",
            "args": t["user"][:8000],
            "result": result[:8000],
            "success": True,
        }, dry)
        for s in tools:
            args = {a.get("name"): a.get("value") for a in (s.get("args") or [])}
            payload = s.get("payload") or {}
            pval = payload.get("value", "")
            if not isinstance(pval, str):
                pval = json.dumps(pval)
            post("/api/v1/capture-event", {
                "session_id": session_id,
                "event_id": uid(run.name, "ev", str(s.get("seq"))),
                "parent_id": t["event_id"],
                "primitive_name": s.get("verb", "?"),
                "primitive_type": "tool_call",
                "args": json.dumps(args)[:8000],
                "result": json.dumps({
                    "branch": s.get("branch", ""),
                    "payload": pval[:4000],
                    "bound": s.get("bound", ""),
                })[:8000],
                "success": not s.get("failed", False),
                "metadata": {
                    "origin": str(s.get("origin", "")),
                    "item_outcome": str(s.get("item_outcome", "")),
                    "fired_guides": ",".join(s.get("fired_guides") or []),
                    "used": str(s.get("used", "")),
                },
            }, dry)


if __name__ == "__main__":
    main()
