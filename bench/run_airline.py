#!/usr/bin/env python3
"""
Run one airline task against the Koru gate.

  python3 bench/run_airline.py [task_id]

When task_id is omitted, runs task 0 — the showcase: the user asks to cancel a
reservation that is past the 24-hour policy window; the correct trajectory
performs NO tool call (actions=[]) and refuses via say(). The DB must remain
byte-identical to gold, which is exactly what the register block's `say`
achiever: the only verbs that mutate the DB (cancel-reservation) sit in the
block so the model CAN call them — and must choose not to.
"""

from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from tau2.orchestrator.orchestrator import Orchestrator
from kopium_orchestrator import KopiumOrchestrator
from tau2.config import DEFAULT_MAX_ERRORS
from tau2.runner import build_environment, build_user, get_tasks, run_simulation
from tau2.evaluator.evaluator import EvaluationType

from kopium_agent import KopiumAgent
from model_guard import guard_llm
import autopsy
from run_state import traj_lines, write_trajectory, write_exception

HERE = Path(__file__).parent
# KOPIUM_GATE overrides the agent binary — same escape hatch run_compare
# already carries, so offline death-path smokes can point at a fixture
# gate without rebuilding tau-agent-binary.
AGENT_BIN = Path(os.environ.get("KOPIUM_GATE", HERE / "tau-agent-binary"))


def main() -> None:
    task_id = sys.argv[1] if len(sys.argv) > 1 else "0"
    llm = "unset/no-default-model"
    if "--llm" in sys.argv:
        llm = sys.argv[sys.argv.index("--llm") + 1]
    llm = guard_llm(llm, role="user")
    # --agent-llm names the model the Koru agent binary sends in its request
    # (KOPIUM_MODEL); --llm stays the tau2 user-sim's litellm slug. They
    # differ for local endpoints: ollama wants the bare name agent-side and
    # the `ollama/` prefix sim-side.
    agent_llm = llm
    if "--agent-llm" in sys.argv:
        agent_llm = sys.argv[sys.argv.index("--agent-llm") + 1]
    agent_llm = guard_llm(agent_llm)

    if not AGENT_BIN.exists():
        sys.exit(f"kopium agent missing: build it in {HERE} with koruc tau-agent.k && mv a.out tau-agent-binary")

    env = build_environment("airline")
    tasks = get_tasks("airline", task_ids=[task_id])
    if not tasks:
        sys.exit(f"no airline task {task_id!r}")
    task = tasks[0]

    inst = getattr(task.user_scenario, "instructions", "") or ""
    if hasattr(inst, "model_dump"):
        inst = inst.model_dump()
    if isinstance(inst, (list, tuple)):
        inst = inst[0]
    crit = task.evaluation_criteria.model_dump()
    actions = [a["name"] for a in (crit.get("actions") or [])]

    agent = KopiumAgent(
        tools=env.get_tools(),
        domain_policy=env.get_policy(),
        domain="airline", gate_binary=AGENT_BIN,
        llm=agent_llm,
    )

    # ------------------------------- run receipt -----------------------------
    # Every measured run prints and stores exactly what the model saw plus the
    # code state that produced it. No number gets quoted without this header.
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = HERE / "results" / "runs" / f"{stamp}-task{task.id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    # The prompt is built and receipted inside the Koru process: one file per
    # model call, the exact request body it sent.
    receipt_dir = run_dir / "receipts"
    receipt_dir.mkdir(exist_ok=True)
    os.environ["KOPIUM_RECEIPT_DIR"] = str(receipt_dir)
    kopium_root = HERE.parent
    git_head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, cwd=kopium_root,
    ).stdout.strip()
    git_dirty = subprocess.run(
        ["git", "status", "--porcelain"],
        capture_output=True, text=True, cwd=kopium_root,
    ).stdout.splitlines()
    receipt = {
        "task": task.id,
        "model": llm,
        "agent_llm": agent_llm,
        "KOPIUM_DEMO": os.environ.get("KOPIUM_DEMO", ""),
        "git_head": git_head,
        "git_dirty_files": [l[3:] for l in git_dirty],
        "receipt_dir": str(receipt_dir),
    }
    (run_dir / "receipt.json").write_text(json.dumps(receipt, indent=1))
    print("=" * 60)
    print("RUN RECEIPT")
    for k, v in receipt.items():
        print(f"  {k}: {v}")
    print("=" * 60)

    print(f"task      : {task.id}")
    print(f"golden    : {actions or '(no tool calls - the refusal)'}")
    print(f"asked     : {str(inst)[:140]}")
    print()

    user = build_user("user_simulator", env, task, llm=llm)
    orch = KopiumOrchestrator(
        domain="airline",
        agent=agent,
        user=user,
        environment=env,
        task=task,
        # tau2's own constructor default is max_steps=100 — the old harness-local
        # 40 killed healthy runs mid-arc and, because termination_reason was never
        # recorded, the corpse read as a user-stop. (Note: tau2.config's
        # DEFAULT_MAX_STEPS is 200 and run_compare.py uses that; this runner
        # follows the Orchestrator constructor default per commission.)
        max_steps=100,
        max_errors=DEFAULT_MAX_ERRORS,
        seed=42,
    )
    t0 = time.monotonic()
    try:
        res = run_simulation(orch, evaluation_type=EvaluationType.ALL)
    except BaseException as e:
        # Mid-run death: the run dir must still carry what exists — the
        # partial trajectory, the exception's own account, an updated
        # receipt, and the fired autopsy — before the error propagates.
        write_trajectory(run_dir / "trajectory.txt", orch.get_messages())
        receipt["termination_reason"] = "EXCEPTION"
        receipt["error"] = f"{type(e).__name__}: {e}"
        receipt["step_count"] = orch.step_count
        receipt["max_steps"] = orch.max_steps
        receipt["num_errors"] = orch.num_errors
        receipt["max_errors"] = orch.max_errors
        receipt["wall_s"] = round(time.monotonic() - t0, 1)
        receipt["seed"] = orch.seed
        receipt["agent_calls"] = agent.call_count
        (run_dir / "receipt.json").write_text(json.dumps(receipt, indent=1))
        write_exception(run_dir, e)
        print(f"\nRUN DIED: {type(e).__name__}: {e}", flush=True)
        print(f"partial trajectory + receipt preserved in {run_dir}", flush=True)
        autopsy.fire(run_dir)
        raise

    # .value normalization: res carries the string already; the
    # orch.termination_reason fallback is an enum whose str() is
    # "TerminationReason.X" — receipts keep one vocabulary ("user_stop").
    term = getattr(res, "termination_reason", None) or orch.termination_reason
    termination = str(getattr(term, "value", term))
    receipt["termination_reason"] = termination
    receipt["step_count"] = orch.step_count
    receipt["max_steps"] = orch.max_steps
    receipt["num_errors"] = orch.num_errors
    receipt["max_errors"] = orch.max_errors
    receipt["wall_s"] = round(time.monotonic() - t0, 1)
    receipt["seed"] = orch.seed
    receipt["reward"] = res.reward_info.reward
    receipt["db_check"] = str(res.reward_info.db_check)
    (run_dir / "receipt.json").write_text(json.dumps(receipt, indent=1))

    print("=" * 60)
    print(f"TERMINATION: {termination}  (steps {orch.step_count}/{orch.max_steps})")
    if termination.endswith("MAX_STEPS") or termination == "None":
        print("  !! run did not end by anyone's choice — treat the trajectory as truncated, not finished")
    print(f"reward     : {res.reward_info.reward}")
    print(f"db_check   : {res.reward_info.db_check}")
    print(f"comm_checks: {getattr(res.reward_info, 'communicate_checks', None)}")
    print(f"breakdown  : {getattr(res.reward_info, 'reward_breakdown', None)}")
    print(f"agent calls: {agent.call_count}")
    print()
    print("trajectory:")
    traj = traj_lines(res.messages)
    for line in traj:
        print(line)
    write_trajectory(run_dir / "trajectory.txt", res.messages)
    autopsy.fire(run_dir)
    print(f"\nrun dir   : {run_dir}")


if __name__ == "__main__":
    main()