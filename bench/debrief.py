#!/usr/bin/env python3
"""debrief.py — post-mortem agent witness.

After a run, the agent reads its own trajectory and tells us what it
struggled with. No contamination during the run; full confession after.

Usage: python3 debrief.py <run_dir> [--model deepseek-chat]

Output: debrief.txt written into the run dir, printed to stdout.
"""
import argparse
import glob
import json
import os
import sys

import urllib.request


def load_notes_and_actions(run_dir):
    """Extract the agent's own notes and the tool-call sequence from receipts."""
    notes = []
    actions = []
    receipts = sorted(glob.glob(os.path.join(run_dir, "receipts", "call_*.json")))
    for path in receipts:
        try:
            body = json.load(open(path))
        except Exception:
            continue
        for msg in reversed(body.get("messages", [])):
            content = msg.get("content") or ""
            if "wire>" in content:
                for line in content.splitlines():
                    line = line.strip()
                    if line.startswith("wire> note("):
                        text = line[len("wire> note("):][:200]
                        if not notes or notes[-1] != text:
                            notes.append(text)
                    elif line.startswith("wire> ") and "(" in line and not line.startswith("wire> note"):
                        head = line[6:].split("(")[0].strip()
                        if head and (not actions or actions[-1] != head):
                            actions.append(head)
                break
    return notes, actions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--model", default="deepseek-chat")
    ap.add_argument("--api-url", default="https://api.deepseek.com/chat/completions")
    args = ap.parse_args()

    key = os.environ.get("KOPIUM_TRANSPORT_KEY") or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("no API key in env", file=sys.stderr)
        sys.exit(1)

    traj_path = os.path.join(args.run_dir, "trajectory.txt")
    traj = open(traj_path, errors="replace").read() if os.path.exists(traj_path) else ""
    # compress trajectory to the tool-call skeleton: keep lines short
    skeleton_lines = []
    for line in traj.splitlines():
        if "TOOL " in line or "ToolMessage" in line:
            skeleton_lines.append(line[:200])
    skeleton = "\n".join(skeleton_lines[-60:])

    notes, actions = load_notes_and_actions(args.run_dir)
    notes_block = "\n".join(f"- {n}" for n in notes) or "(no notes recorded)"

    outcome = "unknown"
    for line in traj.splitlines():
        if "reward" in line.lower():
            outcome = line.strip()[:100]

    # ground truth: task gold actions + reward, so the witness diffs rather than speculates
    gold_block = "(not available)"
    try:
        import re
        m = re.search(r"task(\d+)", args.run_dir)
        if m:
            tasks = json.load(open('/Users/larsde/src/tau2-bench/data/tau2/domains/airline/tasks.json'))
            task = tasks[int(m.group(1))]
            gold_actions = [f"{a['name']}({json.dumps(a.get('arguments', {}))[:120]})"
                            for a in task['evaluation_criteria']['actions']]
            gold_block = "\n".join(f"- {g}" for g in gold_actions)
    except Exception as e:
        gold_block = f"(error loading gold: {e})"

    reward_line = "unknown"
    try:
        receipt = json.load(open(os.path.join(args.run_dir, "receipt.json")))
        reward_line = str(receipt.get("reward", "unknown"))
    except Exception:
        pass

    prompt = f"""You are debriefing after completing a customer-service task inside an experimental harness. The session is over — nothing you say now affects any score. The engineers reading this want the truth, especially the uncomfortable parts.

Here is what the harness recorded of your private reasoning notes during the session:

{notes_block}

Here is the skeleton of the actions you took (tool calls and responses):

{skeleton[:6000]}

Your final reward was: {reward_line} (1.0 = pass, 0.0 = fail)

The benchmark's required action sequence — what a correct completion looks like — was:

{gold_block}

Final outcome line: {outcome}

Compare what you did against the required sequence above. Answer these questions honestly and specifically. Where you name a problem, quote the exact moment or shape if you can.

1. What were you trying to accomplish, in your own words? Where exactly did your actions diverge from the required sequence — name the first action you should have taken but did not, or took wrongly?
2. What was the single hardest moment — the point where you were most stuck or uncertain?
3. Was there anything you needed to express or do that the tools or vocabulary could not express? Be exact about the shape of what was missing.
4. Was there anything the harness showed you that was confusing, misleading, or noise?
5. If you were giving up on any part of the task at any point — even silently, even briefly — why? What would have stopped you from giving up?
6. What one change to your instructions or tools would have made the biggest difference?

Answer in numbered plain text, concise, no pleasantries."""

    req = urllib.request.Request(
        args.api_url,
        data=json.dumps({
            "model": args.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1200,
        }).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        out = json.load(resp)
    text = out["choices"][0]["message"]["content"]

    dest = os.path.join(args.run_dir, "debrief.txt")
    open(dest, "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
