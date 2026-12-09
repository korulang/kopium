# ABURO-COMMISSION — the kopium vision, restarted on Aburo

Status: commissioning brief, written 2026-12-05+. This document commissions
the restart of the kopium vision with Aburo as the execution engine. It is a
design document, not marketing: what was dreamed, what shipped instead, what
now exists — each claim receipted, each seam named. It commits to nothing
except the questions.

Authority markers, same convention as aburo `SPEC.md`: **RULED** (Lars ruled
it, fixed unless reversed), **MEASURED** (receipt exists, path cited),
**PROPOSED** (design recommendation, unproven), **OPEN** (unresolved — prose
here is not permission to improvise).

## 0. The mythology correction

The park record contains zero claims that Koru is the wrong language for
interpretation. Read it before repeating it.

What the original park (2026-05/06) actually contains:

- a **priority ruling** — the interpreter was set down because other work
  ranked higher, not because it was judged impossible or wrong-headed;
- **two measured defects** — `430_037` (field propagation) and `430_047`
  (grammar undecided), each pinned, neither fatal-by-nature;
- an **unresolved design cluster** — questions about what interpretation is
  for, left open because they are design questions, not because they are
  damning;
- **implementation drift** — the interpreter-server and full-server examples
  drifting from the vision, noted as drift, not as verdict.

The version that circulated afterwards — "5x slower than Python, retired" —
is explicitly repudiated in the park memory itself. It is folklore, not
record. 44 regression tests were marked ASPIRATIONAL with the note "deferred
pending a rewrite." Aburo is that rewrite — with one correction: it is not a
rewrite of the interpreter. It is a language designed for what interpretation
is actually for. The distinction is the whole document.

## 1. The three-way diff

### 1a. What was dreamed — kopium, load-bearing lines only

From `KOPIUM_RUNTIME.md` (stance committed 2026-08-13), the lines the
vision stands or falls on:

- **"KOPIUM is not an interpreter with a vocabulary bolted on. It is a
  vocabulary-parametric runtime: hand it a `register` block and it *becomes*
  an interpreter for that world — its wire grammar, its prompt, its
  enforcement table, and its growth mechanism are all derived from the
  declaration."** One declaration, four derived things: enforcement, prompt,
  grammar, flow-compiler.
- **Partial programs are the load-bearing capability** (Lars ruling
  2026-09-07, `concepts/frag-partial-programs.md`): "KOPIUM is a system to
  RUN partial programs. The agent's composition — several invocations in one
  turn, chained through handles the interpreter just issued — is the
  load-bearing capability, not a luxury."
- **A persistent world, cumulative growth**: the environment is a directory;
  define writes one flow file, import reads one, the prompt walks the
  directory; vocabulary persists across sessions, possession does not.
- **The wire is a grammar** — prompt and enforcement are the same bytes,
  both derived from the register block.
- **Terminating vocabulary** — "a finite set of verbs with finite
  signatures, bounded composition" — which is what makes a bespoke compiler
  small enough to live inside the runtime.

### 1b. What shipped instead — the compromised interpreters

The two koru-side example servers that carried the interpreter story
(`orisha/examples/interpreter-server`, `orisha/examples/full-server`):

- **stateless one-shot eval** — source in, answer out, nothing held across
  requests; the partial-program capability absent by construction;
- **a flat budget integer** — metering as a countdown, not a custody model;
  no phantom state, no per-resource ledger;
- **fixed scope** — the vocabulary compiled in, not a parameter; a second
  domain is a fork, not a declaration;
- **answer-instead-of-receipt** — failures collapse into strings or silence;
  nothing machine-readable for a host or an agent to branch on.

Each compromise is individually small. Together they are a different product:
an evaluator demo where the vision asked for a persistent,
vocabulary-parametric world. This is the drift the park record names. It is
a verdict on those examples, not on Koru and not on interpretation.

### 1c. What exists now — Aburo, measured facts only

- **`driver:run` returns one record.** MEASURED — the aburo-server evidence
  files carry it verbatim: `{complete, parseverdict, loweringnodecount,
  invocationcount, evalfailurecount, driverfailurecount, receipts[]}`. The
  receipts and failure classes are data in the record, not control-flow
  arms; a refusal is machine-readable, countable, and does not redirect the
  host's flow. (`orisha/examples/aburo-server/evidence-eval-*.txt`.)
- **Ordinal-ordered invocation evidence.** Each admission's receipts are
  ordinal in the record — invocation `n` lands in receipt slot `n`; the
  ordering evidence is positional, not reconstructed from logs.
- **The aburo-server example, live-verified 2026-12-05.** A compiled Koru
  HTTP server with the Aburo evaluator inside: admission over HTTP, receipts
  777→778 across two admissions (the counter survives between requests),
  `complete=1` on the success path, refusal classes green on the negative
  probes (unknown verb, unhandled shapes) — each probe a file in
  `orisha/examples/aburo-server/evidence-*.txt`.
- **AoC 2026 day 1, both parts, solved in-season.** Green evidence in
  `aburo-perf/capabilities/aoc2026/day01/` — `day1_aoc2026_cap1024.k` and
  `day1p2_aoc2026_cap1024.k`, real inputs, correct answers. A program with
  genuine composition and state, not a smoke test.
- **Evaluator, parser, lowering are written in Koru** (`aburo/src/:
  evaluator.k, parse_api.k, itemizer.k, lowering.k, driver.k, contract.k,
  vocabulary.k, membrane.k`) and compile natively into any host binary. The
  interpreter is not a runtime you embed; it is library code your binary
  contains.

## 2. Verdict table — park blockers, dead 6/7, one dead in letter only

Each blocker the park era knew, one line, current status:

| blocker | status | mechanism |
|---|---|---|
| `430_037` field propagation | dead | dissolved by redesign — Aburo's field access is structure, never selection (`frag-field-access-is-structure-never-selection`) |
| `430_047` grammar undecided | dead | dissolved — Aburo itemization is structural and ruled, not undecided (`SPEC.md` §2.1) |
| flat budget / no metering story | dead | replaced — custody and evidence are the model; metering was parked by Lars 2026-07-31 anyway |
| stateless one-shot eval | dead in letter, alive in substance | the receipt counter survives across admissions (777→778, live), but world state does not — type-proven fresh-zeroed per POST, 2026-12-05; the correction and the small mechanical fix are in R1 |
| fixed scope / vocabulary compiled in | dead | redesign — the vocabulary is a parameter of the composition, per the kopium stance Aburo inherits |
| answer-instead-of-receipt | dead | replaced — failure classes are ordinal data in the record |
| implementation drift as verdict | dead | corrected — drift was in the examples, never in the language; see §0 |

### The ONE surviving architectural truth

From `koru/concepts/frag-typed-at-runtime-is-not-interpreted.md`
(ruled direction 2026-07-31): a conversational system needs its **state**
typed at runtime — the resource's type, its current phantom, its outstanding
obligations must be live, because the fragment arrives after everything else
finished compiling. But interpreting **execution** is merely the expensive
way to get late binding. A fragment can typecheck against a *manifest* of
the bridge's handles and compile to native. What conversation demands is
that the type context be transportable, not that execution be late-bound.
And the cost lands right: you pay per handle parked on the bridge, not per
value in the program.

That truth survives the restart intact. Aburo does not contradict it — see
§3, which is the spine of this document.

### Live gaps — honest ledger

- **No runtime manifest/introspection surface exists.** The manifest the
  2026-07-31 fragment requires — what is `542fab`, what may a fragment do to
  it — has no implementation. Everything manifest-shaped is design
  reasoning, not measurement.
- **The silent-defect class is dying, not dead.** Two repros pinned in
  aburo-perf: the **capture-seed** repro (capture seed passing arrays
  verbatim — copy-on-write semantics violated at capture-write mutation
  sites; PERF-STATE.md phase-2A iterations 8–9) and the **multiline
  lowering anomaly** (multiline-string emission sites with fmt escapes,
  PERF-STATE.md line 553). Both are pinned as repros, neither is closed.
  "Dying not dead" means: the class is named and cornered, and work that
  pretends it is finished is lying.

## 3. THE CENTRAL DESIGN QUESTION

Aburo does not refute the manifest-compilation thesis. **It depends on it,
eventually.** The interpreter and the thesis are not rivals; they are two
ends of one road, and the question this commission exists to pose is where
they meet.

**Aburo-the-interpreter is the bootstrap plane.** It is correct — the AoC
evidence and the server probes say so. It is evidence-complete — the driver
record is the receipt surface the vision always wanted. And it is
slow-by-structure: the interpretation ceremony is semantic, not incidental.
Measured in aburo-perf: re-parse and re-lower inside evaluation is the
dominant cost (lower() ~4.6ms per invocation, re-run per admission in the
streaming path — "re-lowering IS the runtime"), copy amplification second
(memmove 35% of samples), scan amplification third. Debug day1-scale ran
~1650× behind python3 at 600 lines; ReleaseFast closed that to ~500×; the
native ceiling on that workload is only ~8× over python at 600 lines, which
means the target is finite but the interpreter cannot reach it. The slowness
is not a defect to apologize for — it is the bootstrap plane's shape,
measured so the lowering rung knows what it must dissolve.

**R3 is where Aburo and the thesis meet.** R3 — defined flows lowering to
native handlers at definition time, bounded by the terminating vocabulary —
is partial evaluation of partial programs **with evidence preservation**.
The kopium roadmap always said R3 was the summonable recompile. The
2026-07-31 fragment always said fragments should compile against a manifest.
These are the same sentence said twice, eight years of measurement apart in
spirit, five months apart in fact.

The open questions, posed and deliberately not answered — this is the design
space the commission hands to the work:

1. **What does lowering preserve?** The driver record is the evidence
   surface. When a flow lowers to a native handler, which evidence rows
   survive specialization — do receipts still arrive ordinal-ordered, do
   refusal classes stay machine-readable, is `complete` still computable?
   A lowering that answers faster but testifies less is not the product.
2. **What is the manifest in Aburo terms?** Are stores and captures — the
   typed runtime state Aburo already carries — the seed of the manifest?
   The 2026-07-31 fragment left minting unruled (bridge-side vs
   resource-type-side); Aburo's custody state is new evidence for that
   ruling, not an answer to it.
3. **What terminates the vocabulary?** The kopium bet — finite verbs,
   finite signatures, bounded composition — is what keeps the bespoke
   compiler small enough to live in the runtime. Whether Aburo's
   composition forms satisfy that bound as stated, or need it restated, is
   open.

Posed. Not answered. Any session that answers one without evidence has
failed the commission, not advanced it.

## 4. The ordered rungs

Each rung: what exists, what is missing, honest unknowns.

### R0 — the correctness floor

- **Exists:** driver record with evidence-complete failure classes; AoC 2026
  day 1 both parts green in-season; the aburo-server probes green.
- **Missing:** the two pinned repros closed — capture-seed, multiline
  lowering anomaly (both in aburo-perf). Correctness gates before any
  benchmark claim, per the Aburo scene.
- **Forcing function:** AoC continues — it is the receipt-generating
  workload that keeps correctness honest while everything above it moves.
  Unknowns: how much of the silent-defect class is still unnamed.

### R1 — the warm-state server

- **Exists:** receipts surviving across admissions in one process
  (777→778, measured).
- **The question the rung hung on is answered** (investigated 2026-12-05,
  type-proven from signatures, no probe needed). Negative, and it could not
  be otherwise: state does NOT survive across separate `driver:run`
  invocations — *cannot*. `run` (driver.k:834) has no state-in parameter
  and no state fields in its return record; `run-streaming` constructs
  fresh zeroed state per call via `initial-stream-state`
  (driver.k:673-701); `terminal` (driver.k:310) takes zero state params —
  continuity is dropped at the recursion bottom. The aburo-server today is
  the stateless interpreter-server shape: a fresh world per POST. The
  counter that climbed 777→778 is server-held evidence state, not world
  state — the probe measured a survivor, but not the one that matters.
- **The positive finding is bigger than the negative one:** the evaluator
  is already a pure state-transition function. `evaluate-stream`
  (evaluator.k:1753) takes prior cells, prior store counts, and prior
  seeded flags — plus activation rows, stream watermark, and mutation
  rows — as INPUT and exposes them as OUTPUT; `evaluate-core`
  (evaluator.k:1540) is likewise state-in/state-out. The driver already
  threads state *within* a run (driver-stream-tail recursion,
  driver.k:731/779) — only the run boundary discards it. And seeding is
  idempotent against incoming state: the evaluator.k seed loop guards on
  `alreadyseeded == 0`, exactly the property warm resumption needs — pass
  in seeded state, prior values survive.
- **Missing — mechanical, small:** a run-resuming sibling tor needs ~5
  state-in params plus matching state-out fields on the evidence record;
  `run-streaming` substitutes caller state for the zeroed init; `terminal`
  grows state-out. The server holds plain arrays (`[1024]i64` + `[32]i64`,
  trivially serializable) between POSTs. No evaluator change needed.
- **Honest seams, two:** (1) the closed-batch path (driver-loop at
  driver.k:613 → pub tor evaluate at evaluator.k:1730) does not thread
  state even intra-run — it hardwires zeroed startcells per invocation;
  state continuity is streaming-path-only today. (2) THE OPEN DESIGN
  QUESTION, and it is a language-design question for Lars, not a mechanical
  gap: lowering tables are re-derived per run from admitted source, so a
  warm world where different admissions declare different state roots has
  no coherent merge semantics yet — the static-root discipline assumes one
  program shape. This is what gates R1 now: not "does state survive" but
  "what does a warm world mean when the admitted program shape is itself
  per-admission."
- **Unknowns:** whether warm state composes with the evidence surface (does
  a stale receipt lie?), whether admission boundaries are the isolation
  unit or just an accident of the probe harness.

### R2 — sessions/bridges as the isolation unit

- **Exists:** the kopium lineage — bridge-held possession, session-scoped
  environments, the register block as the unit of vocabulary.
- **Missing:** an Aburo-side session object at all. Nothing yet
  discriminates one session's state from another's in one process.
- **Unknowns:** whether the session is a driver instance, a bridge instance,
  or a third thing; whether isolation is memory-only or also evidentiary
  (one session must not testify about another's receipts).

### R3 — native lowering of admissions

- **Exists:** the lowering layer itself (`aburo/src/lowering.k`), the
  kopium R3 charter, the 2026-07-31 manifest thesis, and a measured cost
  profile saying exactly what interpretation pays.
- **Missing:** everything. No admission has ever run native. The three
  central questions of §3 are this rung's design space.
- **Unknowns:** all three, plus one measured fact that constrains the
  answer — the native ceiling over python on day1-shape workloads is ~8×
  at 600 lines (~22× at 1M lines), so "compile it native" is necessary but
  the margin is finite and workload-shaped.

### R4 — growth (define/import live)

- **Exists:** the kopium precedent, landed and measured — REPL define,
  define-is-the-write-path, the world directory, vocabulary persists /
  possession does not (`KOPIUM_RUNTIME.md` §permanence). Stacking and late
  binding measured live 2026-09-23.
- **Missing:** any Aburo define surface. `SPEC.md` leaves persistence of
  user-defined verbs across turns explicitly **OPEN** (§1.1).
- **Unknowns:** whether Aburo's single-unit rule (no import system, ruled)
  and kopium's growth-by-import can coexist, and if so through which door —
  the bridge as growth carrier is the obvious candidate and is unproven.

**Deliberately absent: multi-tenant internet isolation.** The vision's
isolation unit is the bridge/session, not the internet client. Nobody has
chartered exposing this to hostile multi-tenant traffic, and this document
does not. A rung that is not listed is not a rung.

## 5. What this is not

- **Not a commitment to dates.** No rung has a deadline; the order is the
  plan, the calendar is not.
- **Not a claim the design is right.** §3 is three open questions. The
  correct posture toward them is measurement, and the incorrect posture is
  confidence.
- **Not backward compatibility with the dead Zig interpreter.** Nothing of
  the old implementation is a constraint. Greenfield/experimental — the
  same register the koru repo itself runs on: prioritize correctness and
  forward progress over compatibility; semantic cleanups and breaking
  changes are acceptable when they improve honesty or clarity.
- **Not a repudiation of the kopium measurements.** The composition-cost
  law (composition taxes serial dependence ~3×, pays on independence
  ~2.6×), the blind-composition correction (bound values write-only, an
  inspect affordance is a precondition on the composition thesis) — these
  are measured in kopium's frame and survive as constraints on any runtime,
  Aburo included.

## 6. Addendum — obligation/custody rulings, 2026-12-08 thread

Rulings from a design thread on exchanging the current implementation for
an Aburo-driven one. Each entry marks what it extends; nothing here
reopens a SPEC ruling. **RULED** entries are Lars's, made in the thread;
**PROPOSED** entries are the agent's steelman awaiting his confirmation.

- **R6.1 Custody lives in the bridge, full stop — RULED (reconfirms
  SPEC §1.2/§2.3 for kopium).** Aburo cannot mint resources or spell
  obligations; all obligation enforcement is bridge-side contract metadata
  derived from Koru declarations. For kopium this means the airline
  obligations (`held`, `reservation-open`, `resolve`) re-home as resource
  contracts on the scope's capability tors — no Aburo surface syntax is
  owed, and none should be added.
- **R6.2 Explicit runtime-scoped discharge — RULED (new bridge
  capability).** The bridge must expose a verb that drains every resource
  activation minted on behalf of a given runtime/attachment, returning
  the drained set and the undrainable remainder as machine-inspectable
  evidence. Automatic teardown only fires at runtime death; a persistent
  bridge serving request-scoped admissions never dies between them, so
  the explicit call is the request-end mechanism, not a nicety.
  Caller-discretionary: programs and hosts invoke it or do not.
- **R6.3 Drain ≠ discharge — RULED (reconfirms §2.3, applied to R6.2).**
  Canonical drains close; ambiguous-drain obligations are reported
  undrained, never silently resolved. The verb's return contract is the
  evidence surface — same shape as the driver record's failure classes.
- **R6.4 Lifecycle policies share the mechanism — RULED (reconfirms
  §6.4, applied).** Idle expiration, timers, and memory-pressure
  eviction are policy triggers over the same drain semantics: policy
  decides *when*, the verb defines *what*, and the evidence row looks
  identical regardless of trigger.
- **R6.5 Open obligations are a bridge query — RULED (new surface
  owed).** "What obligations are open" is bridge introspection data —
  activation refs, contract positions, legal dischargers, transition
  history — computed like `affordances()`/`vocabulary()`, never authored.
  Dissolves the kopium-side obligation census (`bench/obligation_graph.py`)
  and the phantom-type declaration layer.
- **R6.6 Mint-context provenance — RULED requirement (fills a §6.4
  OPEN).** Activations must carry mint attribution fine enough to scope
  "drained on behalf of runtime X" — per-mint runtime/attachment context,
  not merely per-type provenance.
- **R6.7 Possession dies with its runtime; data persists — RULED
  (restates `KOPIUM_RUNTIME.md` permanence for Aburo).** Request-scoped
  admissions drain at request end; agent sessions drain at session end.
  Stores, captures, and transcript carry forward warm; live activations
  do not. The lifetime unit is the minting runtime's lifetime.
- **R6.8 Obligation carrier is a first-class opaque reference —
  RULED.** Custodied entities cross the language as opaque bridge
  references: bindable via ordinary `: name` results, passable as verb
  args, serializable as authority tokens — never spelled as strings,
  never inspectable or fabricatable by program text. Refs were never
  meant to be strings; the string-returning airline verbs are the
  implementation gap this ruling closes. Payload data (reservation
  fields and the like) remains plain immutable text crossing by value
  per §6.4 — the obligation attaches to the activation, not the
  payload. Serialization format stays §6.4 OPEN; ref semantics are
  already RULED (bridge-lifetime-bound opaque authority token).
  References are strongly typed — a ref carries its resource's nominal
  base type, so verb signatures and dispatch validation can check type
  agreement while contents stay opaque. Opacity is total except for the
  type: an Aburo program can bind, pass, and serialize a ref, and
  nothing else; every real operation on a ref is a bridge dispatch.
- **R6.9 The full type lives in the bridge; wrong-state use is a
  bridge-reported runtime failure — RULED.** A ref's type is base type
  *plus* live custody/obligation state — the completeness that makes
  passing a reference in the wrong obligation state detectable. That
  completeness is bridge contract machinery, not Aburo surface syntax:
  Aburo needs no phantom annotations to be safe. A wrong-state dispatch
  surfaces as a runtime failure reported by the resource bridge —
  machine-inspectable evidence, same channel as every other custody
  violation (§2.3). This is the enforcement division: the bridge knows
  the full type; Aburo only ever sees the base type plus whatever the
  bridge chooses to report.
- **R6.10 State correctness is use-site enforcement — bridge-side and
  language-agnostic — RULED.** The obligation system's load-bearing
  case is not leak/balance but forcing a reference into the correct
  state at each use — the canonical example is database transaction
  state machines (open/committed/rolled-back, verbs requiring specific
  states). This is resource-bridge machinery serving every attached
  runtime, not an Aburo feature: the bridge holds per-activation state,
  checks verb-required states at dispatch, and returns the diagnostic.
  Future Lua/Python attachments (§6.4) receive the same enforcement —
  a verb's contract communicates incorrect use identically to any
  runtime. Consequence for sizing: contract metadata must encode full
  per-resource state machines (states, transitions, required-state per
  arg), not merely mint/discharge pairs.

**Considered and rejected:** a per-scope static check that every minted
obligation has ≥1 discharger. False invariant under §6.4 shared bridges —
cross-runtime discharge is lawful by design, and custody's unit is the
bridge, not the manifest. The runtime drain/teardown reporting of §2.3
already covers the failure mode; a gate encoding the wrong invariant is
worse than no gate.

## 7. Exchange work orders — parallel lanes, 2026-12-08

Everything above is ruled or measured; what remains is build. The driver
surface is measured (`aburo/src/driver.k:840`): `driver:run` returns a
fixed i64 evidence record — `receiptplainints` is the only payload
channel, no string/JSON field exists, and driver.k carries zero bridge
references. String results therefore cannot ride the driver record: they
live in bridge-owned result memory behind opaque refs (SPEC §3.1) and
return through a read surface (W2a), while the record stays numeric
orchestration evidence.

- **W1 — driver↔bridge capability seam (aburo; critical path).** Wire
  resource-bridge-backed dispatch into `src/driver.k`: capability
  contracts reach the Koru bridge, dispatch mints/returns custodied
  activations, and bridge-reported failures land in the driver record's
  evidence classes. `src/evaluator.k` already marks the seam
  ("runtime/session and bridge supply them"). Design constraint: Aburo
  binds results explicitly with `: name` — no auto-minted rN names
  (SPEC §3.1 RULED) — so the seam maps bridge refs onto explicit
  bindings, never Koru's session_bind rN machinery.
  Acceptance: an Aburo program dispatches a bridge capability that
  mints a custodied activation; wrong-state use surfaces as bridge
  failure evidence in the record.
- **W2 — bridge result surface + owed adds (koru; startable now).**
  (a) read/query verb returning result payload text/JSON by opaque ref —
  the airline string channel; (b) runtime-scoped discharge-all verb
  (R6.2); (c) open-obligations query (R6.5); (d) mint-context provenance
  on activations (R6.6); (e) per-resource contract state machines in
  manifest metadata (R6.10). All Koru-side, parallel with W1.
- **W3 — two-truths boundary (Lars ruling; PROPOSED below).**
- **W4 — agent loop port (kopium; blocked on W1–W3).** `tau-agent.k`
  keeps model I/O; the dispatch arm swaps `std/bridge:run` →
  `aburo/driver:run`; airline obligations re-home as bridge contracts
  (R6.1); `contract.k`/`vocabulary.k` gain string-payload coverage;
  prompt renderer over the manifest; seed/guide port.
- **W5 — warm-state persistence (koru+kopium; blocked on W1).** Bridge
  custody survives across admissions per R6.7 — session = runtime;
  plumbing, not design.

**W3 PROPOSED — reconciliation lives in the capability body.** Bridge
activation is custody truth; tau2 env is world truth. A mutating verb
wraps its tau2 call and discharges the bridge activation only when tau2
reports success — the body is the only place that sees both outcomes.
Bridge-level reconciliation would need tau2-aware hooks inside the
bridge: wrong layer, and it would make obligation honesty a bridge
feature instead of contract declaration. The contract declares
discharge-on-body-success; the body enforces it; the bridge audits the
record.

## Receipts

Evidence artifacts this document leans on, with paths:

- **aburo-server evidence files** — `~/src/orisha/examples/aburo-server/evidence-eval-chain.txt`,
  `evidence-eval-consume.txt`, `evidence-eval-store.txt`,
  `evidence-eval-unknownverb.txt`, `evidence-health.txt`,
  `evidence-static-fallback.txt`, `evidence-static-root.txt` — the driver
  record verbatim over HTTP, complete=1 / refusal classes (live-verified
  2026-12-05).
- **`~/src/aburo-perf/PERF-STATE.md`** — the perf lane's measured state:
  re-lowering-is-the-runtime probe (2026-12-04), profile decomposition
  (memmove 35%, parse chain dominant), comparator ceilings (zig 2.3ms /
  python 18.3ms at 600 lines), the capture-seed repro, the multiline
  lowering anomaly pin, and the arbiter t102 directive that every perf
  receipt carry ratio vs python3.
- **The verdict sent to arbiter t102, 2026-12-05** — the ruling context
  that produced this commission's framing of the central design question
  (item 9: Aburo depends on the manifest-compilation thesis eventually;
  R3 is where they meet).
- **The R1 verdict reported to arbiter t102, 2026-12-05** — state
  continuity across separate `driver:run` invocations type-proven absent
  by signature (`run` driver.k:834 — no state-in param, no state fields
  out; fresh zeroed init via `initial-stream-state` driver.k:673-701;
  `terminal` driver.k:310 stateless), and the evaluator type-proven a pure
  state-transition function (`evaluate-stream` evaluator.k:1753,
  `evaluate-core` evaluator.k:1540, intra-run threading driver.k:731/779,
  idempotent seeding guarded on `alreadyseeded == 0`); wiring mechanical
  and small; the merge-semantics / one-program-shape question named as the
  design gate on the warm server.
- **AoC 2026 solution programs** — `~/src/aburo-perf/capabilities/aoc2026/day01/day1_aoc2026_cap1024.k`
  and `day1p2_aoc2026_cap1024.k`, with `real.stdout` / oracle timings beside
  them; in-season, both parts, green.
- **Aburo sources** — `~/src/aburo/src/` (`driver.k`, `evaluator.k`,
  `lowering.k`, `parse_api.k`, `itemizer.k`, `contract.k`, `vocabulary.k`,
  `membrane.k`) and the authority marker convention in `~/src/aburo/SPEC.md`.
- **The substrate beliefs** — `~/src/kopium/concepts/frag-partial-programs.md`
  (partial programs as the product; the conditional composition-cost law;
  blind composition) and `~/src/orisha/koru/concepts/frag-typed-at-runtime-is-not-interpreted.md`
  (state typed at runtime, execution compiled; the manifest; pay-per-handle).
- **The vision** — `~/src/kopium/KOPIUM_RUNTIME.md` (stance, invariants,
  roadmap R1–R4) and `~/src/kopium/SCENE.md` (north star, what it says no to).

Uncertainty, stated as uncertainty: the exact present status of the
capture-seed and multiline pins (last seen in-progress in PERF-STATE.md
iterations 8–9, unverified closed or open at write time); whether the
park-era "44 aspirational tests" still carry that marker or have been
retired piecemeal since; and everything in §3, which is open by design.
