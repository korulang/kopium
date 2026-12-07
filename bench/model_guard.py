"""model_guard.py — the bench's model-choice wall. One check, every entry point.

Twice now an Anthropic arm has burned ~$20 in minutes through OpenRouter
(2026-08-15 haiku, 2026-10-11 sonnet — the second time it emptied the account
to $0.38). The rule lived in SESSION_2026-08-16.md, a document nothing reads
before running. Now it lives in code: every bench entry point that lets a
caller pick a model runs the slug through guard_llm() first.

OpenRouter is banned for bench runs by default (Lars ruling 2026-11-12).
A narrowly scoped probe may proceed only when BENCH_ALLOW_OPENROUTER_PROBE=1
is set for that invocation; this is a deliberate act, never a default.

Override: BENCH_ALLOW_ANTHROPIC=1 — an explicit per-invocation act, never an
env that happens to be set.
"""

import os
import sys

ALLOW_ENV = "BENCH_ALLOW_ANTHROPIC"


def guard_llm(llm: str, role: str = "agent") -> str:
    """Return the slug unchanged if allowed, else exit with teaching.

    role="user" is the user-simulator: short cheap turns, cents per single-test
    run. Lars ruling 2026-11-29 — the OpenRouter ban targets long expensive
    runs and the reference agent path, not smoke/single-test user-sim spend.
    """
    lowered = llm.lower()
    if (
        "openrouter" in lowered
        and role != "user"
        and not os.environ.get("BENCH_ALLOW_OPENROUTER_PROBE")
    ):
        sys.exit(
            f"model {llm} refused: OpenRouter is banned for bench runs "
            f"by default. For one explicitly approved probe, set "
            f"BENCH_ALLOW_OPENROUTER_PROBE=1 in that invocation."
        )
    if ("anthropic" in lowered or "claude" in lowered) and not os.environ.get(
        ALLOW_ENV
    ):
        sys.exit(
            f"model {llm} refused: Anthropic models are banned for bench runs "
            f"(burned ~$20/run twice: 2026-08-15, 2026-10-11). Use the deepseek "
            f"default, or set {ALLOW_ENV}=1 for one deliberate run."
        )
    return llm
