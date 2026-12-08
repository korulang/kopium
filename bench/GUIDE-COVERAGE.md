# GUIDE-COVERAGE — failure classes × doctrine coverage

Extraction pass 2026-12-08. Sources: `FAILURE-LEDGER.md` (sweep §1b + corpus §2),
`guide_table.txt` (44 rows), `STATUS-R4.md`. Question answered: which ledger
classes already have guide-table doctrine, which are surface/structure fixes,
which are model-failures periphery cannot reach.

## Headline

**Intersection is near-empty.** The guide table teaches vocabulary (bare tor
canonical use, `tor->branch` edge recovery, `keyword/*` intent triggers). The
ledger names behavior failures. Almost no failure class has a dedicated row —
the table was built from transition coverage, not from the census.

## Scored-fail classes (§1b, 19 runs)

| class | runs | guide coverage | verdict |
|---|---|---|---|
| resolve-empty-args-fumble | t20,t25,t35 | `resolve->error`/`*->error` edge fires, but no row teaches arg shape | **surface-gap** — design law says fix the structure: arg shape belongs in affordances/declaration self-description, not doctrine. Candidate: error result should render expected args |
| obligation-theater-resolve-without-work | t1,t23,t35,t37,t42 (+t21) | none — `resolve` bare row teaches discharge syntax, not discharge legitimacy | **enforcement class** — this is the custody ruling (Lane-2, branch-conditioned discharge). Guide can teach "resolve needs attempted-work evidence" but that's doctrine patching an enforcement hole. Deeper than guides |
| found-set-legs-corruption | t16,t29 | n/a | **code bug** — VERIFIED surface semantics defect (8/14 legs written). Interpreter/verb fix, not doctrine |
| wrong-verb | t11,t21,t24 | `cancel-reservation` bare row exists; no selection-guidance rows | **mostly model-failure** — semantic verb choice; a guide row is weak tea. Revisit only if affordances mislead |
| decline-retry-then-wrong-endstate | t20,t25 | none | **model-failure** — upstream selection/payment judgment after correct retry machinery |
| serial-iteration-exhaustion | t18,t44 | none | **structural** — Lane-4 context-compression signal; MAX_STEPS is the bound working |
| surrender-channel | t14,t16,t23,t29,t42 | none | **design-policy** — `transfer-to-human-agents` as zero-cost exit is a Lars ruling, then possibly a bare guide row on when transfer is appropriate |
| judgment-composition | t7,t14,t15 | none | **model-failure (soft)** — gold-diff residual oracle; weakest evidence class |
| clarification-stall | t22 | none | **model-failure** — ask-shape judgment; guide candidate only if pattern repeats |

## Corpus classes (§2)

| class | count | coverage |
|---|---:|---|
| C1 wire-rejection-streak die | 30 | resolved-as-designed bound; underlying = small-model wire illiteracy. Periphery can't fix grammar literacy |
| C2 silence-streak die | 8 | bound works; **`note`-loop observer wording is self-defeating** (suggests `note` as remediation for nobody-replies) — harness text fix, cheap |
| C3 mid-run death | 28 | instrument gap — needs exception-safe partial receipt |
| C4 corrupt call receipt | 2 | instrument gap |
| C5 early death | 53 | mostly pre-callstep era; UNVERIFIED |
| C6 unmined scored-fails | ~213 | **the extraction backlog** — census-lane pattern applies; this pass only covered the 19 classified |
| C7 wire-stress survivors | tracked | feeds C1/C2 risk; not failures |

## What this means for the proposer rung

The smart-agent proposer has three distinct work queues, not one:

1. **Guide rows to draft** (doctrine periphery): surrender-channel (pending
   ruling), clarification-stall (if it repeats), wrong-verb (weak). Small.
2. **Surface/structure fixes** (design law — fix the shape, not the model):
   resolve arg-shape self-description, found-set legs bug, C2 observer wording,
   C3–C5 receipt instrumentation. These are koru/bench code, not guide_table.
3. **Enforcement ruling**: obligation-theater — the only class that needs the
   custody machinery (verification owed before discharge). Largest single
   scored-fail cluster (6+ runs) and the one guides structurally cannot fix.

C6 (~213 unmined) is the real corpus for the proposer — the 19 classified runs
are the tip; the census lane pattern (mechanical detect → class → spot-check
receipts) scales to it.
