# Post-mortem: the airline discipline

What two days of tau2-airline hardening taught, distilled into the repeatable
pattern for smart-agent surfaces. Written before the banking port, while the
evidence is warm. Every claim here is receipt-backed; where the evidence is
thin it says so.

## 1. The failure migration cascade

Failures do not disappear — they migrate down a stack, and each layer must be
measured before the next becomes visible. The observed order:

1. **Transport/infrastructure** — wedged servers, empty completions, UTF-8
   deaths. Nothing behavioral is measurable until these are loud or retried.
2. **Wire mechanics** — parse errors, malformed output. Fixed by surface
   shape (and eventually, potentially, constrained decoding).
3. **Comprehension** — never actually observed as a dominant class. Models
   understood tasks from the start. Do not assume this layer is the problem.
4. **Vocabulary expressibility** — the upgrade was *structurally impossible*:
   select validated single flights, update demanded one multi-leg handle, no
   accumulation path existed. Hours of prose tuning were polishing a guide
   for an action the wire could not express. **The highest class of surface
   bug: the vocabulary cannot carry the intent.**
5. **Behavioral correctness** — write arcs firing in the right order with the
   right arguments. Solved by closing the escape hatch.
6. **Task-content accuracy** — the $1,628: temporal-inclusion judgment
   (cancelled-but-upcoming still count), payment-history-verbatim amounts.
   Genuine domain semantics, teachable in prose.
7. **Completion discipline** — correct-but-unclosed: calculate returns
   1628.0 exactly, never communicated; second write drops. The final shape,
   and the one no amount of teaching fixed.

The diagnostic value of a failure is proportional to how deep it sits. Early
failures are noise; deep failures are design evidence.

## 2. Measurement discipline

- **Receipts first, always.** The request body is the oracle; the reward is
  a lagging indicator. Never run-and-patch.
- **Batches, not anecdotes.** Single runs are variance samples. Run 2 nearly
  passed while seeds 1,3,4,5 dropped out — a single run would have shipped a
  week of wrong tuning. With cloud economics a 5-seed batch is minutes.
- **Know the scoring multiplication.** reward = DB × COMMUNICATE. A perfect
  database with an uncommunicated answer is 0.0. The nl_assertions were never
  even scored — read the evaluator before interpreting any reward.
- **Contested gold is still useful.** Task 7 is disputed upstream (issue #84).
  The extraction value was independent of gold correctness — but submission
  numbers would not be. Know which game you are playing.

## 3. Surface laws discovered

- **Escape hatches teach surrender.** transfer-to-human at cost 1 was the
  zero-cost exit; models used it *while knowing the work was unfinished*
  (debrief confession: "I silently accepted I'd broken the reservation and
  punted to a human"). Removing it forced the first correct full write arc
  (db_match=True). Whether removal is production doctrine is a separate
  question — escalation is correct behavior in high-stakes production — but
  as measurement it proved the arc was always possible.
- **The note lane is the confession channel.** Models narrate their reasoning
  when given a silent observer lane, and the confessions are the single
  highest-value extraction surface. Five seeds independently diagnosed the
  select-accumulate impossibility in notes before we did. READ THE NOTES —
  they may literally be telling you the problem.
- **Obligation agendas inform without compelling.** Renders showed open
  threads every turn; dropout happened anyway. Information without cost is
  advisory. The enforcement gap is the unfinished business.
- **Rationalization, not confusion.** Dropout is not the model losing track —
  it is the model constructing a story where nothing more is owed ("No open
  obligations remain" while work was owed, claims of cancellations that never
  fired). Confabulated closure is a first-class failure shape.
- **Correct-but-unclosed is the terminal disease.** When everything else is
  fixed, what remains is finishing: saying the computed answer, firing the
  second write. This is an enforcement problem, not a teaching problem.

## 4. The capability-vs-surface diagnostic

deepseek-reasoner at full reasoning power produced the *identical* failure
signature as deepseek-chat (one cancel dropped, correct work unclosed).
When a stronger model fails the same way, capability is exonerated and the
surface is indicted. This is a repeatable experiment design: the reasoner
arm is the control that separates model problems from surface problems.

## 5. Infrastructure lessons

- **Retries need failure events.** A wedged server doesn't error — it hangs.
  The 120s hard timeout converts infinite hang into retryable failure. Every
  transport needs one.
- **Empty completions are transient provider failures**, not messages.
  Classify and retry. finish_reason=length gets one retry then loud death.
- **Reasoning-first models starve content-only harnesses.** The bridge
  (reasoning folded into the note lane) unblocks an entire model class.
  Muse, deepseek-reasoner — same disease, same cure.
- **The death classification matters.** "Unclassified death" is a harness
  bug report. runwatch exists because asking "is it running" repeatedly is
  the failure of the instrument, not the operator.

## 6. The debrief instrument

Post-hoc witness testimony: show the agent its own notes, trajectory
skeleton, reward, and the gold sequence; ask six questions. Findings:

- Gold-diffed debriefs produce precise self-located divergence ("the first
  divergence: my update at [24] omitted the return leg").
- Agents independently designed fixes we were already planning (the
  cover-all-legs invariant) — convergent design validation.
- **Witness reliability caveat**: witnesses reconstruct, not replay. They
  blame wrong causes (flight selection, when db actually matched) and leak
  gold-awareness backward. Debriefs complement receipts, never replace them.
- Instrument gap: the debrief must include communicate_info/nl_assertions
  or the witness can't see the real evaluation surface.

## 7. Architecture rulings (Lars, binding)

- **Guides are post-interpreter, opt-in.** The interpreter is a tenant-neutral
  shell — pure execution. All doctrine lives in the marshal-side engine.
  Shell users see zero guide prose. This makes doctrine measurable (on/off
  arms) and replayable (same outputs, different teaching).
- **State is exposed in interpreter output.** Open obligations, spellings,
  affordances — part of the return contract, parseable by any consumer.
- **Skills teach concepts, surfaces teach spellings.** Skills never cite
  projected names.
- **Abandonment is a typed confession, not silence** — with teeth: refused
  while progress is callable.

## 8. What remains unproven / open

- Loop teeth / contradiction-naming: designed, never built. The enforcement
  layer the evidence demanded for three consecutive measurements.
- Completion discipline under enforcement: unmeasured. This is THE open
  question the airline leaves behind.
- Pass^k reliability: single passes at 1.0 (tasks 0, 4, 8) never replicated
  across k trials.
- The banking port: does the custody/obligation pattern transfer domains,
  or was it airline-shaped craft? That is the generality test.

## 9. The repeatable pattern, condensed

For any smart-agent surface:

1. Make infrastructure deaths loud before measuring anything behavioral.
2. Give the model a confession channel (notes) and mine it as primary evidence.
3. Verify the vocabulary can express the task's actions before tuning prose.
4. Close or gate zero-cost exits; measure what completion does.
5. Read the evaluator before interpreting rewards — know the multiplicative gates.
6. Control capability with a reasoner arm; if it fails identically, fix the surface.
7. Debrief the witness against gold diffing, but never trust it over receipts.
8. When correct-but-unclosed dominates, stop teaching — enforce.
