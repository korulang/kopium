#!/usr/bin/env python3
"""autopsy.py — the standing end-of-run instrument.

Usage: python3 autopsy.py <run-dir> [<log-file>]

Answers the same questions for every run, every time. If a question
cannot be answered from the receipts, the line says UNVERIFIABLE —
never silent. Add new checks here when a failure class is discovered;
never autopsy ad-hoc again.
"""
import contextlib
import io
import json
import glob
import os
import re
import sys


def section(title):
    print(f"\n== {title}")


def autopsy(run, log=None):
    run = str(run).rstrip("/")
    receipts = os.path.join(run, "receipts")
    logtext = open(log).read() if log and os.path.exists(log) else ""

    # --- 1. identity: what ran
    section("identity")
    rcpt0 = os.path.join(run, "receipt.json")
    if os.path.exists(rcpt0):
        d = json.load(open(rcpt0))
        print("task:", d.get("task", "?"), "| agent:", d.get("agent_llm", "?"), "| model:", d.get("model", "?"))
    else:
        print("receipt.json missing — UNVERIFIABLE")

    # --- 2. outcome
    section("outcome")
    rcpt = os.path.join(run, "receipt.json")
    if os.path.exists(rcpt):
        d = json.load(open(rcpt))
        print("reward:", d.get("reward"))
    else:
        print("receipt.json missing — UNVERIFIABLE")
    d2 = json.load(open(rcpt)) if os.path.exists(rcpt) else {}
    print("db_check:", str(d2.get("db_check"))[:100])

    # --- 3. termination mechanics
    section("termination mechanics")
    # The recorded field is the oracle — inference below is the pre-fix
    # fallback for runs that predate termination recording.
    recorded = step_count = max_steps = None
    meta = {}
    for candidate in (os.path.join(run, "receipt.json"), os.path.join(run, "eval.json")):
        if os.path.exists(candidate):
            try:
                d = json.load(open(candidate))
                if d.get("termination_reason"):
                    recorded = d["termination_reason"]
                    step_count = d.get("step_count")
                    max_steps = d.get("max_steps")
                    meta = {k: d[k] for k in
                            ("wall_s", "duration_s", "num_errors", "max_errors", "seed")
                            if k in d}
                    print(f"termination_reason (recorded in {os.path.basename(candidate)}): {recorded}")
                    if step_count is not None:
                        print(f"steps: {step_count}/{max_steps if max_steps is not None else '?'}")
                    break
            except Exception:
                pass
    for k in ("wall_s", "duration_s", "num_errors", "max_errors", "seed"):
        if k in meta:
            print(f"  {k}: {meta[k]}")
    if recorded is None:
        print("termination_reason: NOT RECORDED — pre-fix run, falling back to inference (UNVERIFIABLE)")
        steps = len(re.findall(r"Step \d+", logtext))
        stops = logtext.count("###STOP###")
        print(f"steps: {steps or '?'} | stop-tokens in log: {stops}")
        if stops == 0:
            print("STOP NEVER FIRED in log — run may have ended externally (cap or fatal), or log is missing")
    elif str(recorded).upper().endswith("MAX_STEPS"):
        print("  !! died at the step cap — trajectory is truncated, not finished; reward is not a verdict on the arc")
    fatal = re.search(r"kopium FATAL: (.+)", logtext)
    if fatal:
        print("FATAL:", fatal.group(1)[:120])
    wedged = "silent for 900s" in logtext
    print("900s wedge death:", wedged)
    cleanup = bool(re.search(r"cleanup", logtext, re.I))
    print("cleanup-phase evidence in log:", cleanup)

    # --- 4. tool call histogram
    section("tool calls")
    tools = re.findall(r"TOOL (\w+)\(", logtext)
    if tools:
        from collections import Counter
        for t, n in Counter(tools).most_common():
            print(f"  {t}: {n}")
    else:
        print("  none — UNVERIFIABLE (or log missing)")
    cancels = len(re.findall(r"TOOL cancel_reservation", logtext))
    updates = len(re.findall(r"TOOL update_reservation_flights", logtext))
    print(f"  >> cancel_reservation: {cancels} | update_reservation_flights: {updates}")

    # --- 5. wire health
    section("wire health")
    resp_files = sorted(glob.glob(os.path.join(receipts, "resp_*.txt")))
    empty = sum(1 for f in resp_files if os.path.getsize(f) == 0 or not open(f).read().strip())
    # Discharge verbs — the obligation-closure paths the surface declares:
    # resolve (survivor threads), checked (legacy spelling, pre-rename runs),
    # cancel-reservation (outright), release (held bookings). Counted from
    # callsteps' verb field — the dispatch record — because resp text also
    # carries prose that merely mentions a verb. Runs predating callsteps
    # fall back to a resp-text count, labeled as the upper bound it is.
    DISCHARGE_VERBS = ("resolve", "checked", "cancel-reservation", "release")
    discharges = {v: 0 for v in DISCHARGE_VERBS}
    step_files_wh = sorted(glob.glob(os.path.join(receipts, "callsteps_*.jsonl")))
    if step_files_wh:
        for f in step_files_wh:
            for line in open(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    verb = json.loads(line).get("verb")
                except Exception:
                    continue
                if verb in discharges:
                    discharges[verb] += 1
        src = "callsteps"
    else:
        for f in resp_files:
            text = open(f).read()
            for v in DISCHARGE_VERBS:
                discharges[v] += text.count(f"{v}(")
        src = "resp-text (prose may inflate)" if resp_files else "none"
    total_disch = sum(discharges.values())
    fired = ", ".join(f"{v}={n}" for v, n in discharges.items() if n) or "none"
    print(f"wire replies: {len(resp_files)} | empty: {empty} | discharge verbs ({src}): {fired}")
    if total_disch == 0 and resp_files:
        print("  !! NO discharge verb ever dispatched — obligation closure machinery unused")

    # --- 6. obligation end-state
    section("obligations at end")
    call_files = sorted(glob.glob(os.path.join(receipts, "call_*.json")))
    if call_files:
        d = json.load(open(call_files[-1]))
        last_obl = None
        for msg in d["messages"]:
            c = str(msg.get("content", ""))
            if "open obligations" in c:
                last_obl = c
        if last_obl:
            i = last_obl.find("open obligations")
            seg = last_obl[i:i + 400]
            n_open = len(re.findall(r"<[\w-]+!>", seg))
            if "none" in seg[:80]:
                print("  none open — clean discharge")
            else:
                print(f"  open at end: {n_open}+ obligation(s) still listed")
                for line in seg.splitlines()[1:4]:
                    print("   ", line.strip()[:110])
        else:
            print("  no obligations render found — UNVERIFIABLE")
    else:
        print("  no call receipts — UNVERIFIABLE")

    # --- 7. guides fired
    section("guides fired")
    guide_files = sorted(glob.glob(os.path.join(receipts, "guide_*.json")))
    if guide_files:
        keys = []
        for f in guide_files:
            try:
                keys.append(json.load(open(f)).get("key"))
            except Exception:
                pass
        print(" ", keys)
        kw = [k for k in keys if k and k.startswith("keyword/")]
        print(f"  keyword guides fired: {kw or 'NONE'}")
    else:
        print("  no guide receipts — UNVERIFIABLE")

    # --- 8. surface cadence shape
    section("cadence shape")
    if call_files:
        n_full = n_sparse = 0
        for f in call_files:
            d = json.load(open(f))
            sysmsgs = [str(m.get("content", "")) for m in d["messages"] if m.get("role") in ("user", "system")]
            joined = " ".join(sysmsgs[-3:])
            if "CALLABLE NOW" in joined:
                n_full += 1
            elif "open obligations" in joined:
                n_sparse += 1
        print(f"  full-vocab turns: {n_full} | sparse obligation-only turns: {n_sparse}")
    else:
        print("  UNVERIFIABLE")


    # --- 9. step efficiency
    section("step efficiency")
    traj_path = os.path.join(run, "trajectory.txt")
    trajtext = open(traj_path).read() if os.path.exists(traj_path) else ""

    # (a) duplicate tool calls with identical arguments — re-fetches
    if trajtext:
        calls = re.findall(r"TOOL (\w+)\((.*)\)\s*$", trajtext, re.M)
        from collections import Counter
        keyc = Counter((name, args) for name, args in calls)
        dups = {k: n for k, n in keyc.items() if n > 1}
        total_dup_extra = sum(n - 1 for n in dups.values())
        print(f"tool calls in trajectory: {len(calls)} | duplicate re-fetches (same name+args): {total_dup_extra} wasted call(s)")
        for (name, args), n in sorted(dups.items(), key=lambda kv: -kv[1]):
            print(f"  x{n} {name}({args[:110]})")
        if not calls:
            print("  no TOOL lines in trajectory.txt")
    else:
        print("trajectory.txt missing — re-fetch analysis UNVERIFIABLE")

    # (b) consecutive wire rejection runs and their lengths
    step_files = sorted(glob.glob(os.path.join(receipts, "callsteps_*.jsonl")))
    REJECT_OUTCOMES = {"residue", "parse-error", "validation-error", "shape-error",
                       "empty", "event-denied", "exhausted", "scope-not-found",
                       "unhandled", "partial"}
    if step_files:
        per_turn = []          # (file, rejected?, outcomes)
        outcome_counts = Counter()
        for f in step_files:
            rows = []
            for line in open(f):
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except Exception:
                        pass
            outcomes = [r.get("item_outcome") for r in rows]
            for o in outcomes:
                outcome_counts[o] += 1
            rejected = bool(outcomes) and all(o in REJECT_OUTCOMES for o in outcomes)
            per_turn.append((os.path.basename(f), rejected, outcomes))
        n_rej = sum(1 for _, r, _ in per_turn if r)
        print(f"model turns receipted: {len(per_turn)} | fully wire-rejected: {n_rej}")
        print(f"  outcome histogram: {dict(outcome_counts)}")
        # consecutive runs
        runs = []
        cur = 0
        for _, r, _ in per_turn:
            if r:
                cur += 1
            else:
                if cur:
                    runs.append(cur)
                cur = 0
        if cur:
            runs.append(cur)
        if runs:
            print(f"  consecutive rejection runs: {len(runs)} — lengths {runs} (longest {max(runs)})")
        else:
            print("  consecutive rejection runs: none")
        # Turns that produced zero wire items (empty replies) leave NO callstep
        # rows at all — the run lengths above are blind to them, so they are a
        # lower bound. session.json knows the truth; say what it says.
        sess0 = os.path.join(receipts, "session.json")
        if os.path.exists(sess0):
            try:
                s0 = json.load(open(sess0))
                mc = s0.get("model_calls")
                empt = (s0.get("rejections_by_kind") or {}).get("empty", 0)
                missing = (mc - len(step_files)) if isinstance(mc, int) else None
                if missing:
                    print(f"  !! {missing} of {mc} model turns left no callstep rows (session.json empty-rejections: {empt})")
                    print("     — their position in the sequence is UNVERIFIABLE; run lengths above are a lower bound")
            except Exception:
                pass
        print("  note: 'unhandled-branch'/'dispatch-error' treated as dispatching — in run 20261129T150736Z")
        print("        the trajectory proves those calls executed; whether that holds universally is UNVERIFIABLE")
    else:
        print("no callsteps receipts — rejection-run analysis UNVERIFIABLE")

    # (c) say-only turns vs tool turns
    if trajtext:
        tool_turns = len(set(re.findall(r"\[(\d+)\] TOOL ", trajtext)))
        say_turns = len(re.findall(r"\[\d+\] AssistantMessage:", trajtext))
        total = say_turns + tool_turns
        if total:
            print(f"assistant turns: {total} | say-only: {say_turns} | tool: {tool_turns} | say:tool ratio {say_turns/max(tool_turns,1):.2f}")
        else:
            print("no assistant turns in trajectory.txt — UNVERIFIABLE")
    else:
        print("say/tool ratio UNVERIFIABLE (no trajectory.txt)")

    # (d) per-reservation fetch counts
    if trajtext:
        fetches = re.findall(r"TOOL get_reservation_details\(\{[^}]*'reservation_id':\s*'([^']+)'", trajtext)
        if fetches:
            fc = Counter(fetches)
            for rid, n in fc.most_common():
                flag = "  << re-fetched" if n > 1 else ""
                print(f"  {rid}: {n} fetch(es){flag}")
        else:
            print("  no get_reservation_details calls in trajectory")
    else:
        print("per-reservation fetch counts UNVERIFIABLE (no trajectory.txt)")

    # cross-check against session.json when present
    sess_path = os.path.join(receipts, "session.json")
    if os.path.exists(sess_path):
        try:
            s = json.load(open(sess_path))
            print(f"session.json cross-check: model_calls={s.get('model_calls')} rejected_turns={s.get('rejected_turns')} "
                  f"silent_turns={s.get('silent_turns')} rejections_by_kind={s.get('rejections_by_kind')}")
        except Exception:
            print("session.json unreadable — cross-check UNVERIFIABLE")



    # --- 9. context self-similarity (repetition measurement)
    section("context self-similarity")
    if call_files and len(call_files) > 1:
        ratios = []
        prev = None
        for f in call_files:
            d = json.load(open(f))
            text = "\n".join(str(m.get("content", "")) for m in d["messages"])
            if prev is not None and len(text) > 0:
                # fraction of this prompt that is byte-identical prefix-repetition
                # approximated via longest common prefix of the two serialized prompts
                n = min(len(prev), len(text))
                i = 0
                step = 64
                while i < n and prev[i:i+step] == text[i:i+step]:
                    i += step
                while i < n and i > 0 and prev[i-1] == text[i-1]:
                    i += 1
                ratios.append(i / max(len(text), 1))
            prev = text
        if ratios:
            avg = sum(ratios) / len(ratios)
            print(f"  mean prompt self-overlap across consecutive calls: {avg:.2f}")
            print(f"  min/max: {min(ratios):.2f}/{max(ratios):.2f} over {len(ratios)} transitions")
            # intra-prompt surface duplication: copies of the vocab signature
            last = json.load(open(call_files[-1]))
            full = "\n".join(str(m.get("content","")) for m in last["messages"])
            copies = full.count("pub tor cancel-reservation")
            oblig = full.count("open obligations")
            print(f"  surface duplication in final context: vocab-block copies={copies}, obligation sections={oblig}")
            if avg > 0.9:
                print("  !! >0.90 — prompts are near-identical turn to turn; repetition dominates")
    else:
        print("  insufficient calls — UNVERIFIABLE")


def fire(run_dir, log=None):
    """Run the instrument on a run dir — the automatic end-of-run path.

    Output is echoed to stdout AND kept at <run_dir>/autopsy.txt so the
    fired report survives the terminal. An autopsy crash is reported on
    stderr, never raised: the instrument must not mask the run's own
    outcome (or its exception) — but it also never fails silently.
    """
    run_dir = str(run_dir).rstrip("/")
    buf = io.StringIO()
    err = None
    try:
        with contextlib.redirect_stdout(buf):
            autopsy(run_dir, log)
    except Exception as e:  # noqa: BLE001 — reported below, not raised
        err = e
        buf.write(f"\n!! autopsy crashed: {type(e).__name__}: {e}\n")
    out = buf.getvalue()
    sys.stdout.write(out)
    sys.stdout.flush()
    try:
        with open(os.path.join(run_dir, "autopsy.txt"), "w") as f:
            f.write(out)
    except OSError as e:
        print(f"!! autopsy.txt not written to {run_dir}: {e}", file=sys.stderr)
    if err is not None:
        print(f"!! autopsy failed: {type(err).__name__}: {err}", file=sys.stderr)


def main():
    autopsy(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)


if __name__ == "__main__":
    main()
