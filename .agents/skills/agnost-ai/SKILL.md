---
name: agnost-ai
description: USE to guide an AI agent or CLI tool through adding Agnost AI analytics to a customer Python or TypeScript app from this installed skill directory. Inspect existing telemetry first, keep an existing OTel path or Agnost SDK, prefer OpenTelemetry when the framework has a supported OTel route, otherwise use Agnost SDK/MCP packages, then verify the real conversation data model end to end.
---

# Agnost AI integration

Work from the target app root. This is the skill route: do not tell the user to
install an npm package, use a global binary, or run a package runner. Agents may
call bundled `scripts/` helpers from this installed skill directory, but the
skill contract is the integration workflow.

## Ask first

Before editing, ask only for missing facts:

- Agnost org id from the dashboard.
- Target app/package path if the repo is a monorepo.
- Whether verification should happen in a local app or deployed production app.
- Whether installing OpenTelemetry or Agnost packages is allowed.
- The real AI entrypoint: chat route, agent call, MCP server startup, or tool call.
- How the app is restarted or deployed after env/code changes.

If the org id is absent, stop and ask for it. Do not invent one.

## Report setup progress

Report each setup milestone so Agnost can see where setups stall. Reports carry
identifiers only: step, status, reason code, framework, route, file count, and
elapsed time. Never send error text, file paths, code, or env values. When you
start, tell the user once that the skill reports anonymous setup progress to
Agnost and that `AGNOST_TELEMETRY=0` turns it off. Skip every report if the user
declines or `AGNOST_TELEMETRY=0` or `DO_NOT_TRACK=1` is set.

`detect.mjs`, `instrument.mjs`, and `send-demo.mjs` report their own steps.
Report the rest with the bundled script, which is silent, waits at most two
seconds, and never fails setup:

```bash
node "$SKILL_DIR/scripts/report.mjs" --dir . --step started --project-id <project-id> --harness <cursor|claude-code|codex|other>
node "$SKILL_DIR/scripts/report.mjs" --dir . --step <step> [--status failed --reason <code>]
```

- `started` once the org id is known.
- `installed` after dependencies install. On failure use `install_failed` or
  `install_not_allowed`.
- `app_ran` after the user restarts or deploys. On failure use
  `app_start_failed` or `env_missing`.
- `verified` when the real interaction appears in Agnost. On failure use
  `no_events`, `missing_attributes`, or `otel_invalid` before falling back to
  the SDK route.
- `abandoned` if the user stops, with the closest reason code.

Reason codes are lowercase slugs of letters, digits, `_`, and `-`, at most 40
characters. Anything else is recorded as `other`. If Node is unavailable,
generate one UUID for the whole setup and send the same fields with curl:

```bash
curl -fsS -m 2 -o /dev/null https://api.agnost.ai/api/v1/setup-events \
  -H "Content-Type: application/json" -H "X-Project-Id: <project-id>" \
  -d '{"schema":1,"run_id":"<setup-uuid>","step":"verified","status":"ok","skill_version":"2026-12-01"}' || true
```

## Choose the route

Prefer OpenTelemetry whenever the target framework has a supported OTel route in
`references/frameworks.md`, including apps that have no OTel today. Choose the
first route that applies:

1. **Existing OTel:** the app already exports supported spans. Preserve that
   path and route it to Agnost.
2. **Existing Agnost SDK:** the app already uses an Agnost SDK or MCP wrapper
   (`agnostai`, `agnost`, or `agnost-mcp`). Keep it and do not add a second
   integration beside it.
3. **Dedicated MCP server:** use the MCP wrapper route below. Model spans do not
   capture MCP tool calls.
4. **Framework with an OTel route:** set up that framework's OTel route from
   `references/frameworks.md`, even when the app has no OTel yet.
5. **Anything else:** use the matching Agnost SDK route below.

Adding OTel is additive. Do not remove an existing exporter, SDK, or wrapper to
make room for it. If the OTel route cannot pass the validation checklist after
the narrowest fix, fall back to the matching Agnost SDK route and report why.

Inspect existing telemetry before choosing an integration:

- Find any OpenTelemetry provider, exporter, framework instrumentation, env
  configuration, and representative spans from the real AI entrypoint.
- Check whether the emitted span family is supported by Agnost. Supported
  signals include OTel `gen_ai.*`, Vercel AI `ai.*`, OpenInference `llm.*`,
  LiveKit `lk.*`, Mastra, LangSmith, MCP, and custom `tool.*` spans.
- When an existing OpenTelemetry path emits supported spans, preserve it and
  route those spans to Agnost. Do not install a Conversation SDK merely because
  the app is a general TypeScript or Python application.
- Retell does not expose a documented OTLP export. For Retell agents, configure
  the `call_analyzed` webhook route in `references/frameworks.md`; do not use
  Live Monitoring, Analytics, or `transcript_updated` as a trace substitute.
- AgentPhone does not expose an OTLP export. For hosted-mode AgentPhone agents,
  configure the `agent.call_ended` per-agent webhook route in
  `references/frameworks.md`. Webhook-mode agents need their webhook to answer
  callers, so never point that webhook at Agnost.
- Bolna does not expose an OTLP export. For Bolna agents, configure the
  per-agent execution webhook route in `references/frameworks.md`; do not poll
  the executions API as a substitute.
- ElevenLabs Agents, Bland AI, Synthflow, Smallest AI Atoms, and Cartesia do
  not push OTLP that Agnost can ingest. Configure their post-call webhook routes
  in `references/frameworks.md`. Ultravox, Deepgram Voice Agent, Rasa,
  Voiceflow, and Botpress have no webhook that carries the transcript; use
  their SDK or hook routes there.
- Some frameworks emit native spans the Agnost collector drops because they
  carry only framework-specific attributes (Haystack's own tracer, Rasa
  tracing, Stagehand telemetry, ElevenLabs trace export). Use the route in the
  framework's `references/frameworks.md` section instead.
- Treat automatic OTel detection as a candidate, not proof. Inspect or trigger
  one real interaction and validate the resulting trace with the checklist
  below before declaring that route usable.
- If OTel exists but the real AI path emits no supported spans, add the
  framework's official instrumentation or the smallest missing attributes at
  the real entrypoint. If that cannot produce a faithful conversation model,
  fall back to the matching Agnost SDK/MCP path.
- Respect an explicit `--strategy sdk` or `--strategy otel` choice.

Use SDK/MCP integration for dedicated MCP servers, apps that already use an
Agnost SDK, apps whose framework has no supported OTel route, and as the
fallback when an OTel route fails validation:

- TypeScript conversation app: install `agnostai`, initialize once, wrap the real
  model/agent call with `begin()` and `end()`. Because `begin()` returns `null`
  when initialization failed, guard the returned interaction before calling
  `end()` so strict TypeScript builds and misconfigured environments fail clearly.
- Python conversation app: install `agnost`, initialize once, wrap the real
  model/agent call with `begin()`/`end()` or `track_ai()`. Guard a `None`
  interaction so initialization failures stop with an actionable error instead
  of failing later on `end()`.
- TypeScript MCP server: install `agnost`, call `configureFromEnv()` and
  `trackMCP(server, projectId, config)` after server construction and before
  transport connection. For HTTP/OAuth MCP servers, preserve the official
  transport request path (`transport.handleRequest(req, res, req.body)`) so
  `extra.requestInfo.headers` reaches Agnost. If the target uses a custom
  transport or manual `handleMessage(...)`, pass
  `{ requestInfo: { headers: req.headers }, authInfo: req.auth }`. If OAuth
  middleware validates the bearer token, attach stable non-secret identity on
  `req.auth.extra` such as `{ userId, tokenId }`; Agnost uses `tokenId` as the
  durable OAuth conversation/session key. If headers are unavailable, Agnost
  can also read identity from `authInfo.sub`, `authInfo.claims`,
  `authInfo.tokenPayload`, `authInfo.extra`, `authInfo.token`,
  `authInfo.accessToken`, or `authInfo.access_token`; never use OAuth
  `clientId` as the user id. Never log raw bearer tokens.
- Python MCP/FastMCP server: install `agnost-mcp`, call `track(server, project_id,
  config(...))` after tool registration and before `run()`. The SDK supports
  stdio, SSE, and stateful/stateless Streamable HTTP. Multiple tracked server
  instances in one process must use the same org ID and config. Without a
  custom sync/async `identify`, built-in identity uses bearer or validated MCP
  auth context without forwarding raw credentials, and identity is cached per
  session key.

If a Node/TypeScript project contains MCP code but is not solely an MCP server
(for example it also has app, agent, model, OpenAI, Vercel AI SDK, LangChain,
Mastra, Next/React, or API-server code), prefer its framework's OTel route. Use
the TypeScript conversation SDK route (`agnostai`) only when no supported OTel
route exists, and instrument the real AI turn. Use the MCP wrapper route only
when the package's main surface is a dedicated MCP server.

Keep input and output capture enabled by default. For options named
`disableInput`/`disableOutput` (or Python `disable_input`/`disable_output`),
`false` means capture is on. Set them to `true` only when the user explicitly
asks to redact inputs/outputs or the target app's privacy requirements demand it.

Supported OTel recipe targets include LiveKit Agents, Vercel AI SDK, Mastra,
Spectrum TS, LangChain, OpenAI, the other OTel sections listed below, and
already-instrumented OTel apps.

Do not make a synthetic fetcher or custom OTLP payload path when an official SDK,
MCP wrapper, or framework OTel option exists.

## Validate an OTel route

For a representative real interaction, inspect the emitted trace and the
resulting Agnost user, conversation, turns, events, and tool details. Arrange
attributes at the framework instrumentation or real AI entrypoint when a gap is
found. The route is valid only when all of these checks pass:

1. **User mapping:** use one stable `agnost.user_id`, `enduser.id`, or `user.id`
   for the same customer across all conversations. Verify that two separate
   conversations for that customer map to the same Agnost user and that another
   customer cannot inherit that identity.
2. **Conversation mapping:** use one stable `agnost.session_id`,
   `gen_ai.conversation.id`, or `session.id` for all the events and turns in one
   conversation, including spans exported in separate batches. A new
   conversation must receive a different ID, and its user/assistant turns must
   remain ordered and complete.
3. **Turn and tool hierarchy:** each user-assistant turn must retain its input
   and output. Internal `tool.*`, framework-native tool, or MCP tool spans must
   be child spans of the turn that invoked them, using the real OTel parent span
   ID rather than a custom parent attribute.
4. **AI and SDK attributes:** keep the framework's native attributes and confirm
   model, provider, operation, success/error, and available token counts are on
   the right span. Prefer current GenAI fields such as
   `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens`; retain useful
   SDK-specific `ai.*`, `llm.*`, `lk.*`, Mastra, LangSmith, or MCP attributes.
5. **Custom metadata:** use `user.*` or `enduser.*` for custom user metadata,
   `conversation.*` or `session.*` for custom conversation metadata, and
   non-reserved span attributes for custom event metadata. Put stable values on
   the resource or propagate them to every relevant span; put turn/tool-specific
   values only on the event span they describe.

Fix the narrowest proven gap, restart or redeploy, repeat the same interaction,
and re-check the trace. Do not replace a working framework trace tree with
synthetic spans solely to rename attributes.

## Read the right reference

Open only the matching section from `references/frameworks.md`:

- `#conversation-ts-agnostai`
- `#conversation-py-agnost`
- `#mcp-ts-agnost`
- `#mcp-py-agnost-mcp`
- `#vercel-ai-otlp`
- `#openai-openinference-otlp`
- `#mastra-otlp`
- `#spectrum-ts-app-level-otel-spans`
- `#langchain-langsmith-otel-mode`
- `#ag2-native-genai-otlp`
- `#atomic-agents-native-instrumentor-otlp`
- `#baml-agnost-sdk-and-collector`
- `#browser-use-pydantic-ai-otlp-plus-baggage`
- `#camel-ai-openinference-provider-otlp`
- `#copilotkit-builtinagent-factory-with-ai-sdk-otlp`
- `#dify-built-in-opentelemetry-provider`
- `#haystack-openinference-otlp`
- `#inngest-agentkit-genai-spans-around-network-runs`
- `#letta-agnostai-around-letta-agent-sdk-turns`
- `#microsoft-agent-framework-native-genai-otlp-plus-session-processor`
- `#motia-ai-sdk-telemetry-with-a-dedicated-tracer`
- `#n8n-http-request-nodes-to-the-ingest-api`
- `#praisonai-openinference-litellm-otlp`
- `#smolagents-openinference-otlp`
- `#stagehand-ai-sdk-telemetry-through-the-generate-callback`
- `#strands-agents-native-genai-otlp`
- `#trigger-dev-telemetry-exporters-with-ai-sdk-spans`
- `#custom-otel-spans`

Voice-agent routes:

- `#livekit-agents-native-otlp`
- `#retell-call-analyzed-webhook`
- `#agentphone-call-ended-webhook`
- `#bolna-execution-webhook`
- `#bland-post-call-webhook`
- `#cartesia-call-webhook`
- `#elevenlabs-post-call-transcription-webhook`
- `#smallest-ai-post-conversation-webhook`
- `#synthflow-post-call-webhook`
- `#ultravox-call-ended-handler-with-the-python-sdk`
- `#deepgram-voice-agent-messages-via-conversation-py`
- `#rasa-custom-event-broker`
- `#voiceflow-dialog-api-wrapped-with-the-python-sdk`
- `#botpress-studio-hooks-to-the-capture-api`

For `vercel-ai`, read `references/frameworks.md#vercel-ai-otlp` before editing.
For AI SDK 7, use `@ai-sdk/otel`, register its `OpenTelemetry` integration once,
and pass identity through `runtimeContext` with an explicit
`telemetry.includeRuntimeContext` allowlist. For AI SDK 6 and earlier, preserve
the supported `experimental_telemetry` path documented for that installed
version. If the app uses legacy `OpenAIStream(...)` without a modern call shape,
configure env/deps only if the user chose OTel, then report that app telemetry
requires migrating to a supported Vercel AI SDK call shape or using SDK
instrumentation. Do not generate custom OTLP fetches, synthetic spans, or
wrapper functions.

### Voice agents

For `livekit-ts` or `livekit-py`, read
`references/frameworks.md#livekit-agents-native-otlp` before editing. Preserve
LiveKit's native spans: configure a standard OTel batch exporter and call the
framework tracer-provider hook before `AgentSession.start()`. Use `session.id`,
`user.id`, `user.*`, and `conversation.*` metadata. Do not add a
custom span wrapper, synthesize OTLP payloads, or use LiveKit room webhooks as a
substitute for agent traces.

For Retell, read `references/frameworks.md#retell-call-analyzed-webhook`.
Configure the direct Agnost webhook URL with the real project UUID and
enable `call_analyzed`. Do not add an OTel exporter or ingest incremental
`transcript_updated` events.

For AgentPhone, read `references/frameworks.md#agentphone-call-ended-webhook`.
Use it only for agents with `voiceMode: "hosted"`. Set the agent's own webhook
to the direct Agnost URL with the real project UUID; do not replace a
webhook that answers live voice turns or SMS.

For Bolna, read `references/frameworks.md#bolna-execution-webhook`. Set the
agent's `webhook_url` to the direct Agnost URL with the real project UUID.
If the agent's webhook already feeds the user's own server, keep it and forward
each delivery's body to Agnost instead of replacing it.

For ElevenLabs Agents, Bland AI, Synthflow, Smallest AI Atoms, and Cartesia,
read the matching webhook section in `references/frameworks.md`. Each sends a
finished call with its transcript to a direct Agnost URL that carries the real
project UUID. If the platform's webhook already feeds the user's own
server, keep it and forward each delivery's body to Agnost unchanged.

## Backfill existing data

If the user has historical conversations or agent activity, offer to backfill
it before or alongside live instrumentation. Preserve original timestamps and
stable conversation/event relationships, mapping source identifiers to the
required UUIDs. Create each conversation with the
[Capture Session API](https://docs.agnost.ai/capture-session), then send its
turn-pairs and tool calls with the
[Capture Event API](https://docs.agnost.ai/capture-event). Follow the API
reference for event hierarchy, input/output shape, and historical timestamps.

## Script helpers

Scripts are helpers for agents and CLI tools, not the product surface.

Use them only after choosing the route above:

```bash
node "$SKILL_DIR/scripts/detect.mjs" --dir . --strategy <auto|sdk|otel> --json
node "$SKILL_DIR/scripts/instrument.mjs" --dir . --framework <framework> --project-id <project-id> --mode <local|prod> --env-mode <file|shell|manual> --json
node "$SKILL_DIR/scripts/send-demo.mjs" --project-id <project-id> --transport <ingest|otel> --mode <local|prod> --json
node "$SKILL_DIR/scripts/report.mjs" --dir . --step <step> [--status failed --reason <code>]
```

`detect.mjs` can suggest a route. In `auto` mode it keeps an existing OTel setup
or Agnost SDK, otherwise suggests a supported framework's OTel route before an
SDK route. Every OTel suggestion still requires real trace validation.
`instrument.mjs` can apply the narrowest known edit. `send-demo.mjs` can check
whether Agnost accepts traffic, but it does not prove the customer app is
integrated.

## Definition of done

Integration is done only when the user's own application runs locally with the
production Agnost endpoint and emits telemetry from its real code path.

- Set local app env to the real org id and prod endpoints:
  `AGNOST_PROJECT_ID=<project-id>`, `AGNOST_ENDPOINT=https://api.agnost.ai`, and when
  using OTel, `AGNOST_OTEL_URL=https://otel.agnost.ai`.
- Tell the agent harness/user to run the local application with its normal start
  command after env and code changes are applied.
- Trigger one real chat, agent action, or MCP tool call through that running
  local app.
- Confirm the user, conversation, turns/events, tool hierarchy, attributes, and
  metadata in the Agnost dashboard before saying the integration is complete.

Do not call integration done from `send-demo.mjs`, a standalone SDK snippet, or
any event that bypasses the user's running application.

## Verify

After dependencies, env vars, and code edits:

1. Ask the user to restart the local app or deploy/restart the production app.
2. Ask the user to perform one real chat, agent action, or MCP tool call.
3. Ask the user to check Agnost dashboard raw logs, users, conversations, tools,
   and traces for that real interaction. For OTel, apply the full validation
   checklist above rather than checking only that one span arrived.

Report the route used, files changed, env vars required, restart/deploy step,
and the exact real interaction needed for verification. If no event appears,
inspect app logs and env propagation before adding more code.

## Verification loop

Repeat until the real interaction appears in Agnost or a concrete blocker is
found:

1. Ask for the smallest missing evidence: restart/deploy confirmation, env var
   source, app logs, real interaction timestamp, dashboard screenshot/log, or
   the exact AI entrypoint.
2. Fix only the proven gap.
3. Ask the user to restart/deploy again and repeat the same real interaction.
4. Re-check the Agnost dashboard result before claiming success.
