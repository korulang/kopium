# KOPIUM Transparency Portal & Expert-System Context Roadmap

> **Pinned baseline (measured 2026-11-27, verified on disk):**
> - `kopium` repo: `/Users/larsde/src/kopium` at `HEAD 8ac20f3`
> - `koru` repo: `/Users/larsde/src/koru` at `HEAD 1e4048465`
> - Audited reference receipt: `bench/results/runs/20261127T131154Z-task7/receipts/call_001.json`..`call_006.json`, `resp_001.txt`, `callsteps_001.jsonl`
> - Legacy portal audited: `portal/` (5 files, currently pointed at 10 stale Nov 9–14 `logs/runs/*.jsonl` files)

---

## 0. Governing Thesis & Non-Negotiable Rules

### What we are building
KOPIUM is **not** a generic tool-calling harness competing on the official tau2 leaderboard. It is **an agent whose only tool is a Koru interpreter**, fusing a language runtime with a **state-driven expert system**:

1. **The Koru runtime (`std/bridge`) owns 100% of the wire grammar, vocabulary, and live handle state** — mechanically derived from the `register` block and parser, with zero domain prose leaked into `koru_std/`.
2. **`std/guides` (`*.guides.k`) owns authored domain teaching and progressive policy disclosure** — fired by program position/state (`tor`, `tor -> branch`) and graduated **once per session** via `bridge.guide.kz`'s `guide_fired` ledger so rules disclosed in history are never repeated.
3. **Full vocabulary stays visible at turn 0** so the model can plan and chain multi-step programs (do NOT hide locked verbs from `Your vocabulary:`). What gets cut from turn 0 is bloat, duplication, contradiction, broken seeds, and policy slices that only matter once a handle is minted (e.g., cancellation rules belong when `<reservation-known>` is minted, not before).
4. **Deferred for now (do NOT build in this pass):**
   - Order-1 Markov / n-gram transition priors over `bench/corpus/combined-r2r3-callstep.jsonl` (explicitly deferred by Lars).
   - Live interactive browser chat in `portal/` (strictly after Phases 1–4 are complete and verified).

### Hard guardrails (violation = stop immediately)
- **Preserve uncommitted work in BOTH repos.** Do NOT `git checkout`, `git reset`, or discard:
  - In `kopium`: `bench/native_protocol.guides.k` (added), `bench/airline_guides.k` (deleted), `bench/native_protocol.k`, `bench/airline-gate.k`, `bench/build-airline-gate.sh`, `bench/WIRE-GAP-ANALYSIS.md`, `challenges/`.
  - In `koru`: `koru_std/guides.kz` (guide upsert fix), `tests/regression/400_RUNTIME_FEATURES/480_GUIDE/480_002_guide_add_upsert/`.
- **Single recording source of truth.** `bench/results/runs/*/receipts/` (and `bench/results/localsmoke/*/receipts/`) written natively by `tau_wire.kz` IS the ground truth. Do NOT add a second Python logging stream.
- **Receipt first, always.** Never claim a prompt/grammar fix worked from reward numbers or stdout logs. Always inspect `receipts/call_NNN.json` (what the model saw), `receipts/resp_NNN.txt` (what it emitted), and `receipts/callsteps_NNN.jsonl` (what the interpreter executed).
- **Syntax is Lars's.** Do NOT invent new Koru language keywords or surface syntax. Work strictly within existing `koru_std` constructs (`std/guides:add`, `std/bridge`, `std/runtime`).
- **Koru stdlib safety.** Before running `zig build` or editing any file in `/Users/larsde/src/koru/koru_std/`, ALWAYS run:
  ```bash
  pgrep -fl "run_regression|zig build"
  ```
  If a suite is running anywhere (including worktrees), STOP and wait.
- **Zero paid API spend without Lars's explicit approval.** All verification runs MUST use local Ollama (`KOPIUM_API_URL=http://localhost:11434/v1/chat/completions`, `KOPIUM_REASONING=none`).

---

## 1. Forensic Autopsy of the Current System (Verified Ground Truth)

### Byte breakdown of `20261127T131154Z-task7/receipts/call_001.json` (16,288 chars total)

| Chars | Share | Section | Exact Source |
|---:|---:|---|---|
| 7,819 | 48.0% | `DOMAIN POLICY` (tau2 Airline Policy) | tau2 `init.policy` → `kopium/bench/tau-agent.k:160-171` |
| 4,423 | 27.2% | Grammar prose + examples + host verbs + obtain-via | `koru/koru_std/runtime.grammartext.kz` + `runtime.wiregrammar.kz` + `runtime.obtainvia.kz` |
| 2,783 | 17.1% | `Your vocabulary:` (19 `pub tor` + 6 host verbs) | Auto-derived by `koru/koru_std/runtime.scopeverbs.kz` |
| 1,070 | 6.6% | `CALLABLE NOW` (duplicates 11 `pub tor` lines) | `koru/koru_std/bridge.affordances-render.kz` → `kopium/bench/tau-agent.k:176-184` |
| 193 | 1.2% | `REPLY LANES` (triple-repeats grammar + host verbs) | Hardcoded in `kopium/bench/tau-agent.k:210` |

### Seven verified defects to eliminate

1. **Airline benchmark prose leaked into Koru universal stdlib** (`koru/koru_std/runtime.grammartext.kz:13,17`):
   - Line 13 injects airline refusal-tone coaching and *"When the user gives a name but no id, ask for the id — never derive one from the name"*.
   - Line 17 hardcodes airline field names: `` `u.user_id` ``, `` `{{ r.flights[*].x }}` ``, `` `{{ r.flights[0].x }}` ``, `` `{{ r.flights }}` ``.
2. **Dead pointer to removed `contract` section** (`koru/koru_std/runtime.grammartext.kz:31`):
   - Says *"The tool contract — every verb's full documentation and argument shapes — follows the vocabulary below"*. Nothing follows it (`contract()` was removed in `46fc178`).
3. **Direct contradiction on `{{ }}` splice depth (and stale lie in stdlib + guides)**:
   - Verified in `koru/koru_std/interpreter.paths.kz:127-194` (`resolveBoundPath`): **the interpreter DOES walk arbitrary nested JSON object paths (`{{ x.f.g }}`)** and stops only at arrays (`.list`) or scalars (`.scalar`).
   - Yet `koru/koru_std/runtime.grammartext.kz:17,25` and `kopium/bench/native_protocol.guides.k:26` falsely claim *"lifts ONE level only — a deeper path refuses"*, directly contradicting `native_protocol.guides.k:24,28` and `bench/tau_wire.kz:1278` inside the exact same turn (`call_002.json`).
4. **`CALLABLE NOW` duplicates vocabulary, busts KV cache, misses a newline, and dumps 888B of JSON instead of `r1`**:
   - `call_001.json`: `...what blocked youCALLABLE NOW —` (missing newline between `g` and `an` in `tau-agent.k:208`).
   - `call_002.json`: `koru/koru_std/bridge.affordances-render.kz:18-24` prints `h.handle_id` — which for airline JSON handles is the **entire 888-byte user JSON object** (`you hold: {"user_id": "daiki_muller_1116", ...}(get-user-details)`), NOT the binding name `r1`, even though `tau-agent.k:180` explicitly tells the model *"Phantom args take the binding name (rN), never the id string"*.
   - Mutating `messages[0]` mid-run destroys prompt-prefix caching AND repeats 11–12 `pub tor` signatures already shown 5 lines above.
5. **Auto-derived obtain-via lines omit borrowed handles** (`koru/koru_std/runtime.obtainvia.kz:40-58`):
   - Only inspects `ev.discharges` (`<!x>`), ignoring borrows (`<x>`). Prints `; no verb spends it` four times for `<found>`, `<user-known>`, `<reservation-known>`, `<chosen>`.
6. **Contaminated, syntactically broken 4-message synthetic seed** (`kopium/bench/tau-agent.k:477-485`, `kopium/bench/tau_wire.kz:1128-1135`):
   - Hardcodes real Task 7 reservation IDs (`XEHM4B`, `59XX6W`) and Task 0 user ID (`emma_kim_9957`).
   - Line 1 binds `| found u |>`, line 2 passes `reservation_id: r1.reservations[0]` (unbound `r1`!). In `20261127T131154Z-task7`, the model copied this verbatim on turn 1 (`resp_001.txt`), causing immediate `dispatch-error` on step 2 (`callsteps_001.jsonl`).
7. **Double-`say` transcript duplication, wasted `rN` bindings, and `*->error` misfiring**:
   - `kopium/bench/tau-agent.k:295` calls `observe(role: "assistant", text: source)`, and then lines 297/303 call `observe-says()` (`tau-agent.k:237-241`), which appends `say(text: ...)` as a **second consecutive assistant message** with `result: {"branch":""} bound: r2` in between (verified in `call_003.json` and `call_004.json`).
   - `koru/koru_std/bridge.guide.kz:119-122` (`guideBranchWord`) returns `"error"` whenever `t.failed` is true — causing local expression/binding failures (`dispatch-error`) to fire `guide *->error` (*"A call failed at the transport or environment layer"*).

---

## 2. Phase 1 — Receipt-Backed `portal/` (Build the Microscope First)

Do this BEFORE modifying prompts or Koru stdlib so every subsequent change is verified visually in the browser, never blindly.

### Data sources to read
1. **Primary:** `/Users/larsde/src/kopium/bench/results/runs/<run_id>/` (~998 runs)
   - `receipt.json`: `{ task_id, model, git_head, dirty, reward, db_check, ... }` (some dirs may lack `receipt.json` if crashed — handle gracefully).
   - `receipts/call_NNN.json`: exact OpenAI-compatible request body (`model`, `messages[]`, `temperature`, `max_tokens`, etc.).
   - `receipts/resp_NNN.txt`: raw wire text emitted by the model for call `NNN`.
   - `receipts/callsteps_NNN.jsonl`: one JSON object per executed step:
     ```json
     {
       "origin": "model" | "harness",
       "step": 1,
       "verb": "get-user-details",
       "args": [{"name": "user_id", "raw": "\"...\"", "value": "...", "ref": false}],
       "armed": ["found"],
       "branch": "found",
       "payload": "...",
       "bound": "r1",
       "handles": ["..."],
       "fired_guides": ["get-user-details"],
       "item_outcome": "result" | "dispatch-error" | "unhandled-branch" | ...,
       "failed": false,
       "error": null
     }
     ```
2. **Local smoke runs:** `/Users/larsde/src/kopium/bench/results/localsmoke/<stamp>/` (same `receipts/` structure; may not have `receipt.json`).
3. **Legacy compatibility (read-only tab/filter):** `/Users/larsde/src/kopium/logs/runs/*.jsonl` (the 10 Nov 9–14 files) — keep readable behind a `legacy` badge so nothing breaks, but default the index to `receipts` + `localsmoke` sorted newest-first.

### Files to modify in `portal/`
- `portal/src/lib/runs.js`:
  - Export `RECEIPT_RUNS_DIR` (`../bench/results/runs`), `SMOKE_RUNS_DIR` (`../bench/results/localsmoke`), `LEGACY_RUNS_DIR` (`../logs/runs`), all env-overridable.
  - Write clean loader helpers:
    - `listRuns({ source, query, model, reward, limit })` — fast directory scan (cache/stat metadata; do NOT parse all 998 `call_*.json` files on `/`; read `receipt.json` + directory mtime + count of `receipts/call_*.json`).
    - `loadReceiptRun(source, id)` — reads `receipt.json` (if present), pairs `call_NNN.json`, `resp_NNN.txt`, and `callsteps_NNN.jsonl` by index `NNN` (filtering out `origin === "harness"` steps into a collapsible toggle or separate sub-pill so model execution truth is clean).
    - `computeCallDiffs(calls)`:
      - For `call[0]`: compute a **system-prompt section breakdown** (char count + % for grammar, vocabulary, callable-now, domain-policy, etc.) and detect **injected synthetic/seed messages** (any `assistant` message appearing before the last initial `user` message in `call_001.json`, plus consecutive `user`/`assistant` pairs before the real task prompt — badge them clearly as `INJECTED SEED / CONTEXT`, NEVER as a live assistant execution!).
      - For `call[i]` (`i > 0`): compute a line-level diff of `messages[0].content` against `call[i-1].messages[0].content` (show `UNCHANGED` badge when byte-identical, or unified line diff when changed!) AND slice `newMessages = call[i].messages.slice(call[i-1].messages.length)` so the user immediately sees ONLY what entered context since the previous call (with a toggle to expand full history).
- `portal/src/routes/+page.server.js` & `portal/src/routes/+page.svelte`:
  - Paginated/filterable table (filter by source: `all | runs | localsmoke | legacy`; search by run id / task / model; filter by reward: `all | pass (1.0) | fail (0.0) | unscored`).
  - Columns: Run ID, Source badge, Timestamp, Task, Model, Calls, Reward, Git HEAD.
- `portal/src/routes/runs/[id]/+page.server.js` & `portal/src/routes/runs/[id]/+page.svelte`:
  - Accept `?source=runs|localsmoke|legacy` (or auto-resolve id across the 3 dirs).
  - Top header card: Run ID, task, model, reward, `git_head`, total calls, total system-prompt chars (call 1), and a **System Prompt Anatomy** bar showing exact char counts per section.
  - **Turn/Call-grouped timeline** (one collapsible card per `call_NNN`, expanded by default for Call 1 and any call with failures/guides):
    1. **System prompt delta**: Call 1 shows structured sections; Call `N > 1` shows `System prompt: UNCHANGED` or the exact line diff.
    2. **Context delta (what entered since Call N-1)**: displays only newly appended messages (`user`, `assistant`, tool results, guides, observer notes), with explicit `INJECTED SEED` badges on synthetic Call 1 pre-turns, plus a `<details>Full message array (K msgs)</details>` fallback.
    3. **Emitted vs Executed split (side-by-side 2-column grid)**:
       - **Left column — Emitted Wire (`resp_NNN.txt`)**: raw text line-numbered verbatim.
       - **Right column — Executed Steps (`callsteps_NNN.jsonl`, `origin: "model"`)**: one structured row per step showing:
         - Step `#`, `verb`, status pill (`OK` / `DISPATCH-ERROR` / `UNHANDLED-BRANCH` / `FAILED`)
         - Arguments table: `name`, `raw`, evaluated `value`, and `REF` vs `LITERAL` pill
         - Outcome: `armed` vs resolved `branch`, `bound` (`r1`), minted/held `handles`
         - `fired_guides` pills (click to view exact guide text that appeared in next call's context)
         - `error` box in red if failed
       - If `resp_NNN.txt` has more invocation lines than executed steps, show an explicit **"Not executed (halted earlier)"** warning so emitted and executed can NEVER be confused.

### Phase 1 Acceptance Criteria & Verification
1. `cd /Users/larsde/src/kopium/portal && pnpm build` passes with 0 errors.
2. Start `pnpm dev --host 127.0.0.1` and verify via HTTP + real browser inspection:
   - `/` loads in <500ms, shows `bench/results/runs/` newest-first (~998 runs), `localsmoke`, and `legacy` filter works.
   - `/runs/20261127T131154Z-task7` clearly shows:
     - Call 1 system prompt anatomy (16,288 chars broken down by section).
     - Call 1 messages 1–4 badged as `INJECTED SEED` (distinct from message 5 `daiki_muller_1116`).
     - Call 1 side-by-side: 3 emitted lines on left vs Step 1 `found` (`bound: r1`, `fired_guides: [get-user-details]`), Step 2 `dispatch-error` (`r1.reservations[0]`), Step 3 `dispatch-error` (`r.reservation_id`) on right.
     - Call 2 system prompt diff highlighting the `you hold:` mutation and newly unlocked `send-certificate`.
     - Call 3/4 context delta immediately exposing the duplicated `say(...)` assistant message.

---

## 3. Phase 2 — Purify the Koru Runtime Surface (`/Users/larsde/src/koru/koru_std/`)

> **Pre-flight:** Run `pgrep -fl "run_regression|zig build"` first. Do NOT proceed if any suite is active.

### 2A. Clean `koru_std/runtime.grammartext.kz`
Edit `/Users/larsde/src/koru/koru_std/runtime.grammartext.kz`:
- **Remove ALL airline-specific prose**:
  - Delete refusal-tone coaching (*"Shape a say for the exchange it ends..."*) from `WIRE_GRAMMAR_HEAD`.
  - Delete *"When the user gives a name but no id, ask for the id..."* from `WIRE_GRAMMAR_HEAD`.
  - Replace hardcoded airline identifiers (`u.user_id`, `r.flights[*].x`, `r.flights[0].x`, `r.flights`) with domain-neutral examples (`x.id`, `x.items[0].name`, `x.items`).
  - Delete the dead line 31: *"The tool contract — every verb's full documentation and argument shapes — follows the vocabulary below..."*.
- **Fix the `{{ }}` splice rule to tell the exact truth verified in `koru_std/interpreter.paths.kz:127-194`**:
  - Inside `"..."` strings, `{{ x }}` splices a scalar or bound value; `{{ x.a.b }}` walks nested JSON object fields; lists stop the path (`{{ x.items }}` renders the whole list; no `[i]` or `[*]` inside `{{ }}`).
  - In bare argument expressions (outside quotes), `rN.list[i].field` IS valid.
- **Keep prose ultra-tight** — target **<= 1,600 chars** for `WIRE_GRAMMAR_HEAD + WIRE_OUTCOMES_RULE + WIRE_BINDINGS_RULE + WIRE_GRAMMAR_TAIL` (down from ~3,800 chars), preserving every real rule the parser enforces with zero filler.
- **Fix `WIRE_GRAMMAR_EXAMPLES`** in `koru_std/runtime.wiregrammar.kz:18-41` only if needed (it is the fallback for ok-only scopes; `wireScopeExamples` already derives examples from the scope's real verbs). Note: tighten `wireScopeExamples` if its 4 examples are unnecessarily verbose, while keeping at least single-line arm, multi-arm, and chained threading.

### 2B. Derive BOTH `borrowed by` and `spent by` in `koru_std/runtime.obtainvia.kz`
Edit `/Users/larsde/src/koru/koru_std/runtime.obtainvia.kz` (lines 40–60):
- Currently it only scans `e2.discharges` (`<!name>`) and prints `; no verb spends it` when empty.
- Add a borrow scan over `e2.args` matching `a.phantom` where it is non-null, does NOT start/end with `'!'`, and its tail after `:` equals `c.obligation` (same check already used in `koru_std/runtime.wiregrammar.kz:108-112`!).
- Render cleanly:
  - `- <user-known> — minted by get-user-details(...) | found; borrowed by hold(user:), send-certificate(user:)`
  - `- <held> — minted by hold(...) | held; spent by release(held:), confirm(held:)`
  - Omit `; no verb spends it` whenever borrowed or spent verbs exist.

### 2C. Fix `you hold:` handle display in `koru_std/bridge.affordances-render.kz`
Inspect how `br.pool.handles` relates to durable `rN` bindings in `koru_std/bridge.*.kz` and `koru_std/interpreter.*.kz`:
- **Root cause of the 888-byte JSON dump:** `koru_std/bridge.affordances-render.kz:21` writes `h.handle_id`, which for value-carrying handles is the full JSON payload string!
- **Fix:** Look up the durable binding name (`r1`, `r2`, ...) in `br.env` whose value matches the handle (or record `binding_name` on `Handle` when minted in `bridge`/`interpreter`), and render:
  ```
  you hold: r1:<user-known> (get-user-details), r4:<reservation-known> (get-reservation-details)
  ```
  - If a handle has no durable binding name (legacy/unit test), fall back to a truncated short preview (`<= 40 chars`, never 888 bytes of raw JSON) + `<obligation_name>`.
- **Also ensure `std/bridge:grammar` ends with a trailing newline** (or `afford-note` prepends `\n\n`) so `...what blocked youCALLABLE NOW` can never concatenate without whitespace.

### 2D. Stop mapping local wire/expression errors to `*->error` in `koru_std/bridge.guide.kz`
Inspect `koru_std/bridge.guide.kz:119-122` and its callers (`fireGuideForEntry`):
- Currently:
  ```zig
  fn guideBranchWord(t: Interp.TraceEntry) []const u8 {
      if (t.failed) return "error";
      return t.branch;
  }
  ```
- When a step fails BEFORE/DURING dispatch due to an expression/binding error (`r1.reservations[0]` unbound), `t.failed == true` even though the verb never returned its `| error` branch — so `guide *->error` fires and lies (*"failed at the transport or environment layer"*).
- **Fix:** Check `TraceEntry` fields (`t.branch` vs `t.failed` vs dispatch-error kind). Only map to `"error"` when the verb actually resolved on its `error` branch or a real proc/transport error occurred; for local wire/eval errors (`UnboundName`, `FieldNotOnBoundValue`, invalid arg shape), do NOT fire `*->error` (leave `branch` empty so only the tor-level field-truth guide fires, or use a distinct `"wire-error"` key if a guide exists).

### Phase 2 Verification (in `/Users/larsde/src/koru`)
1. Rebuild compiler: `zig build`
2. Find every regression test that pins `WIRE_GRAMMAR_HEAD`, `obtainvia`, `affordances`, or `guide`:
   ```bash
   rg -l "This surface is a little alien|no verb spends it|you hold:|guide \*->error" tests/regression/
   ```
3. Update `expected.txt` ONLY for the tests whose intentional prose changed (e.g. `430_063_scope_grammar`, `440_017_bridge_grammar_renders_rules_and_inventions`), and add a new regression test pinning:
   - `obtainvia` emits `borrowed by` for `<x>` phantoms;
   - `affordances` emits binding name `r1:<type>` instead of dumping raw JSON payload;
   - local unbound-var dispatch error does NOT fire `*->error`.
4. Run filtered regression suite on all affected clusters (`430_*`, `440_*`, `480_*`) and confirm **exact test count** + `ALL TESTS PASSED`:
   ```bash
   ./run_regression.sh 430_063_scope_grammar 440_017_bridge_grammar_renders_rules_and_inventions 480_002_guide_add_upsert ...
   ```

---

## 4. Phase 3 — Clean `kopium/bench/` Prompt Assembly & Transcript Bugs

### 3A. `bench/tau-agent.k` & `bench/tau_wire.kz` cleanups
1. **Delete `REPLY LANES` triple-duplication** (`bench/tau-agent.k:210`). `say` and `note` are already declared in `Your vocabulary:` and documented once in the runtime grammar.
2. **Stop duplicating `pub tor` declarations in `CALLABLE NOW` AND stop mutating `messages[0]` mid-run**:
   - Keep `Your vocabulary:` (all 19 `pub tor` lines + derived `minted/borrowed/spent` graph) in the **static** system prompt `messages[0]` so prompt-prefix KV caching stays 100% hot across every turn AND the model can plan/chain across unlocked verbs.
   - Instead of pasting a 1,070-byte `CALLABLE NOW` copy of `pub tor` lines into `messages[0]`, inject ONLY the tiny 1-line live handle status (`held: r1:<user-known> | unlocked: send-certificate, hold`) either in the observation message after a handle changes OR as a 1-line turn footer — NEVER re-listing all 11–19 full `pub tor` signatures!
   - Verify `app/tau_wire:pick-model(afford: an, fallback: model)` (`tau-agent.k:205`) still works if `afford-note` changes format (read `pick-model` in `bench/tau_wire.kz` before changing what's passed to it!).
3. **Fix the double-`say` transcript bug & wasted `rN` bindings** (`bench/tau-agent.k:237-241, 294-305`):
   - Currently `act` appends `source` as `assistant` (line 295), then `observe-says()` appends `say(text: ...)` a second time (lines 297/303), and `result-verdict` appends `result: {"branch":""} bound: r2` in between!
   - **Fix:**
     - Do NOT call `observe-says()` when `source` was already observed as `assistant` (only append an extra say record if a multi-step wire emitted a `say` whose spliced text differed from raw `source`, and even then attach it to the step report rather than duplicating the assistant turn!).
     - Void `say(...)` / `note(...)` (empty branch & no payload) should NOT emit `result: {"branch":""} bound: rN` into the transcript or consume `rN` binding slots.
4. **Remove the contaminated, broken 4-message synthetic seed** (`bench/tau-agent.k:477-485` + `bench/tau_wire.kz:1128-1135`):
   - Delete the hardcoded `XEHM4B`, `59XX6W`, `emma_kim_9957`, and invalid `r1.reservations[0]` exchange immediately.
   - **Test zero seed first** (with clean grammar + derived `wireScopeExamples` already in `messages[0]`).
   - If local `qwen2.5-coder:14b` emits prose instead of wire on turn 1 without a seed, add back **at most ONE** 2-message synthetic exchange using clearly fake IDs (`alex_demo_0001`, `RES999`) whose wire actually **parses and runs cleanly** (`get-user-details(user_id: "alex_demo_0001") | found u |>\nget-reservation-details(reservation_id: u.reservations[0]) | found r |>\nsay(text: "Reservation {{ r.reservation_id }} is {{ r.status }}.")` — notice `u.reservations[0]`, NOT `r1.reservations[0]`!).
5. **Re-audit `dispatch-hint`** (`bench/tau_wire.kz:1273-1279`):
   - Now that `runtime.grammartext.kz` tells the exact truth about `{{ x.f.g }}` and `interpreter.paths.kz` already names the fields in `carries-no-field`, delete or slim `dispatch-hint` so it doesn't repeat a 340-char boilerplate wall on every error.

### 3B. Rebuild & Verify on `$0` Local Smoke
1. Rebuild both binaries (must clean `guide_table.txt` first so deleted rows don't linger):
   ```bash
   cd /Users/larsde/src/kopium/bench
   ./build-airline-gate.sh
   koruc tau-agent.k && mv a.out tau-agent-binary
   ```
2. Run a `$0` local smoke against Ollama:
   ```bash
   cd /Users/larsde/src/kopium
   KOPIUM_API_URL=http://localhost:11434/v1/chat/completions \
   KOPIUM_REASONING=none \
   PYTHONPATH=bench:/Users/larsde/src/tau2-bench/src \
   python3 bench/live_guides_smoke.py \
     --model qwen2.5-coder:14b \
     --turn "Hi, I'm emma_kim_9957. Please look up my account details." \
     --turn "And my most recent reservation, with its flights?" \
     --turn "Thanks, that's all."
   ```
   *(Note: if tau2 lives in a venv, use that venv's python; check `which python3` / `~/src/tau2-bench/.venv/bin/python`.)*
3. **Open the new `localsmoke` run in `portal/` and verify:**
   - System prompt `messages[0]` is **byte-identical across all calls** (KV cache preserved).
   - No airline prose in grammar section, no `contract` dead pointer, no `{{ }}` contradiction, no 888B JSON dump in `you hold:`, no `XEHM4B`/`emma_kim_9957` seed leak, no duplicate `say` messages, no `*->error` misfire on local errors.
   - Record exact before/after char count of `messages[0]` (expect KOPIUM overhead to drop from **8,469 chars → ~3,500–4,200 chars** before touching tau2 policy!).

---

## 5. Phase 4 — Progressive Policy Disclosure via `std/guides` (Expert-System Tuning)

Once Phase 3 is clean and verified in `portal/`, tackle the remaining **7,819 chars** (`DOMAIN POLICY`).

### Design principle (agreed with Lars)
- Do **not** dump cancellation, modification, baggage, and compensation policy walls into turn 0 before the agent even holds a user or reservation handle.
- Once a policy slice is disclosed into history by a guide, **never repeat it** (`bridge.guide.kz`'s `guide_fired` set already guarantees once-per-session firing!).
- Keep a switch (e.g. `KOPIUM_POLICY_MODE=staged` vs `full`, default `staged` once proven better) so we can A/B compare turn-0 size and pass rates cleanly on local smoke / small task sets.

### Concrete policy split
1. **Tiny Turn-0 Core (~600 chars, always in system context):**
   - Current time (`2024-05-15 15:00:00 EST`).
   - Role: airline agent (book, modify, cancel, refunds/compensation).
   - Global invariants needed *before* any tool call:
     - Obtain `user_id` before acting (never invent/guess an ID from a name).
     - Before any mutating action (book, modify, cancel, baggage, cabin, passengers), list details and get explicit user confirmation (`yes`).
     - Deny requests violating policy; transfer (`transfer-to-human-agents`, then `say(text: "YOU ARE BEING TRANSFERRED TO A HUMAN AGENT. PLEASE HOLD ON.")`) only when outside action scope.
     - *(Explicitly omit tau2's contradictory "only make one tool call at a time / never respond simultaneously" and snake_case `transfer_to_human_agents`!)*
2. **State-Disclosed Policy Slices in `bench/native_protocol.guides.k` (disclosed ONCE when the relevant handle/verb fires):**
   - **`get-user-details -> found`** (minted `<user-known>`):
     - Fix stale `"lifts ONE level only"` line in `native_protocol.guides.k:26` to match `interpreter.paths.kz`.
     - Disclose: membership tiers (`regular|silver|gold`), free checked-bag allowance table (regular 0/1/2, silver 1/2/3, gold 2/3/4 for basic/economy/business; extra bag = $50), payment rules (at most 1 travel cert non-refundable, 1 credit card, 3 gift cards; all IDs must be keys of `payment_methods`).
   - **`get-reservation-details -> found`** (minted `<reservation-known>`):
     - Disclose:
       - **Cancel rules:** ask reason; if any segment flown → transfer; eligible iff within 24h of `created_at`, airline cancelled, business cabin, or travel insurance covers health/weather; API does NOT enforce; refund 5–7 business days to original payment methods.
       - **Modify rules:** basic economy cannot change itinerary/dates (can change cabin if no segment flown); cabin uniform across all segments; price diff paid/refunded via single gift/credit card on profile; bags add-only ($50/extra), no adding insurance post-booking; passenger count cannot change (even by human).
       - **Compensation rules:** never proactive; never for regular + no insurance + (basic) economy; confirm facts first; silver/gold or insured or business: $100/pax for cancelled flight, $50/pax for delayed flight after change/cancel.
   - **`search-direct-flight -> results` & `search-onestop-flight -> results`** (minted `<found>`):
     - Disclose: **Booking rules:** flight must have status `"available"` (not delayed/on time/flying); cabin uniform across segments; max 5 passengers (collect first_name, last_name, dob); ask about travel insurance ($30/pax, covers health/weather cancellation).
   - **Pre-lookup policy questions edge case:** If a test/user asks a pure policy question before giving an ID (e.g. "how many bags do gold members get?"), note whether the model misses it on local tests; only add back the minimal rule to Turn-0 Core if an actual receipt proves it's needed.

### Phase 4 Verification
1. Rebuild (`./build-airline-gate.sh` + `koruc tau-agent.k && mv a.out tau-agent-binary`) and verify `guide_table.txt` row count & cleanliness (fix typos like `"the the user"` in `native_protocol.guides.k:28,36,66,74,78,90` while editing!).
2. Run `$0` local smoke scenarios covering:
   - Lookup + cancel check (verify cancellation policy fires ONCE on `get-reservation-details -> found` and NEVER repeats on a second reservation lookup!).
   - Flight search + booking inquiry (verify booking rules fire on `search-direct-flight -> results`).
   - Invalid/missing user ID (verify `get-user-details -> missing` fires cleanly without `*->error`).
3. Inspect every smoke run in `portal/`:
   - Target Turn-0 `messages[0]` size: **~4,000–5,500 chars** (down from **16,288 chars** — ~65–75% reduction!).
   - Verify consecutive call diffs show zero system-prompt churn and clean, single-shot guide injection.

---

## 6. Phase 5 (Deferred — Future Work Only)

Do **not** start Phase 5 until Phases 1–4 are verified and Lars gives the green light.

1. **Interactive chat inside `portal/`**:
   - Reuse `bench/kopium_agent.py`'s exact marshal and tau2's `to_json_str` / `model_dump()` serialization. **NEVER use `json.dumps(res, default=str)`** (produces Python repr strings like `user_id='x'`, breaking path projection and halting later wire steps).
   - Prove headlessly against a known-good exchange and compare receipts against `bench/live_guides_smoke.py` before adding any browser chat route.
   - Surface latency clearly in UI (`qwen2.5-coder:14b` takes ~30–45s per generation; a tool call takes 2 generations).
2. **Corpus-derived Markov transition priors** (deferred by Lars):
   - Harvest structural `(held_handle_types, last_tor, last_branch) → ranked winning next-call templates` (slotted bindings only, zero task/user IDs) from `bench/corpus/combined-r2r3-callstep.jsonl`.
   - Disclose via the same `std/guides` dispatch rail once Phases 1–4 baseline is measured.
