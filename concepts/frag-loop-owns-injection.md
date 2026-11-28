---
type: belief
id: frag-loop-owns-injection
provenance: landed 2026-11-28 — the bridge's firing rail was deleted in koru (62a12a472) and the kopium loop grew the analysis step in the same pass; smoke 20261128T010321Z is the first receipt evidence
ts: 2026-11-28
---

# frag-loop-owns-injection

**Injection is the loop's act, never the runtime's side effect.** The
interpreter executes wire and reports its transitions; the loop driving
it reads those transitions, consults the guide table, checks its own
ledger of what it has already taught, and decides what enters context.
Nothing enters context automatically, anywhere. A runtime that edits the
conversation it merely executes is two agents wearing one skin — the
dispatcher cannot know what the model has actually seen, so its dedup
ledger dedupes firings, not injections, and the two can never be
reconciled.

**The dedup ledger must live where the transcript lives.** Only the
entity that assembles `messages[]` knows what the model was shown. The
loop's ledger (`std/string-map` in a store column) records keys whose
teaching actually landed in the transcript — dedup against anything else
is dedup against the wrong truth.

**Seed content is negative-value, not zero-value.** Authored few-shot
content can't be reviewed at scale, and the model copies it verbatim —
the `r1.reservations[0]` unbound path in the old seed was copied into a
turn-1 dispatch error in a measured run. Zero seed is not a risk to
hedge; it is the experiment, and the first zero-seed smoke
(20261128T010321Z) shows valid turn-1 wire — the purified grammar
teaches what the broken seed untaught.

**Every injection must be receipt-visible.** `guide_NNN.json` — key,
receipt_call, text — makes the loop's decisions auditable against
`call_NNN.json` instead of inferred. Transparency is the oracle for
judging whether the redesign is smart; a mechanism you cannot audit is
a mechanism you cannot tune.

**Dynamic state rides the stream, never the system message.** The system
prompt is static by construction — grammar, vocabulary, policy — so the
prompt-prefix cache never busts; anything that changes per turn (held
handles, callable-now) is observed as the loop's own message where it
changed. Measured 2026-11-28 (localsmoke 20261128T013859Z): messages[0]
byte-identical across all five calls of a session, one sha, 14,186 chars
flat — before the move, every call re-rendered the afford block into
system and the hash churned every turn.
