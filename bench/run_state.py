#!/usr/bin/env python3
"""run_state.py — what a run leaves behind when it dies mid-flight.

ROADMAP lane 1: receipts are the checkpoint format. A run that died on a
wire wedge, an agent crash, or a kill used to leave only what the gate
binary had flushed — no trajectory.txt, no eval.json, no autopsy — and
the death was undiagnosable after the fact. These helpers dump what the
orchestrator still holds at the moment of the exception; the caller then
re-raises. This preserves evidence, it does not recover the run.
"""

from __future__ import annotations

import traceback
from pathlib import Path


def traj_lines(messages) -> list[str]:
    """The trajectory.txt rendering, shared by every runner."""
    lines = []
    for i, m in enumerate(messages):
        tcs = getattr(m, "tool_calls", None) or []
        if tcs:
            for tc in tcs:
                lines.append(f"  [{i}] TOOL {tc.name}({tc.arguments})")
            continue
        c = (str(m.content) or "")[:160]
        lines.append(f"  [{i}] {type(m).__name__}: {c}")
    return lines


def write_trajectory(path, messages) -> None:
    Path(path).write_text("\n".join(traj_lines(messages)) + "\n")


def write_exception(run_dir, exc: BaseException) -> None:
    """The death's own account, beside the partial state."""
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    Path(run_dir, "exception.txt").write_text(
        "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    )
