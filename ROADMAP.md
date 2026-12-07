# KOPIUM Roadmap — 2026-11-29

The project: an agent whose only tool is a Koru interpreter. The wire is the
entire surface. This document is the ordered arc — each lane is evidence-forced
by a measured failure, and the instrument of record is `bench/autopsy.py`.

## The central goal

**A permutation-capable, fully-instrumented evaluation harness.** Not a number
on a leaderboard — a laboratory. Every run self-describing, every failure class
tracked to extinction, every design decision measurable as a permutation cell.
The harness guides the instrumentation, not the reverse. North star: task suite
at 100% with the failure-class ledger empty — and the receipts to prove why.

## Lane 1 — the harness (the laboratory itself)

- [x] Termination recording — TIMEOUT/USER_STOP/AGENT_STOP in receipt.json,
      loud in logs; max_steps restored to tau2's 100 (was silently 40).
- [x] Autopsy instrument — 8+ sections per run, UNVERIFIABLE-honesty.
- [x] Step-efficiency metrics — re-fetches, rejection loops, say:tool ratio.
- [ ] Autopsy fires automatically at run end, not by discipline.
- [ ] Failure-class ledger — each class (wedge degeneration, reference
      fabrication, silence channels, analysis paralysis, partial application)
      pinned first-seen/last-seen; classes go extinct or resurrect, tracked.
- [ ] Process scoring beside outcome — obligation discipline, wire health.
      tau2 scores final db only; process is what generalizes.
- [ ] tau2 oracle audit — db_check was None on task 7 unexamined; a harness
      is only as strong as its adjudicator.
- [ ] Permutation grids as first-class — model × serialization × task cells,
      not bespoke invocations.
- [ ] Ruling open: max_steps 100 vs 200 (run_compare uses 200 deliberately —
      wire rejections consume steps without progress).
- [ ] Restart-at-failure — receipts are the checkpoint format; wire replay
      reconstructs custody state exactly. Needs replay mode in interpreter +
      harness resume entry. Medium-hard, dominant iteration-cost win.

## Lane 2 — the surface (landed today, measuring now)

- [x] Obligation state machine — cancel discharges outright; resolve for
      survivors only; two discharge paths. (was: checked-mandatory-on-everything,
      mechanically impossible at the type level)
- [x] Decision-time verb glosses — guide prose rendered in vocabulary;
      was: bare signatures, checked literally undiscoverable.
- [x] Examples in guides; Liquid interpolation of live bindings
      ({{open_reservations}}) in keyword guides.
- [x] Two-leg upgrade prose in keyword/Upgrade — measured failure was a
      one-leg update amputating the reservation.
- [x] Generation cap 800 — runaway degeneration became bounded failure.
- [x] Affordances cadence — dense early, sparse after; obligations every turn.
- [ ] Ruling open: cancel discharges even on ineligible/error branch —
      branch-conditioned discharge needs the contract extended.
- [ ] Ruling open: confirm mints reservation-open WITHOUT bang — fresh
      bookings never join the agenda. Deliberate or bug?
- [ ] Backtick render polish in obligation lines (aesthetic, deferred).

## Lane 3 — invariants (the next architecture)

Types enforce shape; invariants enforce meaning. The bridge rejects
semantically-impossible calls with teaching — "upgrade must cover all legs:
reservation has 2, you sent 1" — converting post-mortem findings into
in-flight self-correction.

- Substrate exists: koru_std/ontology.kz (declared transition rows,
  closed-world vocabulary) and rules.kz (claims registry).
- Stage 1: enforcement hook in the bridge — per-verb semantic predicates,
  spike on cover-all-legs.
- Stage 2: ontology-declared invariants — the general machinery.
- Design law: invariants are domain truths, never task particulars.

## Lane 4 — context compression (the big memory question)

Measured baseline: 12 copies of the vocabulary block ride the final context
of a task-7 run; repetition dominates at depth and plausibly feeds degeneration.

- Semantic pruning — stale footers are expired truths (state snapshots);
  class-1 pruning (old affordances) is zero-information-loss by construction.
- Program crystallization — compress history into the wire program that ran:
  dense, correct-by-construction, self-teaching. The reasoning evaporates
  each turn; the program is the crystallized conclusions.
- Thinking-token serialization — the open industry question nobody measured:
  echo / drop / crystallize / decayed. OptMem geometry (Taelin): fidelity
  decays by age, verbatim-recent, compressed-older, wire-program as the
  zero-fidelity residue. Compression is an explicit auditable turn, never
  background magic.
- Verbatim window for conversational coherence; selective data retention
  for values reasoning needs (re-fetch mints new obligations — not free).

## Lane 5 — the model matrix (capability vs surface)

- Inkling Prime: baseline arm, deepest arcs, wedge-prone at depth.
- GPT-4o-mini: fabricates near-miss references at depth.
- Muse: reasoning-mandatory, empty content channel — transport needs
  reasoning extraction or low-effort config; 800 cap starves it structurally.
- DeepSeek: analysis paralysis — captured by information subtasks, JSON
  dumped as conversation (surface blind spot: nothing sanctions non-prose say()).
- Candidates: SenseNova Loop-9B, SWE-2 Flash (session-shim needed — API is
  not chat-completions shaped), inkling-2-mini on OpenRouter (base vs Prime?).
- CONFOUND: the surface co-evolved with Inkling — matrix reads capability
  vs tuned-to-tenant ambiguously until post-fix cells compare.
- Loop count: runtime-configurable via --override-kv (GGUF already bakes 3);
  experiment deprioritized behind harness.

## Lane 6 — the long arc

- Own the whole agent loop natively — the Python harness is scaffolding.
  When the wire runtime drives the loop, telemetry and injection become native.
- N-gram trajectory mining — postponed until successes exist; sub-trajectory
  mining (gold fragments in failing runs) is viable earlier; it is the data
  backend for the trellis guide tier.
- Trellis model picker — regex/state-triggered model routing; postponed,
  trigger machinery exists (keyword guides are the same shape).
- Mermaid obligation graphs — landed (bench/obligation_graph.py), drift-proof;
  the domain-author design instrument.

## The measured state, 2026-11-29 evening

Task 7, Inkling, full surface: reward 0.0 but the failure narrowed to ONE
missing list item — one-leg upgrade where gold needs both. Both cancellations
fired correctly, correct order, correct payment. First natural USER_STOP ever
(88/100 steps, no cap death, no wedge). Rejections collapsed 10/27 → 2/37.
resolve was discovered and used. The ratchet works; the proof shape is a 1.0.
