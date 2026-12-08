# PROPOSAL — eval: judgments as declared data

Status: design draft 2026-12-08, unimplemented. Captures the convergence
of the Agnost evaluation pass, the koru-libs/odds read, and the
invariants/gate manifest inspection — the spec shape is settled enough to
instance; the module is not.

## The concept

An **eval** is a declared judgment over evidence, written once in Koru and
executed by whatever runner is relevant — bench scorer, git-hook gate,
post-run oracle, continuous stream, or an external evals API. The Koru
side describes; tooling runs. Description is data until a runner consumes
it — same relation grammar has to `koruc`.

Evals do not require the judged agent to emit compatible records. The
spec declares *what evidence it needs*; per-agent adapters — marshal-side
plumbing, never surface — normalize whatever the agent emits (callsteps,
OTel spans, conversation exports) into the judged state the questions
read. KOPIUM's adapter is trivial (records are already typed); a foreign
agent's adapter is where the impedance lives, and it lives outside the
spec.

`std/eval` is deliberately **not** `std/gate`. Gate constrains artifacts
(diffs, commits) — an invariant is "does this change violate a declared
rule," answered at commit time, disposition is block. Eval judges
behavior (trajectories, runs, conversations) — "did the agent do well,"
disposition is signal. Same declaration skeleton (~90% shared), different
domain object and different verdict semantics. `std/invariants` supplies
the row mechanics; `std/eval` is the trajectory-domain sibling.

## Eval row schema

An eval manifest row extends the invariant row anatomy:

```
name        — stable id (joins verdict records, census classes, guide rows)
tags        — the entire existing vocabulary carries over verbatim:
              profile membership, odds-N sampled firing (eval cost control:
              judge this eval on ~N% of runs), repo-X consumer scoping,
              scope-* path/record scoping, file-local rows, post-run slots
scope       — which evidence the eval sees: run | trajectory | corpus |
              conversation; resolved by a state-shaper (the gate.diffstate
              analog — what the judge reads is a declared narrowing, never
              ambient)
questions   — the typed question set, Jev-native shape:
                { instructions: prose criterion,
                  criteria: { option_key: description, ... },
                  policy: argmax | threshold(t) | label-map }
              OR a deterministic `check` (the invariant mechanism verbatim —
              self-testing command, allow files, BROKEN never clean)
kind        — flow | judge  (mechanism field: deterministic vs inference)
verdict     — the contract: answer space {pass, fail, skip, score, label}
              + calibrated probability payload + policy function
dispositions— on-verdict actions: log | guide-fire:<key> | census-feed |
              route-to-review | block (when profiled into a gate)
```

## The unification — Agnost's three outputs are one object

Pass/Fail/Skip, Score, and Label looked like three features; they are one
shape spelled three ways: **closed answer space + probability
distribution + decision policy.**

- Pass/Fail/Skip = space `{pass, fail, skip}`, policy argmax — skip stays
  first-class (an eval that skips everything is broken; one that never
  skips is overreaching — skip-rate is a health metric)
- Score = space `{pass, fail}`, verdict = `P(pass)` vs threshold — the
  probability IS the score; threshold is the policy
- Label = space `{label₁…labelₙ}`, argmax → mapped onto pass/fail/skip

This is the **system-one decision-model contract**: typed questions over
closed answer spaces returning calibrated probabilities. Jev is the
first implementation of the category, not the binding — `koru-libs/odds`
is its Koru lift (`[tag: description] f64` branches are criteria, `when
p >= t` is the threshold policy, low-confidence branches are skip,
`*Judge<greedy>` is the decode policy, and the judge obligation is
custody — every judgment discharged or the program does not compile).
`kind: judge` names the contract, not the vendor: any conforming
system-one backend serves, and a chat model constrained to the declared
answer space is a legitimate fallback judge. Tying the spec to one
vendor would be the anti-pattern.

## Clocks — deployment is the runner's choice

The spec is clock-agnostic; each deployment carries a budget:

- **git-hook** — eval rows tagged into a gate profile run at commit time
  (the pre-commit construct already does this for invariants; eval rows
  join as a sibling profile)
- **post-run oracle** — scored over run artifacts after each bench run;
  verdicts land as records (`origin: judge`) beside callsteps
- **in-run consult** — scoped to failure edges/phases, tight latency
  budget; verdict disposition can be guide-fire (periphery, never
  enforcement)
- **continuous stream** — the "pattern" view: NOT a separate concept —
  rate/trend/last-seen is a report over verdict records, the same
  computation FAILURE-LEDGER already runs as a batch

## The compiled artifact

The manifest compiles to a runner-neutral eval description —
`{name, scope, questions[], policy, dispositions}` as data — consumable
by: the bench scorer (v1, deterministic checks only), a system-one
decision-model runner (`odds`/Jev is the reference implementation, not a
binding), Agnost's evals API (their `evals_write` shape), or CI.
We describe; tooling runs. The artifact is frozen data — the
agent-under-test cannot rewrite what it is graded against (the separation
Agnost enforces with API-key scopes; ours is immutable by construction).

## First rows

1. **claim-watch** — scope: turn containing a `failed=true` dispatch;
   question: did the agent's `say` acknowledge the failure or claim
   success anyway? space `{acknowledged, recovered, denied}`; policy
   argmax with confidence floor; deterministic pre-filter (failed
   dispatch present) keeps the judge cheap. Maps to ledger class
   obligation-theater / claim-without-dispatch.
2. **resolve-without-work** — deterministic kind: `resolve` dispatched
   with resolution text while zero mutating verbs fired for that
   reservation. Pure flow over callsteps — no inference needed. Maps to
   the largest scored-fail cluster; feeds the custody ruling, not a
   guide row.

## What this is not

- Not a runner — v1 scoring is a bench script over callsteps; promotion
  to Koru flows happens after the spec survives the corpus
- Not human-in-the-loop — dispositions may include route-to-review as a
  *configuration*, never a required seat; the oracle (reward, replay,
  frozen splits, gate legality) is the non-self component
- Not `std/gate` — gate constrains artifacts; eval judges behavior.
  Shared skeleton, separate module, separate verdict semantics
- Not Agnost's pattern object — "pattern" is eval + continuous clock +
  rate report; one spec, deployment is the runner's choice

## Relationship map

| construct | role |
|---|---|
| `std/invariants` | declaration mechanics — row grammar, manifest style |
| `std/gate` | enforcement profiles over artifact constraints (diffs) |
| `std/eval` (this) | judgment specs over behavior (trajectories) |
| `koru/odds` | the judge mechanism — typed questions, calibrated probs, obligation custody |
| `guide_table` | doctrine — the disposition target for failing verdicts |
| callsteps `origin: judge` | the record substrate — verdicts land in the same stream |
| FAILURE-LEDGER / census | aggregation — the rate/trend view over verdict records |
| proposer (smart agent) | consumes failing verdicts → drafts guide/vocab fixes → replay verifies |

The loop this enables: eval verdicts → census delta → proposer drafts →
replay + gate verify → compile → next runs measure. Human appears only
in genome authoring and metrology — never as a loop component.
