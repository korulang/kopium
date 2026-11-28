# challenger-2 — task5-collapse

## Autopsy (receipts, not trajectory)

Sealed run: `bench/results/runs/20261112T200519Z-task5/receipts/` — model `ollama/qwen2.5-coder:14b`, `KOPIUM_DEMO=1`, git_head `d1d7092`, 10 model calls.

Dumped every message of the final request (`call_010.json`, 29 messages) and all `callsteps_*.jsonl`.

**Exact mechanism.** Turn 1 wire program:

```
get-flight-status(flight_number: "HAT045", date: "2024-05-15") | ok f |>
say(text: "The status of flight {{ f.flight_number }} is {{ f.status }}.")
```

`get-flight-status` returns a **scalar** status word — `{"branch":"ok","value":"delayed"}` — bound to `f`. `say`'s `{{ f.flight_number }}` / `{{ f.status }}` then dispatch-errors:

```
'{ f.flight_number }' — the bound value 'f' carries no field 'flight_number'
'{ f.status }' — the bound value 'f' carries no field 'status'
```

`callsteps_*.jsonl` shows this exact invalid reply repeated **8 times** (8 `get-flight-status:result` + 8 `say:dispatch-error`), then 2 ordinary-prose replies → `kopium FATAL: the wire rejected 10 consecutive replies`.

**Which class survived the exemplar fix.** The `d1d7092` fix removed the prose-collapse *exemplar* from `demo-seed`. This specimen is the next class: **wire-ergonomics on `say`** — field-access on a scalar binding. The only guide that fired was `*-&gt;error` ("do not repeat the identical call"), which treats the symptom (retry loop) not the cause (wrong splice shape). Nothing taught that `get-flight-status`'s result is a scalar that splices bare.

Corpus provenance (`corpus/combined-r2r3-callstep.jsonl`, train-30): `get-flight-status` results are bare words (`"delayed"`, `"available"`, `"landed"`); `calculate` returns bare numbers; 58 `say` records use bare `{{ x }}` splices vs 84 field splices. The scalar-vs-record distinction is a real, corpus-attested wire rule — not a task artifact.

## Fix (one cog + periphery recurrence)

Two parts, both domain-general wire semantics — no task ids, flight numbers, names, or answer keys:

1. **`bench/airline_guides.k`** — new `say -&gt; error` guide row. Exact-edge rows shadow `*-&gt;error` for say dispatch-errors, so it fires on the *first* say splice failure with the shape rule.
2. **`bench/tau_wire.kz` + `bench/tau-agent.k`** — `dispatch-hint` tor + two call sites (`partial`, `dispatch-error` branches of `act`). The guide ledger graduates each row after **one firing per session** — replay showed the same refusal class recur at a *second* site (`{{ u.name.first_name }}` nested path, ~30 steps later) with `say-&gt;error` already spent, looping 8× to FATAL. `dispatch-hint` re-issues the same teaching on **every** report whose text names a splice-path failure (`carries no field` / `not bound`), landing the coaching at the error itself.

The `partial` hook matters: say dispatch-errors mid-reply surface as `partial` reports (runsteps `step N/M` format via `p.report`), not the `dispatch-error` RunError variant — the first hint attempt hooked only `dispatch-error` and never fired (verified: zero `directive:` in receipts).

## Full diff

```diff
diff --git a/bench/airline_guides.k b/bench/airline_guides.k
@@ -96,3 +96,5 @@
 std/guide:add(* -> error) { A tool call failed. Read the error payload words before acting: a policy refusal needs a corrected plan, a missing record needs the exact user id, and an infrastructure error is not the user fault. Do not repeat the identical call — change the argument that caused the failure. }
+
+std/guide:add(say -> error) { Inside say text, {{ x.f }} resolves one level into the record bound to x — {{ x.f.g }} always refuses; splice {{ x.f }} for a nested object. A bare word, number, or id is a scalar — splice it as {{ x }}, never {{ x.f }}. carries-no-field means shorten the path to one level; not-bound means bind x first. Resend the say; the call that produced x already answered, do not re-run it. }

diff --git a/bench/tau-agent.k b/bench/tau-agent.k
@@ -258,7 +258,9 @@
-| partial p |> observe(role: "user", text: p.report)
+| partial p |> app/tau_wire:dispatch-hint(text: p.report): dhint
+    |> std/fmt:fmt.blk { {{ p.report:s }}{{ dhint:s }} }: pm
+    |> observe(role: "user", text: pm)
     |> app/tau_wire:count-residue(text: p.report)
@@ -270,8 +272,9 @@
-| dispatch-error e |> std/fmt:fmt.blk {
-        {{ e.trace:s }}dispatch-error {{ e.event_name:s }}: {{ e.message:s }}
+| dispatch-error e |> app/tau_wire:dispatch-hint(text: e.message): dhint
+    |> std/fmt:fmt.blk {
+        {{ e.trace:s }}dispatch-error {{ e.event_name:s }}: {{ e.message:s }}{{ dhint:s }}
     }: m

diff --git a/bench/tau_wire.kz b/bench/tau_wire.kz
@@ -964,6 +964,22 @@
+// Recurring splice-path coaching. The guide table graduates each row
+// after one firing per session, but one episode can hit the same refusal
+// class at a SECOND site — the task5-collapse specimen looped
+// {{ u.name.first_name }} eight times with say->error already spent and
+// died prose-collapsed. This hint re-issues on EVERY dispatch-error
+// whose message names a splice-path failure, so the teaching lands at
+// the error itself, not once per session. Domain-general: the {{ }}
+// one-level/scalar rules are wire semantics, not airline policy.
+~pub tor dispatch-hint { text: string } -> string
+
+~proc dispatch-hint|zig {
+    if (std.mem.indexOf(u8, text, "carries no field") == null and
+        std.mem.indexOf(u8, text, "not bound") == null) return "";
+    return "\ndirective: {{ x.f }} splices ONE level into the record a call bound — {{ x.f.g }} always refuses, splice {{ x.f }} for a nested object; a bare word, number, or id is a scalar — splice it as {{ x }}, never {{ x.f }}. carries-no-field means shorten the path to one level; not-bound means bind the name first. Resend the reply — the call that produced the value already answered, do not re-run it.";
+}
```

`guide_table.txt` regenerates via `sh build-airline-gate.sh` (33 rows; do not hand-edit). Rebuild: `koruc tau-agent.k &amp;&amp; mv a.out tau-agent-binary` then `sh build-airline-gate.sh`.

## Verification

- `python3 gate_probe.py` → **24/24**
- `python3 guides-replay.py` → **93/93 + 4 dark** (`say-&gt;error` lands dark — say records are excluded from corpus `usable()`; allowed)
- **Falsifier replay** — `bench/results/runs/20261113T003114Z-task5/` — **completed, reward 0.0, NO FATAL** (was FATAL). `callsteps_*.jsonl`: say `{{ f.flight_number }}` dispatch-error → `say-&gt;error` fired once; next turn say succeeded (`{{ f }}` bare splice). `directive:` hint present in 6 request bodies. Episode later looped `get-user-details(demo_user_0001)` (invented id) but emitted wire programs to the turn limit — no prose collapse, no 10-rejection FATAL.
- **Sibling regression** — `bench/results/runs/20261113T003228Z-task0/` — **reward 1.0, NO FATAL** (task 0, refusal task; agent looped one say 5× but completed clean).

Env for all runs: `KOPIUM_DEMO=1 KOPIUM_API_URL=http://localhost:11434/v1/chat/completions KOPIUM_REASONING=none OPENROUTER_API_KEY=dummy OLLAMA_API_BASE=http://localhost:11434`, `~/src/tau2-bench/.venv/bin/python run_airline.py &lt;task&gt; --llm ollama/qwen2.5-coder:14b --agent-llm qwen2.5-coder:14b`.

## Honest limits

- **reward 0.0 on task 5.** The gate is absence of the packaged FATAL class, which held — but the trajectory is still poor: the model invented `demo_user_0001`/`RES12345`-style ids and looped `get-user-details` 5×. The fix breaks the collapse mechanism, not the underlying confusion that produced it.
- **`[watch]` leaks into `say` text.** A bare `{{ f }}` splice renders the whole result payload *including* the appended `[watch] identical call…` note — the user saw it verbatim ("The status of flight HAT045 is delayed\n\n[watch]…"). Pre-existing channel issue, surfaced by this fix; not addressed (out of cog scope — watch text rides inside `value`).
- **n=1 replay.** temp-0 agent + deterministic-ish sim made three replays near-identical until the hint landed; other trajectories are possible. The hint's recurrence is the load-bearing piece — the once-fired guide alone FATALED twice on the second splice site.
- **`dispatch-hint` matches substrings** (`carries no field`, `not bound`) — could theoretically fire on a non-splice error containing those phrases; none observed in corpus/run.
