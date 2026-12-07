> **CANONICAL COPY** — migrated 2026-12-07 by bureau lead t10s from
> `bench/results/FAILURE-LEDGER.md`, which sits under gitignored
> `bench/results/` (`bench/.gitignore:14`) and is therefore not durable.
> This tracked file is the laboratory memory; the `results/` copy is
> regenerable scratch. Mined from `bench/results/runs/` (1,128 dirs) under
> bench-verify oracle discipline; semantic class names adopted from the
> t10s forensic synthesis, mechanism verification by the ledger lane.
> t33 reclassified 2026-12-07 — see §1b.

# FAILURE-LEDGER — bench/results/runs census

Compiled 2026-12-07 by arbiter lane t10f (offline, zero-spend). Scope: all
1,128 run dirs under `bench/results/runs/`. Oracle discipline per
`bench-verify`: outcomes are read from `receipt.json` / `eval.json` /
`compare_*.csv` (the scored artifacts), mechanisms from `receipts/call_*.json`
(request bodies), `callsteps_*.jsonl` (dispatch records), `session.json`
(wire-health counters), `trajectory.txt`. Semantic failure classes for the
2026-11-30 sweep adopt the t10s forensic synthesis verbatim where cited;
mechanism claims below were re-verified against receipts by this lane.

## 0. Coverage — what is verifiable and what is not

| outcome source | dirs | note |
|---|---:|---|
| koru-arm PASS (reward 1.0) | 444 | in-dir receipt/eval or joined CSV |
| koru-arm SCORED-FAIL (reward 0.0) | 232 | same |
| koru-arm CSV-NO-REWARD | 38 | CSV row exists, reward cell empty |
| koru-arm NO-OUTCOME | 366 | no reward artifact in dir or CSV — UNVERIFIABLE |
| stock-arm PASS / SCORED-FAIL | 39 / 9 | baseline arm; not kopium-surface failures |

Instrumentation eras (why coverage is lumpy):

- **compare-\* era** (~Aug–Oct): `receipts/` only, or `+eval.json`. Outcomes
  live in sibling `compare_*.csv`; 456 dirs joined cleanly, 181 could not be
  joined (no CSV row — e.g. the `compare-claude29_s*` sweeps: 200 run dirs but
  CSVs cover only ~29 task rows, so ~170 of those outcomes are UNVERIFIABLE).
- **timestamped era** (2026-09-27 → 2026-11-30): `receipt.json` written twice —
  identity at start, outcome at end. A mid-run death leaves identity-only
  `receipt.json` = the NO-OUTCOME-FIELDS signature. `trajectory.txt` and
  `session.json` are written only on clean session-end, so their absence is
  itself the death signature.
- `termination_reason` is recorded on only 85/1,128 runs (field landed late);
  step-cap deaths before that are invisible — honest gap, not zero.

## 1. The 2026-11-30 50-task sweep (the commissioned focus)

Sequential tasks 0–49, 02:57–03:33Z, one run each. Receipt header on every run:
`model=openrouter/openai/gpt-4o-mini` (user-sim), `agent_llm=deepseek-chat`,
`git_head=7f3ecdb` (dirty tree), `max_steps=100`. Result: **26 PASS /
19 SCORED-FAIL / 5 HARNESS-DEATH** — matches the commission counts exactly.

Pre-sweep same-day activity (00:18–02:26Z, ~19 dirs, mostly task7 debug
iterations + task0/4/8 smokes) is development churn, not part of the 50.

### 1a. Harness-deaths — mechanism VERIFIED (upgrades t10s "UNVERIFIABLE")

All five (t19, t32, t39, t41, t47) share one signature, verified per-run:

- Last `call_*.json` ends with user message `observer: 9 consecutive replies
  reached nobody. Answer with declared wire …`.
- Trailing `callsteps_*.jsonl` rows are `note` verbs, `item_outcome=result`
  (dispatched fine, delivered nothing — `note` goes to the observer lane,
  never increments `n_say`/`n_call`).
- No `session.json`, no `trajectory.txt`, `receipt.json` has no outcome fields.

Mechanism (`bench/tau-agent.k:550-576`, `bench/tau_wire.kz:1794-1805`,
`bump-fail` at `tau_wire.kz:1515`): the loop bounds two streaks at 10 —
`fails` (wire rejections) and `silents` (replies that ran but said/called
nothing). `silents` hits 10 → `app/tau_wire:die("10 consecutive replies
reached neither the user nor a tool")` → `std.process.exit(1)`
(`tau_wire.kz:2274-2279`), which bypasses `session-end` (session.json) and
the Python-side outcome/trajectory writes. The observer fires at streaks 8–9;
the runs die on the reply after the strike-9 prompt. This is the bound
working as designed (it exists because of the measured task46 ~200-note
loop, per the comment at `tau_wire.kz:1786-1793`) — the deaths are
agent-side silence stopped loudly by the harness, recorded here under the
sweep's "harness-death" label because no reward artifact exists.

| task | run dir | calls | trailing silent turns |
|---|---|---:|---:|
| 19 | `runs/20261130T031133Z-task19` | 17 | 10 |
| 32 | `runs/20261130T032213Z-task32` | 26 | 10 |
| 39 | `runs/20261130T032724Z-task39` | 33 | 12 |
| 41 | `runs/20261130T032845Z-task41` | 30 | 12 |
| 47 | `runs/20261130T033237Z-task47` | 25 | 13 |

Corpus context: the same signature appears outside the sweep — see class
SILENT-DIE below (8 runs total, all 2026-11-30).

### 1b. Scored-fails — failure classes (19 runs)

Class names are t10s's, verbatim. This lane re-verified the mechanical
claims (resolve args, leg counts, transfer counts, termination fields)
against `callsteps_*.jsonl` / `receipt.json` / `trajectory.txt`; semantic
judgments (what gold required) remain t10s's read — n=1 per task,
user-sim nondeterministic, dirty tree @7f3ecdb.

| class | tasks | evidence spot-check (this lane) | status |
|---|---|---|---|
| obligation-theater-resolve-without-work | t1, t23, t35, t37, t42 (+t21 partial) | t37: `resolve` ×3 at callsteps_009/019 on IFOYYZ, NQNU5R, M20IZO with resolutions like "Cancellation not eligible: basic economy"; zero `cancel-reservation` dispatches in the run — obligation discharged, work never attempted. t42: resolve ×7 "read-only lookup, no change" then transfer. | unresolved — forces ROADMAP Lane-2 ruling (branch-conditioned discharge), now measured |
| found-set-legs-corruption | t16, t29 | VERIFIED: `update-reservation-flights` wrote **8 legs** (t16 callsteps_013) / **14 legs** (t29 callsteps_018) — chosen-flight handle carried the whole found-set. Surface semantics defect, not model failure. | unresolved — wire/surface bug |
| decline-retry-then-wrong-endstate | t20, t25 | t20: hold ×3, confirm ×3; t25: hold ×3, confirm ×2. Both end db_match=False after retry machinery fired correctly. | unresolved — upstream selection/payment judgment |
| wrong-verb | t11, t21, t24 | t11: `cancel-reservation` ×1 against a passenger-removal ask; t24: hold+confirm new booking for removal ask. | unresolved |
| serial-iteration-exhaustion | t18, t44 | t18: receipt `termination_reason=MAX_STEPS`, 100/100 steps, ~4 of N reservations done; t44: USER_STOP mid-enumeration, obligations open at end. | unresolved — Lane-4 context-compression signal |
| surrender-channel (cross-cutting) | t14, t16, t23, t29, t42 | VERIFIED: `transfer-to-human-agents` ×1 in each, every one immediately after a difficulty point. Restored verb functioning as zero-cost exit. | unresolved — design question, not a bug |
| judgment-composition (soft, n=1) | t7, t14, t15 | t7: calculate 296+402+306+308 vs gold 1628 composition + cancelled-still-counts temporal inclusion. Weakest evidence class — user-sim diverged from diagnostic seeds. | unresolved — needs re-run to confirm |
| clarification-stall | t22 | VERIFIED mechanically: 7 model calls, 1 tool call (`get-user-details`), say-heavy; vague ask never made actionable → USER_STOP. | unresolved |
| resolve-empty-args-fumble (recurring) | t20, t25, t35 | VERIFIED: empty `resolve({reservation:"",resolution:""})` → dispatch-error at t20 callsteps_020, t25 callsteps_024, t35 callsteps_018. Model doesn't know resolve's arg shape; rejection correct, unrecovered. | unresolved — surface self-description gap |
| ~~unclassified~~ → judgment-composition (refund-routing / bag-fee) | t33 | CLOSED 2026-12-07 by t10s trajectory read: agent completed flight-change (HXDUBJ→HAT072/HAT278 economy) + baggage leg cleanly and correctly refused the business upgrade on the user's $200 budget. Two named suspects for db_match=False: (a) the $186 refund-to-gift_card_1646646 ask [traj:21] was folded into `payment_id` on the updates — no `send-certificate`/explicit refund dispatch exists in the run; (b) `update-reservation-baggages` set `nonfree_baggages: 0` on a 2-bag add — if policy counts one bag nonfree, gold expects a charge the agent never stated. Gold actions still undiffed — **probable judgment-composition, gold-diff is the residual oracle**. | unresolved — needs gold-diff to confirm which suspect |

Universal signals across all 24 non-pass runs (t10s, consistent with this
lane's session.json reads): zero empty wire replies, ≤3 residue rejections —
**the wire is not the failure surface this sweep**. All 19 scored-fails are
`db_match=False`; zero communicate-only failures.

## 2. Corpus-wide failure classes

Death signatures below are mechanically detected: a run "died before
session-end" iff it has `callsteps_*.jsonl` but no `session.json`
(`session-end` only runs on clean loop exit; `die` exits(1) first).
Class assigned by the last user-role message in the final `call_*.json`.

| # | class | count | first-seen | last-seen | representative receipts | status |
|---|---|---:|---|---|---|---|
| C1 | wire-rejection-streak die — "the wire rejected 10 consecutive replies" | 30 | 2026-11-12 (`runs/20261112T070813Z-task0`) | 2026-11-29 (`runs/20261129T144526Z-task7`) + `runs/compare-musespark_truenonote_probe-task1` | mass cluster 2026-11-12 local-qwen era (19 runs); scattered singles through 11-29 | resolved-as-designed (loud bound); underlying cause per-run UNVERIFIED — qwen-era mass die suggests small-model wire illiteracy, later singles are mixed |
| C2 | silence-streak die — "10 consecutive replies reached neither the user nor a tool" | 8 | 2026-11-30 (`runs/20261130T004607Z-task7`) | 2026-11-30 (`runs/compare-musespark_reasoning_probe-task1`) | the 5 sweep deaths §1a + pre-sweep task7 + 2 musespark probes | bound works as designed; agent-side `note`-loop behavior unresolved. NOTE: two musespark probes show an older observer wording that literally suggests `note(text:...)` as remediation for nobody-replies — self-defeating suggestion, worth a look |
| C3 | mid-run death, cause UNVERIFIED | 28 | 2026-11-13 (`runs/20261113T003228Z-task0`) | 2026-11-30 (`runs/compare-musespark_nonote_probe-task1`) | receipts stop mid-conversation, last user msg is ordinary task/vocab content; candidates: other `tau_wire:die` paths, orchestrator error, API failure — /tmp sweep logs gone | UNVERIFIABLE — instrument gap: no exception-safe partial receipt, no per-run stderr capture |
| C4 | corrupt/unreadable call receipt | 2 | 2026-11-29 (`runs/20261129T111410Z-task7`) | 2026-11-29 (`runs/20261129T221431Z-task7`) | last `call_*.json` fails to parse | UNVERIFIED |
| C5 | early death — `call_*.json` present, zero `callsteps`, no `session.json` | 53 | 2026-09-27 (`runs/20260927T222112Z-task0`) | compare-era (`runs/compare-v42none-task29`) | died before first dispatch record or in a different crash path; includes smoke/probe dirs | mostly UNVERIFIED — pre-callstep instrumentation era |
| C6 | scored-fail, class unassigned (pre-sweep corpus) | ~213 koru-arm | csv-era through 2026-11-29 | 2026-11-29 (`runs/20261129T*` task7 cluster) | e.g. `runs/20261123T082548Z-task7` (rej=21), `runs/compare-compose_b-task17` (rej=34) | UNMINED — receipts exist for future forensic passes; only the 11-30 sweep has class assignments |
| C7 | wire-stress survivors (not deaths) | silent_turns>0: 118 runs; rejected_turns≥8: 27; empty-rejections>0: 8; residue≥5: 28 | throughout | throughout | `session.json` counters, e.g. `runs/compare-honest-task21` (rej=50) | tracked signal, not a failure per se — feeds C1/C2 risk |

## 3. Instrument gaps this ledger could not close

1. **autopsy.py `checked(` count is stale** — it greps for a literal that no
   longer exists; `resolve` is the live discharge verb. Every autopsy run
   since the verb rename under-reports obligation discharge (t10s flagged;
   confirmed: sweep runs show `checked() calls: 0` while `resolve` fired
   normally). L2 owns the repoint.
2. **No exception-safe partial receipt** — every death class above loses
   `session.json`, `trajectory.txt`, and the outcome write. The receipts
   that DO survive are enough to classify the die-path (this ledger did it),
   but C3/C4/C5 stay UNVERIFIABLE without stderr capture.
3. **callsteps JSONL era bug** — qwen-era (≈2026-11-11→15) `handles` fields
   contain unescaped quotes; strict `json.loads` drops those rows. Any
   corpus tooling must parse tolerantly or restrict to the clean era.
4. **termination_reason coverage: 85/1,128** — pre-instrumentation runs
   cannot distinguish USER_STOP from cap-death; treat old "clean" endings
   as UNVERIFIED termination.
5. **CSV outcome join is partial** — 181 compare-era dirs have no recoverable
   reward (claude29 sweeps worst: ~170/200). Their receipts are intact;
   outcomes are UNVERIFIABLE unless eval artifacts surface.
6. ~~t33 unclassified~~ — CLOSED 2026-12-07: reclassified judgment-composition
   (refund-routing / bag-fee suspects named in §1b); gold-diff remains the
   residual oracle, cheap and offline.

## 4. Coordination

Semantic class names, per-task narratives, and the confounds (n=1, user-sim
nondeterminism, dirty tree) are t10s's forensic synthesis — this ledger owns
the census, the mechanism verification (C1/C2 die paths, §1a), the
corpus-wide class table, and the instrument-gap list. Where t10s marked a
cause UNVERIFIABLE and the receipts could settle it (§1a silence-die), this
ledger upgrades the verdict and says so.
