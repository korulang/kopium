#!/usr/bin/env python3
"""runwatch.py — standing run-health instrument.

Usage: python3 runwatch.py <logfile> [pid]

One command, one answer: what is the run doing RIGHT NOW.
Never reconstruct status by archaeology again.
"""
import os
import re
import subprocess
import sys
import time


def main():
    log = sys.argv[1]
    pid = int(sys.argv[2]) if len(sys.argv) > 2 else None

    # process state
    alive = False
    if pid:
        r = subprocess.run(["ps", "-p", str(pid)], capture_output=True)
        alive = r.returncode == 0
    else:
        # find any run_airline process
        r = subprocess.run(["pgrep", "-f", "run_airline.py"], capture_output=True, text=True)
        pids = r.stdout.strip().split()
        alive = len(pids) > 0
        pid = int(pids[0]) if pids else None

    if not os.path.exists(log):
        print(f"log missing: {log}")
        return

    text = open(log, errors="replace").read()
    steps = len(re.findall(r"Step \d+", text))
    mtime = os.path.getmtime(log)
    age_min = (time.time() - mtime) / 60

    # terminal states
    reward = re.search(r"^reward\s*:\s*(\S+)", text, re.M)
    term = re.search(r"TERMINATION: (\S+)", text)
    fatal = re.search(r"(kopium FATAL[^\n]*|RuntimeError[^\n]*)", text)

    print(f"process: {'ALIVE' if alive else 'DEAD'} (pid {pid})")
    print(f"steps: {steps} | log last write: {age_min:.1f} min ago")

    if reward:
        print(f"FINISHED — reward {reward.group(1)}, termination {term.group(1) if term else '?'}")
        return
    if fatal:
        print(f"FAILED — {fatal.group(1)[:120]}")
        return
    if not alive:
        print("FAILED — process dead with no termination recorded (unclassified death)")
        return

    # alive: progress health
    if age_min > 15:
        print(f"STALLED — no progress in {age_min:.0f} min (wedge signature)")
    elif age_min > 8:
        print(f"SLOW — {age_min:.0f} min since last step (possibly long generation)")
    else:
        print("HEALTHY — progressing")

    # server state
    try:
        import json
        import urllib.request
        d = json.load(urllib.request.urlopen("http://localhost:8399/slots", timeout=3))
        s = (d if isinstance(d, list) else [d])[0]
        nt = s.get("next_token")
        if nt:
            print(f"server: decoding n={nt[0].get('n_decoded')}")
        else:
            print("server: idle")
    except Exception:
        print("server: UNREACHABLE")


if __name__ == "__main__":
    main()
