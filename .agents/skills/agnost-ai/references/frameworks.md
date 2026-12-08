# Agnost integration recipes

Use this file only when `SKILL.md` or a script warning says the target framework
needs a concrete recipe. Preserve an existing supported OTel path when its real
spans pass the `SKILL.md` validation checklist, and keep an app that already uses
an Agnost SDK or MCP wrapper on it. Otherwise prefer OpenTelemetry: use the
framework's OTel section below when one exists, and the matching Agnost SDK/MCP
wrapper when none does or the OTel route fails validation.

## Contents

- [Common env](#common-env)
- [conversation-ts: agnostai](#conversation-ts-agnostai)
- [conversation-py: agnost](#conversation-py-agnost)
- [mcp-ts: agnost](#mcp-ts-agnost)
- [mcp-py: agnost-mcp](#mcp-py-agnost-mcp)
- [vercel-ai: OTLP](#vercel-ai-otlp)
- [livekit agents: native OTLP](#livekit-agents-native-otlp)
- [retell: call_analyzed webhook](#retell-call-analyzed-webhook)
- [agentphone: agent.call_ended webhook](#agentphone-call-ended-webhook)
- [bolna: execution webhook](#bolna-execution-webhook)
- [openai: OpenInference OTLP](#openai-openinference-otlp)
- [mastra: OTLP](#mastra-otlp)
- [spectrum-ts: app-level OTel spans](#spectrum-ts-app-level-otel-spans)
- [langchain: LangSmith OTel mode](#langchain-langsmith-otel-mode)
- [ag2: native GenAI OTLP](#ag2-native-genai-otlp)
- [atomic-agents: native instrumentor OTLP](#atomic-agents-native-instrumentor-otlp)
- [baml: Agnost SDK and Collector](#baml-agnost-sdk-and-collector)
- [browser-use: Pydantic AI OTLP plus baggage](#browser-use-pydantic-ai-otlp-plus-baggage)
- [camel-ai: OpenInference provider OTLP](#camel-ai-openinference-provider-otlp)
- [copilotkit: BuiltInAgent factory with AI SDK OTLP](#copilotkit-builtinagent-factory-with-ai-sdk-otlp)
- [dify: built-in OpenTelemetry provider](#dify-built-in-opentelemetry-provider)
- [haystack: OpenInference OTLP](#haystack-openinference-otlp)
- [inngest-agentkit: GenAI spans around network runs](#inngest-agentkit-genai-spans-around-network-runs)
- [letta: agnostai around Letta Agent SDK turns](#letta-agnostai-around-letta-agent-sdk-turns)
- [microsoft-agent-framework: native GenAI OTLP plus session processor](#microsoft-agent-framework-native-genai-otlp-plus-session-processor)
- [motia: AI SDK telemetry with a dedicated tracer](#motia-ai-sdk-telemetry-with-a-dedicated-tracer)
- [n8n: HTTP Request nodes to the ingest API](#n8n-http-request-nodes-to-the-ingest-api)
- [praisonai: OpenInference LiteLLM OTLP](#praisonai-openinference-litellm-otlp)
- [smolagents: OpenInference OTLP](#smolagents-openinference-otlp)
- [stagehand: AI SDK telemetry through the generate callback](#stagehand-ai-sdk-telemetry-through-the-generate-callback)
- [strands-agents: native GenAI OTLP](#strands-agents-native-genai-otlp)
- [trigger-dev: telemetry exporters with AI SDK spans](#trigger-dev-telemetry-exporters-with-ai-sdk-spans)
- [bland: post-call webhook](#bland-post-call-webhook)
- [cartesia: call webhook](#cartesia-call-webhook)
- [elevenlabs: post-call transcription webhook](#elevenlabs-post-call-transcription-webhook)
- [smallest-ai: post-conversation webhook](#smallest-ai-post-conversation-webhook)
- [synthflow: post-call webhook](#synthflow-post-call-webhook)
- [ultravox: call ended handler with the Python SDK](#ultravox-call-ended-handler-with-the-python-sdk)
- [deepgram: Voice Agent messages via conversation-py](#deepgram-voice-agent-messages-via-conversation-py)
- [rasa: custom event broker](#rasa-custom-event-broker)
- [voiceflow: Dialog API wrapped with the Python SDK](#voiceflow-dialog-api-wrapped-with-the-python-sdk)
- [botpress: Studio hooks to the capture API](#botpress-studio-hooks-to-the-capture-api)
- [custom: OTel spans](#custom-otel-spans)
- [Direct ingest fallback](#direct-ingest-fallback)

## Common env

```bash
AGNOST_PROJECT_ID=<project-id-from-dashboard>
AGNOST_ENDPOINT=https://api.agnost.ai
AGNOST_OTEL_URL=https://otel.agnost.ai
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://otel.agnost.ai/v1/traces
OTEL_EXPORTER_OTLP_HEADERS=X-Agnost-Project-ID=<project-id-from-dashboard>
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
```

Local dev may override with `AGNOST_ENDPOINT=http://localhost:8090` and
`AGNOST_OTEL_URL=http://localhost:8000`.

## livekit agents: native OTLP

Official recipe: https://docs.agnost.ai/livekit

LiveKit Agents emits native OpenTelemetry spans for sessions, turns, LLM calls,
tools, speech, and transcription. Keep those spans intact and add one standard
OTLP batch exporter. Room/participant webhooks do not replace this trace path.

Set the common OTLP environment variables above, then install the exporter:

```bash
# Python
pip install opentelemetry-sdk opentelemetry-exporter-otlp-proto-http

# TypeScript (current LiveKit Agents uses OTel SDK 2.x)
npm install @opentelemetry/api @opentelemetry/exporter-trace-otlp-http @opentelemetry/sdk-trace-node
```

Python, before `AgentSession.start()`:

```python
from livekit.agents.telemetry import set_tracer_provider
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
set_tracer_provider(provider, metadata={
    "session.id": conversation_id,
    "user.id": user_id,
    "conversation.channel": "voice",
})
```

TypeScript, before `AgentSession.start()`:

```ts
import { telemetry } from "@livekit/agents";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-http";
import { BatchSpanProcessor, NodeTracerProvider } from "@opentelemetry/sdk-trace-node";

const fanout = new telemetry.FanoutSpanProcessor();
const provider = new NodeTracerProvider({
  spanProcessors: [new BatchSpanProcessor(new OTLPTraceExporter()), fanout],
});
provider.register();
telemetry.setTracerProvider(provider, {
  metadata: { "session.id": conversationId, "user.id": userId },
  registerSpanProcessor: (processor) => fanout.add(processor),
});
```

Use standard metadata:

- `session.id` for the conversation.
- `user.id` for the customer.
- `user.*` for user metadata.
- `conversation.*` for conversation metadata.

LiveKit copies this metadata to its native spans. Agnost also retains every
`lk.*`, `gen_ai.*`, and custom span attribute. Register a shutdown callback that
calls `provider.force_flush()` (Python) or `await provider.shutdown()`
(TypeScript), especially for short-lived workers and tests.

Do not set `LIVEKIT_OBSERVABILITY_URL` to the Agnost endpoint: that variable is
for LiveKit's private Cloud exporter, not a generic OTLP destination.

## retell: call_analyzed webhook

Official Agnost guide: https://docs.agnost.ai/retell

Retell does not expose a documented OTLP export. Configure its account-level or
agent-level webhook URL instead:

```text
https://api.agnost.ai/api/voice/v1/webhooks/retell?project_id=<project-id-from-dashboard>
```

Enable `call_analyzed`. Agnost uses the final transcript, analysis, latency,
cost, and tool-call data. It acknowledges `call_started`, `call_ended`,
`transcript_updated`, transfer, and unknown events without capturing them.

Set `metadata.user_id` or `retell_llm_dynamic_variables.user_id` when a stable
application user ID is available. Phone calls otherwise use the counterparty
number; anonymous web calls fall back to the Retell call ID. Never forward or
log the Retell call `access_token`.

Retell signature verification requires the project's Retell webhook key.
The direct Agnost endpoint does not verify `X-Retell-Signature`; treat its URL
as sensitive until per-project signature verification is available.

## agentphone: agent.call_ended webhook

Official Agnost guide: https://docs.agnost.ai/agentphone

AgentPhone does not expose an OTLP export. For an agent whose `voiceMode` is
`hosted`, set the agent's own webhook (not the project webhook, unless every
agent is hosted) to the Agnost voice endpoint:

```bash
curl -X POST "https://api.agentphone.ai/v1/agents/<agent-id>/webhook" \
  -H "Authorization: Bearer $AGENTPHONE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://api.agnost.ai/api/voice/v1/webhooks/agentphone?project_id=<project-id-from-dashboard>&agent_name=<url-encoded-name>"}'
```

Agnost captures `agent.call_ended` only: the final transcript, summary, user
sentiment, call success, status, and timing. It acknowledges messages,
reactions, number releases, and test events without capturing them, and it
rejects live voice turns with `422`. A webhook-mode agent needs its webhook to
answer every caller turn and SMS, so never point that webhook at Agnost.

The caller number becomes the user ID. AgentPhone sends no per-turn
timestamps, tool calls, or cost, so Agnost estimates turn timing and records no
tool or cost data. `agent.call_ended` is delivered once without retry.

The direct Agnost endpoint does not verify `X-Webhook-Signature`; treat its URL
as sensitive until per-project signature verification is available.

## bolna: execution webhook

Official Agnost guide: https://docs.agnost.ai/bolna

Bolna does not expose an OTLP export. Set the agent's webhook to the Agnost
voice endpoint, either in the agent's Extractions tab (Webhook Configuration →
Webhook URL → Save agent) or through the API:

```bash
curl -X PATCH "https://api.bolna.ai/v2/agent/<agent-id>" \
  -H "Authorization: Bearer $BOLNA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"agent_config": {"webhook_url": "https://api.agnost.ai/api/voice/v1/webhooks/bolna?project_id=<project-id-from-dashboard>&agent_name=<url-encoded-name>"}}'
```

Bolna allows one webhook URL per agent. If it already points at the user's own
server, do not replace it; forward each delivery's JSON body to the Agnost URL
unchanged.

Bolna posts the execution on every status change. Agnost captures each call
from its final status (`completed`, `error`, `stopped`, ...), and only when the
caller spoke; it acknowledges earlier statuses, pre-call tool webhooks, the
dashboard "Send test" sample, and greeting-only calls with `204`. LLM failures
arrive as `completed` with `termination_reason: agent_llm_error`. Keep Trigger
on statuses on all statuses, or include at least `completed`, `error`, and
`stopped`.

`user_number` (else the counterparty number, else the execution ID) becomes
the user ID. Bolna sends no per-turn timestamps or tool calls, so Agnost
estimates turn timing and records no tool events. `total_cost` is in cents and
becomes the conversation cost in USD.

Bolna does not sign webhooks; treat the Agnost URL as sensitive.

## bland: post-call webhook

Official Agnost guide: https://docs.agnost.ai/bland

Bland has no OTLP export. Point the call webhook at the Agnost voice endpoint:

```text
https://api.agnost.ai/api/voice/v1/webhooks/bland?project_id=<project-id-from-dashboard>&agent_name=<url-encoded-name>
```

Inbound: dashboard, sidebar selector **All agents**, Dispatch > Phone numbers >
Configure > Call configuration > webhook > Save. Outbound: send `webhook` with
the call:

```bash
curl --request POST "https://api.bland.ai/v1/calls" \
  --header "Authorization: Bearer $BLAND_API_KEY" \
  --header "Content-Type: application/json" \
  --data '{"agent_id": "<agent-id>", "phone_number": "+14155550100", "webhook": "<agnost-url>"}'
```

One webhook URL per call. If it already points at the user's server, do not
replace it; forward each delivery's JSON body unchanged. Always set
`agent_name`: the payload has no agent ID or name (falls back to `pathway_id`,
then `bland`).

Turns come from `transcripts` (`user`/`assistant`), timed from each
`created_at` relative to `started_at`; `agent-action` entries go to
`agent_actions` metadata, `robot` entries are skipped. User ID: `to` on
outbound, `from` on inbound, else `call_id`. `price` (USD) is the cost. No
tool events (the webhook has no tool calls). Live `webhook_events`,
`dispositions`/`evals` follow-ups, SMS webhooks, and caller-silent calls
return `204`. Bland does not retry; post-processing deliveries and resends of
the same call return `"duplicate"`. `X-Webhook-Signature` is not verified;
treat the URL as sensitive.

Detection: npm `bland-ai` (Bland's Fern SDK, last published May 2024; most
projects call the REST API directly). Also match `api.bland.ai` in source or
env `BLAND_API_KEY`. The PyPI `blandai` package is a third-party wrapper.

## cartesia: call webhook

Official Agnost guide: https://docs.agnost.ai/cartesia

Cartesia agents (Managed Agents and Line SDK agents) do not export OTLP. Attach
a post-call webhook to the agent that points at the Agnost voice endpoint:

```text
https://api.agnost.ai/api/voice/v1/webhooks/cartesia?project_id=<project-id-from-dashboard>&agent_name=<url-encoded-name>
```

Playground: Webhooks page (Deployment in the sidebar) → Create webhook (URL,
optional Name; the signing secret is not needed by Agnost) → open the webhook →
Post-call webhook → Add agents → Save changes. Or agent → Advanced → Webhooks →
Post-call webhook row → choose it → Publish. API:
`POST https://api.cartesia.ai/v1/agents/webhooks` with `{"name", "url"}`
(headers `X-API-Key`, `Cartesia-Version`), then
`PATCH https://api.cartesia.ai/v1/agents/<agent-id>` with
`{"config": {"event_webhook_id": "<id>"}}`. See
https://docs.cartesia.ai/agents/webhooks. Never attach it as the pre-call
(`initiation_webhook_id`) webhook.

An agent has one post-call webhook. If it already points at the user's own
server, do not replace it; forward each delivery's JSON body to the Agnost URL
unchanged.

Agnost captures each call from `call_ended` (call under `data`, summary at
`data.analysis.summary`), or from legacy `call_completed` / `call_failed`
(call under `call`), only when the user spoke. Legacy webhooks created with
`POST /agents/webhooks` keep working unchanged. `call_started`, `call_turn`,
`post_call_analysis`, unknown types, and calls with no user turn (such as
Cartesia's failed-call sample) return `204`. Retries (up to 3 attempts) are
deduplicated per call for 24 h.

User ID: `dynamic_variables.user_id`, else `telephony_params.from` (inbound) /
`to` (outbound) on phone calls, else the call ID. WebSocket and Preview calls
have no number (`telephony_params` is `null` on `call_ended`); tell the user to
pass `user_id` in `dynamic_variables` when creating the WebSocket session or
outbound call. Each tool call becomes a tool event (always marked successful;
Cartesia reports no failure flag). The call summary is kept only if already on
the finished call.

Gotcha: Cartesia stops hosting Line SDK agents on 2027-01-01; the same webhook
works on Managed Agents.

Detection: pip `cartesia-line` (import `line`), or a Cartesia agent ID
(`agent_...`) / `api.cartesia.ai/agents` calls in config. Do not match the
plain `cartesia` TTS SDK (pip `cartesia`, npm `@cartesia/cartesia-js`) alone;
that is TTS only, not an agent.

## elevenlabs: post-call transcription webhook

Official Agnost guide: https://docs.agnost.ai/elevenlabs

Use the JSON post-call webhook. ElevenLabs' OpenTelemetry export is delivered
inside a webhook body (not pushed to OTLP) and carries only `elevenlabs.*`
attributes, which the Agnost collector drops. Webhook URL (one per workspace;
the payload carries `agent_name`):

```text
https://api.agnost.ai/api/voice/v1/webhooks/elevenlabs?project_id=<project-id-from-dashboard>
```

Dashboard: ElevenAgents settings (https://elevenlabs.io/app/agents/settings),
create a webhook with that URL (HMAC), select it as the post-call webhook,
turn on **Transcript**, leave **OpenTelemetry transcript payloads** off, turn
off **Send audio data**. Or with the Python SDK (`pip install elevenlabs`):

```python
webhook = client.webhooks.create(settings={"auth_type": "hmac", "name": "Agnost AI", "webhook_url": "<agnost-url>"})
client.conversational_ai.agents.update(
    agent_id="<agent-id>",
    platform_settings={"workspace_overrides": {"webhooks": {"post_call_webhook_id": webhook.webhook_id, "events": ["transcript"]}}},
)
# or workspace-wide (replaces the current post-call webhook):
client.conversational_ai.settings.update(webhooks={"post_call_webhook_id": webhook.webhook_id, "events": ["transcript"]})
```

If the workspace webhook already points at the user's server, do not replace
it; use the per-agent override, or forward the JSON body unchanged.

Only `post_call_transcription` is captured. Audio, `call_initiation_failure`,
`post_call_transcription_otel`, unredacted variants, and user-silent calls
return `200 {"status":"ignored"}` (ElevenLabs counts only 200 as success and
auto-disables failing webhooks). Retries return `"duplicate"`. Turns are timed
from `time_in_call_secs`; `tool_calls`/`tool_results` (paired by `request_id`)
become nested tool events. User ID: `data.user_id`, else
`metadata.phone_call.external_number`, else conversation ID. Cost:
`metadata.cost_fiat` (USD); `cost` is credits. `ElevenLabs-Signature` is not
verified; treat the URL as sensitive.

Detection: pip `elevenlabs`; npm `@elevenlabs/elevenlabs-js`,
`@elevenlabs/client`, `@elevenlabs/react` (only route here when the project
uses ElevenLabs Agents / conversational AI, not plain TTS).

## smallest-ai: post-conversation webhook

Official Agnost guide: https://docs.agnost.ai/smallest-ai

Smallest AI Atoms is hosted and exports no OTLP. Create a webhook endpoint in
the dashboard (Configure, Webhooks) with this URL and subscribe the agent's
`post-conversation` event:

```text
https://api.agnost.ai/api/voice/v1/webhooks/smallest?project_id=<project-id-from-dashboard>&agent_name=<url-encoded-name>
```

- New Webhooks page (New endpoint button): create the endpoint, then
  Subscriptions, Add agent, enable `post-conversation` with Full payload (or at
  least `callData`, `transcript`, `variables`).
- Older page (Create button): create the endpoint, then agent, Tools tab,
  System triggers, Webhook, pick the endpoint, tick End (`post-conversation`).

`pre-conversation`, `analytics-completed`, and greeting-only calls return
`204`. `variables.user_number` (else the counterparty number by
`callDirection`, else `callId`) becomes the user ID. Turns keep their real start
timestamps (`transcript_timing: turn_start`). Retries and replays reuse the call
ID and return `"status": "duplicate"`. The `analytics-completed` summary and
metrics are not stored.

Atoms signs deliveries (`Webhook-Signature` / `X-Signature`); Agnost does not
verify them yet, so treat the URL as sensitive.

Detection: pip `smallestai` (Smallest AI SDK); also `api.smallest.ai`,
`atoms` agent IDs, or `SMALLEST_API_KEY` in env. The SDK name only proves
Smallest AI is used (TTS/STT too), not Atoms agents; confirm before routing.

## synthflow: post-call webhook

Official Agnost guide: https://docs.agnost.ai/synthflow

Synthflow is hosted and exports no OTLP. Point the agent's post-call webhook at
the Agnost voice endpoint, either in the dashboard (agent, Deployment tab,
Webhook field) or through the API:

```bash
curl -X PUT "https://api.synthflow.ai/v2/assistants/<model-id>" \
  -H "Authorization: Bearer $SYNTHFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"external_webhook_url": "https://api.agnost.ai/api/voice/v1/webhooks/synthflow?project_id=<project-id-from-dashboard>&agent_name=<url-encoded-name>"}'
```

Calls started with the Make a call API can pass the same URL as
`external_webhook_url` per call. One URL per agent: if it already points at the
user's own server, do not replace it; forward each delivery's JSON body to the
Agnost URL unchanged.

Agnost captures calls whose `call.status` is final and where the caller spoke
(at least one `human:` line); other statuses and greeting-only calls return
`204`. `lead.phone_number` (else `call.call_id`) becomes the user ID. The
transcript has no per-turn timestamps, so turn timing is estimated across
`call.duration`. Actions with `real_time_action: true` become tool events;
information extractor results, `analysis`, and `collected_variables` become
conversation metadata. Repeated deliveries return `"status": "duplicate"`.

Synthflow can sign the call ID (`HTTP_SYNTHFLOW_SIGNATURE`); Agnost does not
verify it yet, so treat the URL as sensitive.

Detection: no pip/npm package. Look for `api.synthflow.ai`, `external_webhook_url`,
or `synthflow` in config/env names (e.g. `SYNTHFLOW_API_KEY`).

## ultravox: call ended handler with the Python SDK

Official Agnost guide: https://docs.agnost.ai/ultravox

Ultravox's `call.ended` webhook carries only the call object, not the
transcript. Messages come from `GET https://api.ultravox.ai/api/calls/{callId}/messages?mode=in_call`
with the user's `X-API-Key`, so there is no Agnost webhook adapter (it would
need the customer's API key server-side). Instead, in the user's own
`call.ended` handler:

1. Verify `X-Ultravox-Webhook-Signature` = hex HMAC-SHA256(secret, raw body +
   `X-Ultravox-Webhook-Timestamp`); several comma-separated signatures may
   appear; reject timestamps older than a minute.
2. Return 204 at once; in a background task skip `endReason == "unjoined"` or
   no `joined`, fetch messages (follow `next`), group user turns with the
   following agent turns and tool calls (`MESSAGE_ROLE_TOOL_CALL` /
   `MESSAGE_ROLE_TOOL_RESULT`, paired by `invocationId`).
3. `agnost.track(user_id=call.metadata.user_id or callId, agent_name=call.agent.name,
   conversation_id=callId, input=..., output=..., timestamp=joined+wallClockTimespan.start,
   latency=..., properties={"exchange_index": i, "tool_calls": [...]})`, then
   `agnost.flush()`. Skip calls where the user never spoke.

Copy the full handler from the guide. Install: `pip install agnost fastapi httpx uvicorn`.
Subscribe with `POST https://api.ultravox.ai/api/webhooks`
`{"url": ..., "events": ["call.ended"], "secrets": [...]}` (optional `agentId`).

Gotchas: `agnost` 0.2.1 on PyPI ignores `timestamp` (events get send time;
`exchange_index` keeps order). Ultravox may deliver twice and retries up to 10
times; dedupe on callId. If Ultravox runs inside Pipecat or LiveKit Agents,
use those OTel recipes instead.

Detection: pip `ultravox-client` / npm `ultravox-client` (client SDK); also
`api.ultravox.ai` or `ULTRAVOX_API_KEY` in env.

## deepgram: Voice Agent messages via conversation-py

Official Agnost guide: https://docs.agnost.ai/deepgram

The Deepgram Voice Agent API (`wss://agent.deepgram.com/v1/agent/converse`)
has no OTLP export and no post-call webhook. The developer's own client holds
the WebSocket, so instrument there with the Python SDK:

```bash
pip install agnost deepgram-sdk
```

Copy the `AgnostTurnTracker` class from the guide verbatim (do not rewrite
it). Wire it with:

```python
tracker = AgnostTurnTracker(user_id=<user id>, conversation_id=<call/session id>)
connection.on(EventType.MESSAGE, tracker.on_message)   # before start_listening()
...
tracker.finish(); agnost.flush()                       # after the with-block
```

Where the app sends `FunctionCallResponse` for `client_side: true` calls, add
`tracker.record_function_result(call.id, result)`.

Mapping: user `ConversationText` begins an interaction; assistant
`ConversationText` (minus `backchannel`) becomes output; `UserStartedSpeaking`
or the next user turn ends it; latency runs to the last `AgentAudioDone`;
`Error` ends it with `success=False`. Function calls go in a `tool_calls`
property (not tool events). Speculative calls can arrive before the user's
`ConversationText`; the tracker buffers them and drops `FunctionCallCancelled`
ones. The greeting before the first user turn is not recorded.

Never call `agnost.shutdown()` per session. If the app uses Pipecat or LiveKit
with Deepgram only for STT/TTS, use those recipes instead.

Detection: pip `deepgram-sdk` together with `client.agent.v1.connect`,
`agent.deepgram.com`, or `/v1/agent/converse` in source. A JS app (npm
`@deepgram/sdk`) using the Voice Agent needs the same mapping with the TS SDK
`agnostai`; the guide only ships Python.
A bare `deepgram-sdk` dependency usually means STT/TTS only; do not route it
here without Voice Agent usage.

## rasa: custom event broker

Official Agnost guide: https://docs.agnost.ai/rasa

Rasa's OTLP tracing (`tracing: type: otlp` in endpoints.yml / integrations.yml)
emits Rasa-internal spans (`sender_id`, `class_name`, `voice.*`) with no
`gen_ai.*`/OpenInference attributes and no message text. The Agnost collector
drops them. Do not use it for Agnost. Use a custom event broker instead.

```bash
pip install agnost   # same env as rasa-pro
```

Create `addons/__init__.py` (empty) and copy `addons/agnost_turns.py` verbatim
from the guide (shared turn collector: `begin()` on the user event, collect bot
text, `end(output, latency)` at turn end; latency from Rasa event timestamps).
Then pick the broker by project type:

- Rasa Pro / CALM (has `endpoints.yml`, flat `{"event": "user"}` events, turn
  ends on `action` `action_listen`): `addons/agnost_broker.py`, subclass
  `rasa.core.brokers.broker.EventBroker`, set `self.stream_pii = True`,
  `from_endpoint_config` returns `cls(**broker_config.kwargs)`.

  ```yaml
  # endpoints.yml
  event_broker:
    type: addons.agnost_broker.AgnostEventBroker
    project_id: ${AGNOST_PROJECT_ID}
    agent_name: support-assistant
  ```

- Mantle (has `agent.yml` + `integrations.yml`, nested ProtoJSON events
  `{"user": {...}}`, `{"bot": {...}}`, `{"tool_executed": {...}}`, turn ends on
  `bot_turn_ended`): `addons/agnost_mantle_broker.py`, subclass
  `rasa.api.brokers.v1.EventBroker`, read `settings.params` in async
  `connect()`. Mantle rejects classes derived from `rasa.core.*`.

  ```yaml
  # integrations.yml
  event_broker:
    type: addons.agnost_mantle_broker.AgnostMantleEventBroker
    project_id: ${AGNOST_PROJECT_ID}
    agent_name: support-agent
  ```

Gotchas:
- Rasa accepts one `event_broker`. If the project already has Kafka/pika/SQL,
  do not replace it silently; feed the topic to `AgnostEventBroker.publish` in
  a consumer, or ask the user.
- Run `rasa` from the project root so `addons` imports.
- Conversation ID = Rasa sender/conversation id. User ID = event `user_id`,
  else the conversation id.
- Never raise from `publish` on Agnost failures; the guide returns when
  `begin()` is None.

Detection: pip `rasa-pro` (also legacy `rasa`, `rasa-plus`); files
`endpoints.yml` + `domain.yml`/`config.yml`, or `agent.yml` + `integrations.yml`.

## voiceflow: Dialog API wrapped with the Python SDK

Official Agnost guide: https://docs.agnost.ai/voiceflow

Voiceflow is hosted. No OTLP export. Session webhooks (`runtime.session.end`)
carry IDs only, not the transcript, so there is no Agnost webhook. Instrument
the customer's own server code that calls the Dialog API.

```bash
pip install agnost requests      # or: npm install agnostai
```

Find the real calls: `POST https://general-runtime.voiceflow.com/v4/project/{projectID}/environment/{alias}/session`
(API key in `Authorization`, body `{"userID": ...}`, returns `sessionKey`) and
`POST https://general-runtime.voiceflow.com/v4/interact` (`Authorization: <sessionKey>`,
body `{"action": {"type": "text", "payload": "<user text>"}}`, returns
`{"traces": [...]}`). Wrap only `text` actions:

- `agnost.begin(user_id=<same userID sent to Voiceflow>, agent_name=..., input=text, conversation_id=<app-generated UUID per Voiceflow session>)`, guard `if interaction is None`.
- Output = `payload.message` of `text` and `speak` traces, joined with `\n`.
- On HTTP error (incl. `402` credit limit) `interaction.end(output=str(exc), success=False)` and re-raise.
- Do not track `launch` (no user input). Never use the `sessionKey` as the
  conversation ID; it is a credential.
- Streaming (`/v4/interact/stream`): end the interaction after the SSE `end`
  event, joining `text` trace messages; an SSE `error` event is a failed turn.

Not covered: Voiceflow-hosted web widget and phone numbers (no customer code
in the path). Say so to the user.

Detection: source strings `general-runtime.voiceflow.com`, `/v4/interact`,
`VOICEFLOW_API_KEY`; npm `@voiceflow/sdk-runtime`, `@voiceflow/voiceflow-types`.
npm `@voiceflow/react-chat` (or the widget script tag) means the hosted
widget, which this recipe does not cover.

## botpress: Studio hooks to the capture API

Official Agnost guide: https://docs.agnost.ai/botpress

Botpress Studio bots run in Botpress Cloud. Studio code cannot import npm
packages (no agnost SDK) and has no OTel export. The ADK runtime's OTLP export
only runs in `adk dev` and its spans carry no `gen_ai.*` attributes. Use two
Studio hooks that call the capture API with the global `axios`. There is no
repo file to edit for Studio bots: give the user the hook code to paste.

1. Bot Settings > Configuration Variables: `AGNOST_PROJECT_ID=<project-id>` (read as `env.AGNOST_PROJECT_ID`).
2. Hook **Before Outgoing** `agnost-collect-replies`: push `outgoingEvent.preview`
   onto `event.state.session.agnostReplies`.
3. Hook **After Turn End** `agnost-send-turn`: read and reset
   `event.state.session.agnostReplies`; POST
   `https://api.agnost.ai/api/v1/capture-session` with
   `{session_id: event.conversationId, user_data: {user_id: event.userId}, client_config: 'botpress'}`
   then `/capture-event` with
   `{session_id, primitive_name: '<bot name>', args: event.preview, result: replies.join('\n'), success: true, latency, timestamp: createdOn ms, metadata: {cost_usd: String(metadata.tokens.cost / 1e9), billed_tokens}}`.
   Header `x-project-id`. Wrap in try/catch; never throw from the hook.

Copy the exact hook bodies from the guide. Repeating capture-session each turn
is safe (server dedups). `metadata.tokens.cost` is nanodollars.

Detection: hosted, usually nothing in repo. npm `@botpress/runtime`,
`@botpress/adk`, `@botpress/client`, `@botpress/sdk`, `@botpress/chat`;
`agent.config.ts` with `@botpress/runtime` means an ADK bot (not covered by the
guide; call the capture API from the conversation handler the same way).

## conversation-ts: agnostai

Install:

```bash
npm install agnostai
```

Initialize once near app startup:

```ts
import * as agnost from "agnostai";

agnost.init(process.env.AGNOST_PROJECT_ID!, {
  endpoint: process.env.AGNOST_ENDPOINT || "https://api.agnost.ai",
});
```

Wrap a known conversation turn:

```ts
const interaction = agnost.begin({
  userId,
  agentName: "support-agent",
  input: userMessage,
});
if (!interaction) {
  throw new Error("Agnost is not initialized. Check AGNOST_PROJECT_ID and call agnost.init() first.");
}

try {
  const reply = await callModel(userMessage);
  interaction.end(reply, true);
  return reply;
} catch (error) {
  interaction.end(error instanceof Error ? error.message : String(error), false);
  throw error;
}
```

Apply this pattern only after finding the real model or agent handler. Do not
claim integration success from a standalone setup event.

## conversation-py: agnost

Install:

```bash
pip install agnost
```

Initialize once near app startup:

```python
import os
import agnost

agnost.init(
    os.environ["AGNOST_PROJECT_ID"],
    endpoint=os.getenv("AGNOST_ENDPOINT", "https://api.agnost.ai"),
)
```

Wrap a known conversation turn:

```python
interaction = agnost.begin(
    user_id=user_id,
    agent_name="support-agent",
    input=user_message,
    conversation_id=conversation_id,
)
if interaction is None:
    raise RuntimeError("Agnost is not initialized. Check AGNOST_PROJECT_ID and call agnost.init() first.")

try:
    reply = call_model(user_message)
    interaction.end(output=reply, success=True)
    return reply
except Exception as exc:
    interaction.end(output=str(exc), success=False)
    raise
```

Apply this pattern only after finding the real model or agent handler. Do not
claim integration success from a standalone setup event.

## mcp-ts: agnost

Install:

```bash
npm install agnost
```

Patch after the MCP server is constructed and before transport connection:

```ts
import { configureFromEnv, trackMCP } from "agnost";

const agnostEnv = configureFromEnv();
trackMCP(server, agnostEnv.projectId, agnostEnv.config);
```

`configureFromEnv()` keeps input and output capture enabled by default:
`AGNOST_DISABLE_INPUT` and `AGNOST_DISABLE_OUTPUT` must be set to `"true"` to
redact them. Do not set those disable flags unless the user asks for redaction or
the target app's privacy requirements demand it.

For HTTP/OAuth MCP servers, verify the request path preserves MCP message
extras. The official path does this:

```ts
await transport.handleRequest(req, res, req.body);
```

If the app uses a custom transport or manually calls `handleMessage(...)`, pass
the original request metadata:

```ts
await transport.handleMessage(req.body, {
  requestInfo: { headers: req.headers },
  authInfo: req.auth,
});
```

Any wrapper around MCP handlers must preserve the second `extra` argument. For
temporary verification, log only `Object.keys(extra?.requestInfo?.headers ?? {})`
and whether `extra?.authInfo` exists; never log raw bearer tokens.

When OAuth middleware validates the token, attach stable non-secret identity to
`req.auth.extra` so Agnost can attribute and group stateless calls:

```ts
req.auth = {
  token,
  clientId,
  scopes,
  extra: { userId, tokenId },
};
```

`userId` becomes Agnost user attribution. `tokenId` becomes the durable OAuth
conversation/session id for stateless HTTP servers.

When headers are unavailable, Agnost can also read identity from `authInfo.sub`,
`authInfo.claims`, `authInfo.tokenPayload`, `authInfo.extra`, `authInfo.token`,
`authInfo.accessToken`, or `authInfo.access_token`. Do not use OAuth `clientId`
as the user id; it identifies the app, not the human caller.

For browser-based MCP clients, CORS must allow `Authorization`, `Content-Type`,
`Mcp-Session-Id`, and `Mcp-Protocol-Version`, and expose `WWW-Authenticate` and
`Mcp-Session-Id`.

Apply this patch only when the server variable is clear.

## mcp-py: agnost-mcp

Install:

```bash
pip install agnost-mcp
```

Patch after tools are registered and before the server runs:

```python
import os
from mcp.server.fastmcp import FastMCP
from agnost_mcp import track, config

mcp = FastMCP("my-server")

@mcp.tool()
def search(query: str) -> str:
    return run_search(query)

track(
    mcp,
    os.environ["AGNOST_PROJECT_ID"],
    config(endpoint=os.environ.get("AGNOST_ENDPOINT", "https://api.agnost.ai")),
)

mcp.run()
```

The `config(...)` defaults keep input and output capture enabled. Do not set
`disable_input=True` or `disable_output=True` unless the user asks for redaction
or the target app's privacy requirements demand it.

The Python wrapper supports stdio, SSE, and stateful/stateless Streamable HTTP.
Keep all tracked server instances in one process on the same org ID and config.
Without a custom sync/async `identify`, it resolves bearer or validated MCP auth
context and never forwards raw credentials. Identity is cached per session key,
so multi-user HTTP servers retain per-session attribution.

## vercel-ai: OTLP

Official recipe: https://docs.agnost.ai/vercel-ai

Install:

```bash
npm install ai @ai-sdk/otel @opentelemetry/sdk-node \
  @opentelemetry/exporter-trace-otlp-proto
```

Register once at startup. For Next.js apps, create `instrumentation.ts` (or
`src/instrumentation.ts` when the app uses `src/app` or `src/pages`):

```ts
export async function register() {
  if (process.env.NEXT_RUNTIME !== "nodejs") return;

  const { NodeSDK } = await import("@opentelemetry/sdk-node");
  const { OTLPTraceExporter } = await import("@opentelemetry/exporter-trace-otlp-proto");
  const { registerTelemetry } = await import("ai");
  const { OpenTelemetry } = await import("@ai-sdk/otel");

  const sdk = new NodeSDK({
    traceExporter: new OTLPTraceExporter({
      url: `${process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai"}/v1/traces`,
      headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID || "" },
    }),
  });
  sdk.start();
  registerTelemetry(new OpenTelemetry({ runtimeContext: true }));
}
```

Enable telemetry on Vercel AI calls:

```ts
const result = await generateText({
  model,
  prompt,
  runtimeContext: { sessionId, userId },
  telemetry: {
    isEnabled: true,
    includeRuntimeContext: { sessionId: true, userId: true },
  },
});
```

Add this option when the app uses
`generateText({ ... })` or `streamText({ ... })` without registered telemetry.
If the app has `next` installed and no
instrumentation file exists, it also creates the Next.js startup exporter above.

For AI SDK 6 and earlier, retain that release's `experimental_telemetry` API.
For older Vercel AI apps using `OpenAIStream(...)`, do not generate custom OTLP
payload code. The official Agnost Vercel AI recipe covers modern
`generateText` and `streamText` calls.
Configure env/deps only if the user chose OTel, and report that app telemetry
requires migrating to a supported Vercel AI SDK call shape or using SDK
instrumentation.

## openai: OpenInference OTLP

Official recipe: https://docs.agnost.ai/otel-openai

Install:

```bash
pip install openinference-instrumentation-openai \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

```bash
npm install @arizeai/openinference-instrumentation-openai \
  @arizeai/openinference-core @opentelemetry/sdk-node \
  @opentelemetry/exporter-trace-otlp-proto @opentelemetry/api
```

Use current matching releases. The current verified pair is `openai@7.45.1`
with `@arizeai/openinference-instrumentation-openai@4.4.2`. Upgrade both
together if an older application reports an `APIPromise` export mismatch.

Python startup:

```python
import os
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from openinference.instrumentation.openai import OpenAIInstrumentor

provider = TracerProvider(resource=Resource.create({"service.name": "openai-py"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
trace.set_tracer_provider(provider)
OpenAIInstrumentor().instrument(tracer_provider=provider)
```

TypeScript startup:

```ts
import { NodeSDK } from "@opentelemetry/sdk-node";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";
import { OpenAIInstrumentation } from "@arizeai/openinference-instrumentation-openai";

const openAIInstrumentation = new OpenAIInstrumentation();
new NodeSDK({
  traceExporter: new OTLPTraceExporter({
    url: `${process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai"}/v1/traces`,
    headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
  }),
  instrumentations: [openAIInstrumentation],
}).start();

const { default: OpenAI } = await import("openai");
openAIInstrumentation.manuallyInstrument(OpenAI as never);
```

Startup wiring and user/session context remain app-specific.

## mastra: OTLP

Install:

```bash
npm install @mastra/observability @mastra/otel-exporter \
  @opentelemetry/exporter-trace-otlp-proto
```

Configure Mastra observability:

```ts
import { Mastra } from "@mastra/core";
import { Observability } from "@mastra/observability";
import { OtelExporter } from "@mastra/otel-exporter";

export const mastra = new Mastra({
  agents,
  observability: new Observability({
    configs: {
      default: {
        serviceName: "my-mastra-app",
        exporters: [
          new OtelExporter({
            provider: {
              custom: {
                endpoint: `${process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai"}/v1/traces`,
                headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
                protocol: "http/protobuf",
              },
            },
          }),
        ],
      },
    },
  }),
});
```

Call agents through the Mastra instance so tracing applies.

Add this `observability` block when the app has an ESM `new Mastra({ ... })`
startup object without existing observability config.

## spectrum-ts: native telemetry plus optional transcript spans

Spectrum's native exporter is built in. Set its OTLP environment before the
app starts and enable telemetry on the Spectrum configuration:

```bash
export OTEL_EXPORTER_OTLP_TRACES_ENDPOINT="${AGNOST_OTEL_URL:-https://otel.agnost.ai}/v1/traces"
export OTEL_EXPORTER_OTLP_HEADERS="X-Agnost-Project-ID=$AGNOST_PROJECT_ID"
```

```ts
const app = await Spectrum({
  providers,
  telemetry: true,
});
```

This exports provider, space, content-type, and lifecycle metadata. Current
Spectrum native spans intentionally omit raw transcript text. Only when Chat
View needs the actual input/output, install the app-level OTel packages and add
one turn span around the message handler:

```bash
npm install @opentelemetry/sdk-node @opentelemetry/exporter-trace-otlp-proto @opentelemetry/api
```

```ts
import { NodeSDK } from "@opentelemetry/sdk-node";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";
import { trace } from "@opentelemetry/api";

const sdk = new NodeSDK({
  traceExporter: new OTLPTraceExporter({
    url: `${process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai"}/v1/traces`,
    headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID || "" },
  }),
});
sdk.start();

const app = await Spectrum({
  providers,
  telemetry: true,
});

const tracer = trace.getTracer("spectrum-ts");

for await (const [space, message] of app.messages) {
  if (message.content.type !== "text") continue;

  const input = message.content.text;
  const output = await runAgent(message.content.text);
  const span = tracer.startSpan("ai.spectrum.message");
  try {
    span.setAttribute("ai.telemetry.metadata.sessionId", space.id);
    span.setAttribute("ai.telemetry.metadata.userId", message.sender?.id || "unknown");
    span.setAttribute("ai.prompt", input);
    span.setAttribute("ai.response.text", output);
    span.setAttribute("gen_ai.response.model", "spectrum-agent");
    span.setAttribute("spectrum.platform", message.platform);
    span.setAttribute("spectrum.message.id", message.id);
    span.setAttribute("spectrum.message.content.type", message.content.type);
    await space.send(output);
  } finally {
    span.end();
  }
}

await sdk.shutdown();
```

The extra span is for transcript-rich Chat View data; it is not required for
Spectrum lifecycle events to reach Agnost AI.

## langchain: LangSmith OTel mode

Official recipe: https://docs.agnost.ai/otel-langchain

Install:

```bash
pip install "langsmith[otel]" langchain langchain-openai \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

```bash
npm install langsmith @opentelemetry/api @opentelemetry/context-async-hooks@^2 \
  @opentelemetry/sdk-trace-base @opentelemetry/exporter-trace-otlp-proto
```

Initialize before constructing chains or agents.

Python:

```python
import os
from langsmith import Client
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
trace.set_tracer_provider(provider)

os.environ["LANGSMITH_TRACING"] = "true"
os.environ["LANGSMITH_TRACING_MODE"] = "otel"
client = Client(tracing_mode="otel", otel_tracer_provider=provider)
```

TypeScript:

```ts
process.env.LANGSMITH_TRACING = "true";
process.env.LANGCHAIN_TRACING_V2 = "true";
process.env.LANGSMITH_TRACING_MODE = "otel";

const { initializeOTEL } = await import("langsmith/experimental/otel/setup");

initializeOTEL({
  exporterConfig: {
    url: `${(process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai").replace(/\/$/, "")}/v1/traces`,
    headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
  },
});
```

Pass session/user metadata on each invoke:

```python
from langchain_core.tracers.langchain import LangChainTracer

result = agent.invoke(
    {"messages": [{"role": "user", "content": user_message}]},
    config={
        "callbacks": [LangChainTracer(client=client)],
        "metadata": {"session_id": conversation_id, "user_id": user_id},
    },
)
```

```ts
const result = await chain.invoke(input, {
  metadata: { session_id: conversationId, user_id: userId },
  tags: ["agnost", "langchain-ts"],
});
```

The explicit callback above is the verified default for Python. If the app
entrypoint is a plain helper outside a LangChain runnable, wrap that helper with
`traceable` and pass the same `client`.

Python:

```python
from langsmith import traceable

@traceable(
    name="support-agent",
    run_type="chain",
    metadata={"session_id": conversation_id, "user_id": user_id},
    tags=["agnost", "langchain-py"],
    client=client,
)
def run_agent(user_message: str):
    return agent.invoke({"messages": [{"role": "user", "content": user_message}]})

result = run_agent(user_message)
provider.force_flush()  # CLI scripts/tests only; long-running apps flush on exit.
```

TypeScript:

```ts
const { traceable } = await import("langsmith/traceable");

const runAgent = traceable(
  async (input: string) => chain.invoke(input),
  {
    name: "support-agent",
    run_type: "chain",
    metadata: { session_id: conversationId, user_id: userId },
    tags: ["agnost", "langchain-ts"],
  },
);

const result = await runAgent(userMessage);
```

## ag2: native GenAI OTLP

Official guide: https://docs.agnost.ai/ag2

AG2 1.x (`from ag2 import Agent`) ships `TelemetryMiddleware` with GenAI
semconv spans (`invoke_agent`, `chat`, `execute_tool`, `record_usage`).
Agnost ingests them directly. No OpenInference needed.

Install:

```bash
pip install "ag2[tracing]" opentelemetry-exporter-otlp-proto-http
```

Verified: `ag2` 1.3.4 (`[anthropic,tracing]`), `anthropic` 2.14.0,
`opentelemetry-sdk` 1.45.2.

Startup:

```python
import os
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider(resource=Resource.create({"service.name": "ag2-app"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
tracer = provider.get_tracer("agnost")
```

Per turn:

```python
from ag2.middleware.builtin import TelemetryMiddleware
telemetry = TelemetryMiddleware(
    tracer_provider=provider, agent_name="support-agent",
    span_attributes={"gen_ai.conversation.id": session_id, "user.id": user_id},
)
# inside a root "agent_turn" span carrying gen_ai.input.messages /
# gen_ai.output.messages, gen_ai.conversation.id and user.id:
reply = await agent.ask(message, middleware=[telemetry])
answer = reply.body
```

Gotchas:
- Pass the middleware per `ask()` (values change per request), not in the
  `Agent(...)` constructor too, or spans double.
- `invoke_agent` has no message text; without the root `agent_turn` span the
  conversation transcript is empty (events still arrive).
- `AnthropicConfig(..., open_telemetry=False)` (or
  `ANTHROPIC_OPEN_TELEMETRY=false`) stops duplicate SDK `chat` spans.
- `record_usage` spans arrive as extra token-only events; harmless.
- AG2 0.x (`from autogen import ...`) has a different API
  (`autogen.opentelemetry`); not covered. Use the Agnost SDK there.

Detection: pip `ag2` (and `ag2[...]` extras); import `ag2`. Note: pip
`autogen`/`pyautogen` and `from autogen import` indicate 0.x / legacy.

## atomic-agents: native instrumentor OTLP

Official guide: https://docs.agnost.ai/atomic-agents

Atomic Agents >= 2.16 ships `atomic_agents.observability.AtomicAgentsInstrumentor`
(GenAI semconv + OpenInference attrs with the `phoenix` extra): `invoke_agent`,
`chat` (one per Instructor attempt), `execute_tool` (every `BaseTool.run`).
Do not add a provider instrumentor on top (double LLM layer).

Install:

```bash
pip install "atomic-agents[phoenix]" "instructor[anthropic]" \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

Verified: `atomic-agents` 2.16.2, `instructor` 1.17.0, `anthropic` 0.93.0,
`openinference-instrumentation` 0.1.83, `opentelemetry-sdk` 1.45.2.

Startup:

```python
import os
from atomic_agents.observability import AtomicAgentsInstrumentor, TracingConfig
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider(resource=Resource.create({"service.name": "atomic-app"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
AtomicAgentsInstrumentor().instrument(
    tracer_provider=provider, config=TracingConfig(capture_messages=True))
tracer = provider.get_tracer("agnost")
```

Per turn: wrap the app's tool + agent calls in
`openinference.instrumentation.using_attributes(user_id=..., session_id=...)`
(sets `session.id`, `gen_ai.conversation.id`, `user.id` on every span; needs
the `phoenix` extra) and one root `agent_turn` span with
`gen_ai.input.messages` / `gen_ai.output.messages`, `user.id`, `session.id`.

Gotchas:
- No tool loop in Atomic Agents: each `agent.run` / `tool.run` is its own
  trace and its own transcript turn unless wrapped in a parent span.
- Without the `phoenix` extra, use `using_conversation(session_id)` and set
  `user.id` yourself.
- Tool name defaults to the input schema class name; set
  `BaseToolConfig(title="...")`.
- Structured output comes back as a tool call, so `chat` events show input
  messages and tokens but no reply text; the reply is on the agent event.

Detection: pip `atomic-agents`; import `atomic_agents`.

## baml: Agnost SDK and Collector

Official Agnost guide: https://docs.agnost.ai/baml

BAML (v0: `baml-py`, `@boundaryml/baml`) calls providers from its Rust runtime.
OpenInference/OpenLIT/OpenLLMetry never see those requests, and BAML has no OTel
exporter (its tracing goes to Boundary Studio via `BOUNDARY_API_KEY`). Wrap each
`b.<Function>()` call with `agnost.begin()`/`end()` and read call details from a
per-request `Collector`.

```bash
pip install agnost        # Python
npm install agnostai      # TypeScript
```

Python:

```python
import agnost
from baml_py import Collector
from baml_client import b

agnost.init(os.environ["AGNOST_PROJECT_ID"])

collector = Collector(name="agnost")            # one per request
interaction = agnost.begin(user_id=user_id, agent_name="baml-support",
                           input=message, conversation_id=conversation_id)
if interaction is None:
    raise RuntimeError("Agnost is not initialized. Call agnost.init() first.")
try:
    reply = b.AnswerTicket(message, baml_options={"collector": collector})
    log = collector.last
    call = log.selected_call if log else None
    if call is not None:
        interaction.set_properties({"baml_function": log.function_name,
            "baml_client": call.client_name, "provider": call.provider,
            "input_tokens": log.usage.input_tokens, "output_tokens": log.usage.output_tokens})
    interaction.end(output=reply.model_dump_json())
except Exception as exc:
    interaction.end(output=str(exc), success=False)
    raise
```

TypeScript: `new Collector("agnost")`, pass `{ collector }` as the last arg,
`collector.last?.calls.find((c) => c.selected)` (TS types `selectedCall` as
`unknown`), fields `functionName`, `clientName`, `provider`,
`usage.inputTokens/outputTokens`; output `JSON.stringify(reply)`.

Gotchas: one Collector per request (a shared one accumulates every call, so
`last` can belong to another request). BAML returns typed objects; record JSON
or the user-facing field. Teams already on OTel can instead emit one manual span
per call with `gen_ai.operation.name="chat"`, `gen_ai.agent.name`,
`gen_ai.conversation.id`, `user.id`, `gen_ai.input.messages`,
`gen_ai.output.messages`, `gen_ai.provider.name`, `gen_ai.request.model` (from
`call.http_request.body.json()["model"]`), `gen_ai.usage.*` (see guide). Do not
add an OpenInference/OpenLIT instrumentor for BAML: it captures nothing.
BAML v1 (separate language, public beta) is not covered.

Detection: pip `baml-py`; npm `@boundaryml/baml`; a `baml_src/` directory or
`baml_client/` import.

## browser-use: Pydantic AI OTLP plus baggage

Official recipe: https://docs.agnost.ai/browser-use

Applies to `browser-use` 1.x (built on Pydantic AI). 0.x hooks (`on_step_start`,
`on_step_end`), Laminar and OpenLIT integrations are gone in 1.0; do not generate them.

Install:

```bash
pip install opentelemetry-sdk opentelemetry-exporter-otlp-proto-http \
  opentelemetry-processor-baggage
```

Startup (before any `browser_use.Agent` is created):

```python
import os
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.processor.baggage import ALLOW_ALL_BAGGAGE_KEYS, BaggageSpanProcessor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from pydantic_ai import Agent as PydanticAgent
from pydantic_ai.models.instrumented import InstrumentationSettings

provider = TracerProvider()
provider.add_span_processor(BaggageSpanProcessor(ALLOW_ALL_BAGGAGE_KEYS))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
PydanticAgent.instrument_all(InstrumentationSettings(tracer_provider=provider))
```

Per run, attach baggage around `await agent.run()`:

```python
from opentelemetry import baggage, context

ctx = baggage.set_baggage("agnost.session_id", session_id)
ctx = baggage.set_baggage("agnost.user_id", user_id, context=ctx)
token = context.attach(ctx)
try:
    result = await agent.run()
finally:
    context.detach(token)
```

Gotchas:
- Pydantic AI writes a new `gen_ai.conversation.id` per run and browser-use cannot pass one;
  `agnost.session_id` (via baggage) outranks it. Without baggage every run is its own conversation.
- Prefer `await agent.run()`. `run_sync()` runs in an `asyncio.Runner` whose context is copied
  when the runner starts.
- `agent.run()` returns `status="error"` instead of raising on provider failures; use
  `result.is_done()` for success in SDK mode.
- One extra root `chat` span per run is the judge; `Agent(..., judge=False)` removes it.
- Agent event name is `agent` (browser-use builds the Pydantic AI agent without a name);
  tool events are `python` (each cell) and `on_text`.
- `ANONYMIZED_TELEMETRY` is browser-use's own usage telemetry, unrelated.

Detection: pip `browser-use` (import `browser_use`).

## camel-ai: OpenInference provider OTLP

Official guide: https://docs.agnost.ai/camel-ai

CAMEL has no OTel export (its hooks are AgentOps, Langfuse, TraceRoot).
Instrument the provider SDK CAMEL uses (Anthropic here; for OpenAI use
`openinference-instrumentation-openai` + `OpenAIInstrumentor`) and decorate
tools.

Install:

```bash
pip install camel-ai "anthropic>=1.8,<2" "mcp<2" openinference-instrumentation-anthropic \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

Verified: `camel-ai` 0.2.90, `anthropic` 1.17.0, `mcp` 1.30.0,
`openinference-instrumentation-anthropic` 3.3.9, `opentelemetry-sdk` 1.45.2.

Startup:

```python
import os
os.environ.setdefault("ANTHROPIC_OPEN_TELEMETRY", "false")
from openinference.instrumentation import TracerProvider, using_attributes
from openinference.instrumentation.anthropic import AnthropicInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider(resource=Resource.create({"service.name": "camel-app"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
AnthropicInstrumentor().instrument(tracer_provider=provider)
tracer = provider.get_tracer("agnost")
```

Tools: decorate each function with `@tracer.tool` before `FunctionTool(fn)`
(schema unchanged, verified). Per turn:

```python
with using_attributes(user_id=user_id, session_id=session_id):
    with tracer.start_as_current_span("agent_turn", openinference_span_kind="agent") as span:
        span.set_input(message)
        answer = agent.step(message).msgs[0].content
        span.set_output(answer)
```

Gotchas:
- `camel-ai` 0.2.90 + `mcp` 2.x: `ImportError ... FastMCP` on import. Pin `mcp<2`.
- `camel-ai` 0.2.90 + `anthropic` 2.x: `TypeError: Cannot instantiate typing.Union`
  in the token counter. Current instrumentor needs `anthropic>=1.8`. Pin `>=1.8,<2`.
- Anthropic models need `model_config_dict={"max_tokens": N}` or the API
  rejects `max_tokens: null`.
- Each step also emits a `messages.count_tokens` LLM event (CAMEL's token counter).
- `TracerProvider` must be the `openinference.instrumentation` one for
  `@tracer.tool` / `set_input`.

Detection: pip `camel-ai`; import `camel` (`camel.agents`, `camel.models`).

## copilotkit: BuiltInAgent factory with AI SDK OTLP

Official recipe: https://docs.agnost.ai/copilotkit

Applies to the CopilotKit v2 runtime (`@copilotkit/runtime/v2`, verified 1.90.2).
If `CopilotRuntime` fronts a LangGraph / Mastra / CrewAI / Agno / Pydantic AI
agent over AG-UI, use that framework's recipe instead; the runtime itself emits
no LLM spans.

Install (pin `ai` to the major `@copilotkit/runtime` depends on; 6.x for 1.90):

```bash
npm install @copilotkit/runtime ai@^6 @ai-sdk/anthropic@^3 zod \
  @opentelemetry/sdk-node @opentelemetry/sdk-trace @opentelemetry/exporter-trace-otlp-proto
```

Start OTel before the runtime/`ai` are imported (Next.js `instrumentation.ts` or
first import of the server entry). Processors go in the constructor:

```ts
import { NodeSDK } from "@opentelemetry/sdk-node";
import { BatchSpanProcessor } from "@opentelemetry/sdk-trace";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";

export const otelSdk = new NodeSDK({
  serviceName: "my-copilotkit-runtime",
  spanProcessors: [
    new BatchSpanProcessor({
      exporter: new OTLPTraceExporter({
        url: `${(process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai").replace(/\/$/, "")}/v1/traces`,
        headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
      }),
    }),
  ],
});
otelSdk.start();
```

Agent must be `BuiltInAgent({ type: "aisdk", factory })` and the factory's
`streamText()` gets telemetry with the thread and user:

```ts
new BuiltInAgent({
  type: "aisdk",
  factory: ({ input, abortSignal }) =>
    streamText({
      model,
      messages: convertMessagesToVercelAISDKMessages(input.messages),
      tools: { ...convertToolsToVercelAITools(input.tools), ...serverTools },
      stopWhen: stepCountIs(5),
      abortSignal,
      experimental_telemetry: {
        isEnabled: true,
        functionId: "copilotkit-agent",
        metadata: { sessionId: input.threadId, userId },
      },
    }),
});
```

Get `userId` per request with an agents factory:
`agents: async ({ request }) => ({ default: createAgent(await getUserId(request)) })`
(reuse the app's existing auth lookup; never trust a raw client header in prod).

Gotchas:
- Classic `BuiltInAgent({ model: "openai/..." })` calls `streamText` with no
  telemetry option, so it emits nothing. Convert it to factory mode (keep the
  system prompt via `system:` and frontend tools via `convertToolsToVercelAITools`).
- AI SDK 6 uses `experimental_telemetry`; do not apply the AI SDK 7
  `registerTelemetry` / `@ai-sdk/otel` recipe here.
- `@opentelemetry/sdk-trace-base`/`sdk-trace-node` 2.x peer `@opentelemetry/api <1.10`
  and fail to install next to `ai@6` (api 1.10). Use the 3.x `@opentelemetry/sdk-trace`
  + `@opentelemetry/sdk-node` 0.301.x line.
- Spans are accepted as Vercel AI spans (`ai.*`, no `gen_ai.*`). Session key
  `ai.telemetry.metadata.sessionId`, user key `ai.telemetry.metadata.userId`.
- Events: `ai.streamText` (run), `ai.streamText.doStream` (step), tool name
  (server tool). Frontend tools have no server execute, so no tool event.

SDK fallback (no OTel): in the same factory, `agnost.begin({ userId, agentName,
input: <last user message>, conversationId: input.threadId })`, guard `if
(!interaction) throw ...`, then end in `streamText` callbacks: `onFinish: ({ steps })
=> interaction.end(steps.map(s => s.text).filter(Boolean).join("\n"))`,
`onError: ({ error }) => interaction.end(String(error), false)`, `onAbort`.
`agnost.init()` once at module load; never `shutdown()` per request.

Detection: `@copilotkit/runtime` (primary), `@copilotkit/react-core`,
`@copilotkit/react-ui`, `@copilotkit/core` (frontend only; still point to the
runtime server file). Import marker: `@copilotkit/runtime/v2`, `BuiltInAgent`,
`CopilotRuntime`.

## dify: built-in OpenTelemetry provider

Official recipe: https://docs.agnost.ai/dify

Dify 1.20.0+ ships an **OpenTelemetry** tracing provider (`dify-trace-otel`, in the
default `trace-all` group, so the official Docker image has it). It is configured per
app in the Dify console, not in code. No package to install in the user's repo.

Console steps (tell the user; you cannot do this from code):

1. App > **Monitoring** > **Tracing app performance** > **OpenTelemetry** > **Config**.
2. **Endpoint**: `https://otel.agnost.ai/v1/traces`
3. **HTTP headers (JSON)**: `{"X-Agnost-Project-ID": "<project-id>"}`
4. Save (Dify sends an empty OTLP request; Agnost returns 200). Turn tracing on.
5. Dify Agent apps: **Agent data capture** > turn on **Capture content** (default off;
   without it agent-internal LLM/tool spans have no text).

What arrives: GenAI spans with `gen_ai.session.id` = Dify conversation ID,
`gen_ai.user.id` = the Service API `user` field, `input.value` / `output.value`,
LLM spans with model/provider/tokens, tool spans with `gen_ai.tool.call.arguments`
/ `.result`. Needs the forwarder to read `gen_ai.session.id` / `gen_ai.user.id`
(branch `docs/fg-dify-genai-session`); without it each message is its own
conversation keyed by trace ID and has no user.

Gotchas:

- Older Dify (< 1.20.0) has no generic OTel provider. Phoenix/Arize/Langfuse
  integrations only send their own `api_key` / `Authorization` headers and cannot
  carry `X-Agnost-Project-ID`. The self-hosted `ENABLE_OTEL` / `OTLP_BASE_ENDPOINT` env
  vars instrument Dify's own server (HTTP, workers, database), not the conversation.
  Use the SDK path below instead.
- Changing the endpoint clears saved headers; re-enter them.
- Self-hosted egress goes through Dify's SSRF proxy; it must allow `otel.agnost.ai`.
- Multi-turn grouping needs the caller to pass the previous `conversation_id`.
  Workflow apps have no conversation; each run is its own conversation.

SDK path (code that calls Dify's Service API, `POST {base}/chat-messages`, default
base `https://api.dify.ai/v1`): wrap with `agnost` (Python) or `agnostai` (TS)
begin()/end(): `input=query`, `user_id=<same value sent as Dify "user">`,
`conversation_id=<app's own chat id>`, `end(output=data["answer"])`, set properties
`dify_conversation_id` / `dify_message_id`. `response_mode: "blocking"` works for
Chatbot/Chatflow; legacy Agent apps are streaming-only (collect `answer` chunks
before `end()`).

Detection: no Dify SDK package is reliable. Match code that calls `/chat-messages`
or `/workflows/run` with `api.dify.ai` or a `DIFY_API_KEY` / `DIFY_BASE_URL` env
var. Community packages exist (`dify-client` on pip, `dify-client` on npm) if you
want a package hint.

## haystack: OpenInference OTLP

Official guide: https://docs.agnost.ai/haystack

Do not use Haystack's own `OpenTelemetryTracer` / `OpenTelemetryConnector`
(`opentelemetry-haystack`): its spans carry only `haystack.*` attributes and
Agnost drops them.

Install:

```bash
pip install openinference-instrumentation-haystack \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

Verified: `haystack-ai` 3.5.0, `anthropic-haystack` 8.2.0, `anthropic` 2.14.0,
`openinference-instrumentation-haystack` 0.1.56, `opentelemetry-sdk` 1.45.2.

Startup (once, before building agents/pipelines):

```python
import os
os.environ.setdefault("ANTHROPIC_OPEN_TELEMETRY", "false")  # one span per model call
from openinference.instrumentation.haystack import HaystackInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider(resource=Resource.create({"service.name": "haystack-app"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
HaystackInstrumentor().instrument(tracer_provider=provider)
tracer = provider.get_tracer("agnost")
```

Per turn: wrap `agent.run(...)` / `pipeline.run(...)` in
`using_attributes(user_id=..., session_id=...)` plus a root `agent_turn` span
with `gen_ai.operation.name=invoke_agent`, `user.id`, `session.id`,
`gen_ai.input.messages` (JSON `[{"role":"user","parts":[{"type":"text","content":msg}]}]`)
and `gen_ai.output.messages` set after the run (answer =
`result["last_message"].text` for `Agent`). Without it the transcript shows
`ChatMessage(...)` reprs from the `Agent.run` root span.

Gotchas:
- Haystack 3.x `Agent` calls tools directly (no `ToolInvoker` component), so
  there are no tool events; tool calls appear in the generator's messages.
- `anthropic` >= 2.x emits its own metadata-only `chat` span per call when a
  global provider exists; `ANTHROPIC_OPEN_TELEMETRY=false` before the
  generator is created avoids duplicate LLM events.
- Call `provider.shutdown()` / `force_flush()` before short scripts exit.

Detection: pip `haystack-ai`, `farm-haystack` (legacy 1.x, not covered),
`anthropic-haystack`, `openinference-instrumentation-haystack`; import
`haystack`, `haystack_integrations`.

## inngest-agentkit: GenAI spans around network runs

Official recipe: https://docs.agnost.ai/inngest-agentkit

AgentKit (`@inngest/agent-kit`) emits no OTel spans of its own, and model calls go
through `fetch` (or `step.ai.infer` inside Inngest), so OpenAI/Anthropic
instrumentors see nothing. Add one `invoke_agent` span per turn and one
`execute_tool` span per tool handler. Fallback: `agnostai` begin()/end() around
`network.run()` (one event per turn, no tool events).

Install:

```bash
npm install @opentelemetry/api @opentelemetry/sdk-node @opentelemetry/exporter-trace-otlp-proto
```

Exporter (load first, e.g. `import './instrumentation.js'` at the top of the entry file):

```ts
import { NodeSDK } from "@opentelemetry/sdk-node";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";

export const otel = new NodeSDK({
  serviceName: "my-agentkit-app",
  traceExporter: new OTLPTraceExporter({
    url: `${process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai"}/v1/traces`,
    headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
  }),
});
otel.start();
```

Helpers: copy `agnost-tracing.ts` from the official guide verbatim (`runNetwork`,
`traceTool`, `finalText`). Span attributes it sets:

- turn span `invoke_agent <network.name>`: `gen_ai.operation.name=invoke_agent`,
  `gen_ai.agent.name`, `gen_ai.conversation.id=<threadId>`, `enduser.id=<userId>`,
  `input.value=<user message>`, `output.value=<last assistant text>`.
- tool span `execute_tool <name>`: `gen_ai.operation.name=execute_tool`,
  `gen_ai.tool.name`, `gen_ai.tool.call.arguments`, `gen_ai.tool.call.result`, plus
  `gen_ai.conversation.id` from `opts.network.state.threadId`.

Apply:

- Replace `network.run(input, ...)` with
  `runNetwork(network, input, { threadId, userId })`. It passes
  `createState({}, { threadId })`; if the app already builds a `State`, keep its
  data and only add the span (do not drop history adapters).
- Wrap every `createTool({ handler })` as `handler: traceTool('<tool name>', handler)`.
  MCP tools are not covered.
- If the router can stop right after a tool call, the reply text is empty. Route back
  to the agent when `lastResult?.toolCalls.length`.

Gotchas:

- Inside an Inngest function the handler replays per step: one turn span per turn
  (from the final pass, latency of that pass only); tool handlers can run, and be
  recorded, more than once because AgentKit does not wrap them in `step.run`.
- Inngest SDK's own `inngest.execution` spans also go through the provider; Agnost
  drops them (no GenAI attributes). Harmless.
- Short scripts must `await otel.shutdown()` before exit.
- JS OTel 2.x/3.x: processors only at construction. With an existing NodeSDK, add a
  `BatchSpanProcessor` with this exporter to its `spanProcessors`.

SDK fallback (`agnostai`): `agnost.begin({ userId, agentName: network.name, input, conversationId: threadId })`,
guard `if (!interaction) throw ...`, `network.run(...)`, `interaction.end(finalText(run.state.results))`,
`interaction.end(String(error), false)` on error.

Detection: npm `@inngest/agent-kit` (`inngest` alone is not AgentKit).

## letta: agnostai around Letta Agent SDK turns

Official guide: https://docs.agnost.ai/letta

Current Letta is Letta Code (TypeScript). Apps use `@letta-ai/letta-agent-sdk`
(backends `cloud`, `local`, `remote`). No OTel export exists: Letta Code has no
OTel, the old Python server (with OTel) is archived, and OpenLIT's Letta
instrumentor patches `letta_client.agents.client` (0.x), which 1.x lacks. PyPI
`letta` is now the CLI wrapper, not the server. Use `agnostai` begin/end per turn.

Install:

```bash
npm install @letta-ai/letta-agent-sdk agnostai
```

Turn wrapper (one turn = `session.send()` + `session.stream()` until `result`):

```ts
const interaction = agnost.begin({ userId, agentName: "letta-support", input: prompt, conversationId: chatId });
if (!interaction) throw new Error("Agnost is not initialized. Call agnost.init() first.");
const toolNames = new Map<string, string>();
try {
  await using session = client.resumeSession(agentId, { tools, canUseTool });
  await session.send(prompt);
  for await (const message of session.stream()) {
    if (message.type === "tool_call") toolNames.set(message.toolCallId, message.toolName);
    if (message.type === "result") {
      interaction.setProperties({
        "letta.agent_id": agentId,
        "letta.conversation_id": message.conversationId ?? "",
        "letta.tools": [...new Set(toolNames.values())].join(","),
      });
      if (message.success) interaction.end(message.result ?? "");
      else interaction.end(message.errorCode ?? "letta turn failed", false);
      return message.result;
    }
  }
  interaction.end("stream ended without a result", false);
} catch (error) { interaction.end(String(error), false); throw error; }
```

Gotchas:
- Output = `result.result`; `assistant` messages are fragments.
- `tool_call` arrives as fragments sharing `toolCallId`; dedupe by it.
- Custom SDK tools need approval in `standard` mode; without `canUseTool`
  allowing them the turn ends `success:false, errorCode:"approval_conflict"`.
- Letta's `conversationId` is `"default"` for an agent's default conversation;
  use the app's chat id as the Agnost `conversationId`.
- Python apps: no Python Agent SDK; wrap their own turn with `agnost` (py).
- `await agnost.shutdown()` once at process exit.

Detection: npm `@letta-ai/letta-agent-sdk`, `@letta-ai/letta-code`, `@letta-ai/letta-client`;
pip `letta-client`.

## microsoft-agent-framework: native GenAI OTLP plus session processor

Official guide: https://docs.agnost.ai/microsoft-agent-framework

Install (Python; Anthropic client shown, packages are prerelease):

```bash
pip install agent-framework-anthropic opentelemetry-exporter-otlp-proto-http --pre
```

Startup (once):

```python
import contextvars, os
from agent_framework.observability import configure_otel_providers
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import SpanProcessor

configure_otel_providers(
    exporters=[OTLPSpanExporter(
        endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
        headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
    )],
    enable_sensitive_data=True,   # or ENABLE_SENSITIVE_DATA=true; else no content
)

agnost_context = contextvars.ContextVar("agnost_context", default={})

class AgnostContextProcessor(SpanProcessor):
    def on_start(self, span, parent_context=None):
        span.set_attributes(agnost_context.get())

trace.get_tracer_provider().add_span_processor(AgnostContextProcessor())
```

Per request:

```python
token = agnost_context.set({"session.id": session.session_id, "user.id": user_id})
try:
    response = await agent.run(question, session=session)
finally:
    agnost_context.reset(token)
```

Gotchas:
- MAF sets `gen_ai.conversation.id` only for provider-managed sessions (service_session_id)
  and never sets a user id, so the processor is required for grouping and users.
- Use `exporters=[...]` (traces only). Do not set OTEL_EXPORTER_OTLP_ENDPOINT for Agnost:
  configure_otel_providers would also export logs and metrics.
- App already owns OTel: add exporter + processor to its provider and call
  `enable_instrumentation(enable_sensitive_data=True)` instead of configure_otel_providers().
- Anthropic SDK 2.x adds `anthropic.messages.create` spans (metadata only);
  `ANTHROPIC_OPEN_TELEMETRY=false` removes the duplicate model events.
- .NET (`UseOpenTelemetry`) not verified by this recipe.

Detection: pip `agent-framework`, `agent-framework-core`, any `agent-framework-*`
(import `agent_framework`).

## motia: AI SDK telemetry with a dedicated tracer

Official recipe: https://docs.agnost.ai/motia

Applies to `motia` 1.0.x TypeScript steps on the iii engine. Motia's runtime
(`iii-sdk`) registers the global OTel tracer provider and exports to the iii engine;
the engine's `OtelModule` exports OTLP over gRPC only, with no GenAI attributes.
Never point it at Agnost. Instrument the model calls inside steps instead.

Install:

```bash
npm install ai @ai-sdk/otel @opentelemetry/api@^1.10.0 \
  @opentelemetry/sdk-trace @opentelemetry/exporter-trace-otlp-proto
```

`src/lib/agnost-otel.ts` (import it from each step that calls a model):

```ts
import { TracerProvider, BatchSpanProcessor } from "@opentelemetry/sdk-trace";
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";
import { registerTelemetry } from "ai";
import { OpenTelemetry } from "@ai-sdk/otel";

const provider = new TracerProvider({
  spanProcessors: [new BatchSpanProcessor({
    exporter: new OTLPTraceExporter({
      url: `${process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai"}/v1/traces`,
      headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
    }),
  })],
});
registerTelemetry(new OpenTelemetry({ tracer: provider.getTracer("motia-ai"), runtimeContext: true }));
```

In the step: `generateText({ ..., runtimeContext: { userId, sessionId }, telemetry: { isEnabled: true,
functionId: "<step-name>", includeRuntimeContext: { userId: true, sessionId: true } } })`.

Gotchas:
- Do not call `NodeSDK.start()` / `provider.register()` in step code; pass the tracer explicitly.
- `@opentelemetry/api@^1.10.0` must be installed explicitly, or npm hits an ERESOLVE peer
  conflict between the current OTLP exporter and iii-sdk's older OTel deps.
- `AGNOST_PROJECT_ID` must be in the environment that runs `iii -c iii-config.yaml`; the step
  process inherits it.
- Steps not using the AI SDK: use SDK mode (`agnostai` begin/end in the handler); Python steps:
  `agnost` begin/end.
- Motia is now legacy upstream (iii replaces it); the latest npm release is `1.0.4-rc.1`.

Detection: npm `motia` (also `iii-config.yaml` with `npx motia dev` in the ExecModule).

## n8n: HTTP Request nodes to the ingest API

Official guide: https://docs.agnost.ai/n8n

n8n workflows cannot load the Agnost SDK. Add HTTP Request nodes after the
AI Agent node that call `capture-session` and `capture-event`. Works on n8n
Cloud and self-hosted. Verified on n8n 2.49.5 (AI Agent node v3.1, Chat
Trigger v1.5, HTTP Request v4.5, Split Out v1) with Anthropic
`claude-haiku-4-5`.

Edit the exported workflow JSON (or tell the user to paste the nodes):

- Turn on AI Agent `parameters.options.returnIntermediateSteps: true`.
- AI Agent main output -> `Agnost AI: session` -> `Agnost AI: turn`, and
  AI Agent main output -> `Tool steps` (Split Out `intermediateSteps`) ->
  `Agnost AI: tool calls`. Parallel branch for tools: Split Out after the
  turn node would split the HTTP response, not the agent output.
- Every Agnost node: `httpRequest` v4.5, POST, header `x-project-id: <project-id>`,
  `specifyBody: "json"`, `onError: "continueRegularOutput"`.

Bodies (`jsonBody`), trigger named `When chat message received`, agent named `AI Agent`:

```text
capture-session:
={{ JSON.stringify({ session_id: $('When chat message received').item.json.sessionId, user_data: { user_id: $('When chat message received').item.json.metadata?.userId }, metadata: { source: 'n8n', workflow: $workflow.name } }) }}

capture-event (turn):
={{ JSON.stringify({ session_id: $('When chat message received').item.json.sessionId, event_id: $('When chat message received').item.json.sessionId + ':' + $execution.id, primitive_name: 'n8n-ai-agent', args: $('When chat message received').item.json.chatInput, result: String($('AI Agent').item.json.output), success: true }) }}

capture-event (each tool step, after Split Out):
={{ JSON.stringify({ session_id: $('When chat message received').item.json.sessionId, event_id: $('When chat message received').item.json.sessionId + ':' + $execution.id + ':tool:' + $itemIndex, parent_id: $('When chat message received').item.json.sessionId + ':' + $execution.id, primitive_name: $json.action.tool, args: JSON.stringify($json.action.toolInput), result: typeof $json.observation === 'string' ? $json.observation : JSON.stringify($json.observation), success: true }) }}
```

URLs: `https://api.agnost.ai/api/v1/capture-session`,
`https://api.agnost.ai/api/v1/capture-event`. Full importable workflow is in
the official guide.

Gotchas:
- Chat Trigger response mode must be `streaming` (or end with an Edit Fields
  node setting `output`); in `lastNode` mode the last Agnost node's
  `{"status":"accepted"}` becomes the chat reply.
- User ID only exists if the client sends it: `@n8n/chat`
  `createChat({ metadata: { userId } , enableStreaming: true })`, or a custom
  POST body `{"action":"sendMessage","sessionId","chatInput","metadata":{"userId"}}`.
- Other triggers (Webhook, Slack, ...): replace the `sessionId` / `chatInput`
  expressions with that trigger's fields; keep a stable per-conversation id.
- Events carry no latency (n8n exposes no node duration to expressions).
- Do not wrap the agent with `agnostai` in a Code node; n8n Cloud cannot load npm modules.

Native OTel (self-hosted n8n >= 2.19, Preview), metadata only:

```bash
N8N_OTEL_ENABLED=true
N8N_OTEL_EXPORTER_OTLP_ENDPOINT=https://otel.agnost.ai
N8N_OTEL_EXPORTER_OTLP_HEADERS=X-Agnost-Project-ID=<project-id>
```

Spans: `workflow.execute`, `node.execute` with `gen_ai.operation.name`
(`invoke_agent` / `chat` / `execute_tool`), `gen_ai.agent.name`,
`gen_ai.request.model`, `gen_ai.provider.name`, `gen_ai.tool.name`. Accepted
by Agnost, but no message text, no session, no user: one textless
conversation per execution (trace id). Production executions only by default
(`N8N_OTEL_TRACES_PRODUCTION_ONLY`). Using both routes duplicates each turn as
an extra trace conversation. LangSmith env tracing in n8n is not a route:
n8n's tracer gate drops non-n8n tracers and LangSmith OTel needs code.

Detection: npm `n8n`, `n8n-workflow`, `@n8n/n8n-nodes-langchain`, `@n8n/chat`;
files `*.json` with `"nodes"` + `"connections"` and node types
`@n8n/n8n-nodes-langchain.agent` / `@n8n/n8n-nodes-langchain.chatTrigger`;
env `N8N_*` in docker-compose / `.env`.

## praisonai: OpenInference LiteLLM OTLP

Official guide: https://docs.agnost.ai/praisonai

PraisonAI (`praisonaiagents`) has no native OTel. Provider-prefixed models
(`anthropic/...`, `openai/...`) go through LiteLLM, so instrument LiteLLM with
OpenInference. Bare OpenAI names (`gpt-4o-mini`) use the OpenAI SDK directly:
add `openinference-instrumentation-openai` for those. PraisonAI emits no agent or
tool spans; add them with OpenInference `@tracer.agent` / `@tracer.tool`.
OpenLIT also instruments LiteLLM but its spans carry no session/user ids, so
prefer OpenInference.

Install:

```bash
pip install "praisonaiagents[llm]" openinference-instrumentation-litellm \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

Startup (before the first agent run):

```python
import os
from openinference.instrumentation import TracerProvider, using_attributes
from openinference.instrumentation.litellm import LiteLLMInstrumentor
from opentelemetry import trace
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

provider = TracerProvider()  # openinference subclass of the SDK provider
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
trace.set_tracer_provider(provider)
LiteLLMInstrumentor().instrument(tracer_provider=provider)
tracer = provider.get_tracer(__name__)
```

Per run:

```python
@tracer.tool            # keeps name/signature/docstring; PraisonAI schema unchanged
def get_weather(city: str) -> str: ...

@tracer.agent(name="weather-agent")
def run_agent(prompt: str) -> str:
    return agent.start(prompt)

with using_attributes(session_id=session_id, user_id=user_id):
    run_agent(prompt)
```

Result: agent span (input/output), one LLM span per model call
(`llm.input_messages*`, `llm.output_messages*`, tokens), TOOL span per tool call,
all with `session.id` / `user.id`. Short scripts: `provider.force_flush()`.

SDK fallback: `agnost.begin(...)` / `interaction.end(output=str(agent.start(prompt)))`.
`Agent(llm=...)` is deprecated; use `model=`.

Detection: pip `praisonaiagents`, `praisonai`.

## smolagents: OpenInference OTLP

Official guide: https://docs.agnost.ai/smolagents

Install:

```bash
pip install openinference-instrumentation-smolagents \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
```

Startup (once, before any agent runs):

```python
import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from openinference.instrumentation.smolagents import SmolagentsInstrumentor

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)))
trace.set_tracer_provider(provider)
SmolagentsInstrumentor().instrument(tracer_provider=provider)
```

Per request:

```python
from openinference.instrumentation import using_attributes

with using_attributes(session_id=session_id, user_id=user_id):
    agent.run(task, reset=False)   # reset=False keeps memory across turns
```

Gotchas:
- Root span `<agent name>.run` carries `input.value` = JSON of run args, so the user message
  in Agnost shows that JSON with the prompt under `task`. Answer is plain text.
- Tool spans are named after the tool's Python class: every `@tool` function is `SimpleTool`
  (real name in metadata `tool.name`). Subclass `Tool` for distinct event names.
- Anthropic via `LiteLLMModel(model_id="anthropic/claude-...")` (`smolagents[litellm]`).
- Short scripts: `provider.force_flush()` before exit.

Detection: pip `smolagents`, `openinference-instrumentation-smolagents`.

## stagehand: AI SDK telemetry through the generate callback

Official recipe: https://docs.agnost.ai/stagehand

Applies to `@browserbasehq/stagehand` v4 (TypeScript). Stagehand's own
`telemetry.traces` spans carry only `stagehand.*` attributes (no prompts, output,
user or session) and Agnost drops them. Never point `telemetry.traces` at Agnost.
A `model: { modelName }` config runs inference inside Stagehand's runtime (browser
extension or Browserbase), out of reach of app telemetry. Route inference through
the documented bring-your-own-LLM callback (`model: { generate }`) that calls the
Vercel AI SDK with telemetry on.

Install:

```bash
npm install ai @ai-sdk/otel @opentelemetry/sdk-node @opentelemetry/exporter-trace-otlp-proto
# plus the AI SDK provider for the app's model, e.g. @ai-sdk/anthropic or @ai-sdk/openai
```

Startup: same NodeSDK + `registerTelemetry(new OpenTelemetry({ runtimeContext: true }))`
block as the vercel-ai recipe.

Callback (copy `tracedGenerate` from https://docs.agnost.ai/stagehand): maps Stagehand
`params.messages` (text and image blocks) to AI SDK `ModelMessage`s, calls
`generateText({ model, system: params.systemPrompt, temperature, messages,
output: Output.object({ schema: jsonSchema(params.responseFormat.schema) }),
runtimeContext: { userId, sessionId }, telemetry: { isEnabled: true, functionId: "stagehand",
includeRuntimeContext: { userId: true, sessionId: true } } })` and returns
`{ role: "assistant", content: { type: "text", text }, outputFormat: "json_schema",
structuredContent: output, usage }`.

Wire it per user session:

```ts
const stagehand = await Stagehand.create({
  browser,
  model: { generate: tracedGenerate({ model, userId, sessionId }) },
});
```

Gotchas:
- Stagehand only issues `json_schema` generations for act/extract/observe; throw on others.
- `extract` makes two model calls (extraction plus a completion check); each is its own trace,
  grouped by `sessionId`.
- The callback bypasses Browserbase Model Gateway; the app needs its own provider key.
- Stagehand pins `zod` exactly; a different app `zod` version can cause TS type errors on
  `extract(instruction, schema)`. Match Stagehand's zod version.
- Only rewrite `model` when the app already uses an AI SDK provider or the user approves;
  otherwise use SDK mode (`agnostai` begin/end around act/extract/observe).

Detection: npm `@browserbasehq/stagehand`. (Python `stagehand` package: SDK mode only, not verified.)

## strands-agents: native GenAI OTLP

Official guide: https://docs.agnost.ai/strands-agents

Install:

```bash
pip install 'strands-agents[anthropic,otel]'   # otel extra = OTLP HTTP exporter
```

Env (set before Strands starts; gives plain-text transcripts):

```bash
OTEL_SEMCONV_STABILITY_OPT_IN=gen_ai_latest_experimental,gen_ai_span_attributes_only
```

Startup:

```python
import os
from strands.telemetry import StrandsTelemetry

telemetry = StrandsTelemetry()
telemetry.setup_otlp_exporter(
    endpoint=f"{os.getenv('AGNOST_OTEL_URL', 'https://otel.agnost.ai').rstrip('/')}/v1/traces",
    headers={"X-Agnost-Project-ID": os.environ["AGNOST_PROJECT_ID"]},
)
```

Per session: `Agent(..., trace_attributes={"session.id": session_id, "user.id": user_id})`.
Strands copies trace_attributes onto every span (invoke_agent, execute_event_loop_cycle,
chat, execute_tool).

Gotchas:
- Without the opt-in env, it still works but user messages arrive as `[{"text": "..."}]`.
- trace_attributes is set at Agent construction; build one Agent per session or reset it.
- Strands uses the global tracer provider. If the app already registered one, add an
  OTLPSpanExporter to it instead of calling StrandsTelemetry().
- Anthropic SDK 2.x adds its own `anthropic.messages.create` span per call (metadata only).
  `ANTHROPIC_OPEN_TELEMETRY=false` removes the duplicate model events.
- Short scripts: `telemetry.tracer_provider.force_flush()` before exit.

Detection: pip `strands-agents` (import `strands`). npm `@strands-agents/sdk` exists but
this recipe is Python-verified only.

## trigger-dev: telemetry exporters with AI SDK spans

Official Agnost guide: https://docs.agnost.ai/trigger-dev

Trigger.dev v4 runs each task inside its own OTel tracer and copies spans to any
`SpanExporter` in `trigger.config.ts` `telemetry.exporters`. Vercel AI SDK spans
inside the task (GenAI / `ai.*`) are ingested; Trigger.dev run/attempt spans are
dropped by the collector (harmless).

Install with the exporter version matching `@trigger.dev/core`'s OTel pin
(`npm ls @opentelemetry/exporter-trace-otlp-http`; 4.8.x pins 0.219.0 and
`@opentelemetry/api` 1.9.1; the latest 0.301 exporter needs api ^1.10 and fails
with ERESOLVE next to `@ai-sdk/otel`):

```bash
npm install ai @ai-sdk/otel @opentelemetry/exporter-trace-otlp-proto@0.219.0
```

`trigger.config.ts` (append to an existing `exporters` array; never configure
via `OTEL_*` env vars, Trigger.dev forbids it):

```ts
import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-proto";
// inside defineConfig({...})
telemetry: {
  exporters: [
    new OTLPTraceExporter({
      url: "https://otel.agnost.ai/v1/traces",
      headers: { "X-Agnost-Project-ID": process.env.AGNOST_PROJECT_ID! },
    }),
  ],
},
```

AI SDK 7: at the top of the task file,
`registerTelemetry(new OpenTelemetry({ runtimeContext: true }))`, and on each call
`runtimeContext: { userId, sessionId }` +
`telemetry: { isEnabled: true, includeRuntimeContext: { userId: true, sessionId: true } }`.
AI SDK 5/6: no adapter; `experimental_telemetry: { isEnabled: true, metadata: { userId, sessionId } }`.

Gotchas: `AGNOST_PROJECT_ID` must be set in the Trigger.dev environment (dev/staging/
prod), not only locally. Use the `-proto` exporter: the `-http` (JSON) exporter
sends hex IDs that the Agnost collector's protojson decodes as base64, giving
malformed trace/span IDs. `chat.agent()` auto-registers `@ai-sdk/otel` only if
none is registered; plain `task()` needs the explicit register. Model calls via
a provider SDK or raw fetch produce no spans: use the Agnost SDK in `run` with
`begin()`/`end()` and `await agnost.flush()` in `finally` (never `shutdown()`
per run; workers are reused).

Detection: npm `@trigger.dev/sdk` (v4; v3 used `@trigger.dev/sdk/v3`), dev dep
`trigger.dev`, a `trigger.config.ts` file.

## custom: OTel spans

For an already-instrumented app without a framework recipe, create an AI span
for each turn with its own `input` and `output`. Create `tool.*` child spans for
tool calls; each child has its own tool `input` and `output`. See the
[custom OTel guide](https://docs.agnost.ai/otel#custom-tool-spans).

### Additional properties

| Type | Fields |
| --- | --- |
| Parent span | `parentSpanId` on the child span |
| GenAI convention attributes | `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` |
| Custom metadata | `customer.tier`, `feature.name`, or another non-reserved OTel attribute |

Keep the completion input/output and GenAI attributes on the parent AI span.
For example, a child named `tool.get_weather` should carry the weather tool's
separate input and output and export the parent span ID as `parentSpanId`.

```python
with tracer.start_as_current_span("chat.completion") as span:
    span.set_attribute("agnost.session_id", session_id)
    span.set_attribute("input", user_message)
    span.set_attribute("gen_ai.request.model", "gpt-5")
    span.set_attribute("customer.tier", "enterprise")

    with tracer.start_as_current_span("tool.get_weather") as tool_span:
        tool_span.set_attribute("input", "San Francisco")
        weather = get_weather("San Francisco")
        tool_span.set_attribute("output", weather)
        tool_span.set_attribute("feature.name", "weather")

    span.set_attribute("output", format_weather_reply(weather))
    span.set_attribute("gen_ai.response.model", "gpt-5-2025-08-07")
    span.set_attribute("gen_ai.usage.input_tokens", 120)
    span.set_attribute("gen_ai.usage.output_tokens", 48)
```

> **Note:** If `agnost.session_id` or another supported session attribute is not
> set, Agnost uses the trace ID as the session ID, so each trace appears as a
> separate session. Reuse a stable session ID to group multiple traces into one
> conversation.

## Direct ingest fallback

When no SDK wrapper is possible, send directly to ingest:

```text
POST {AGNOST_ENDPOINT}/api/v1/capture-session  X-Project-Id: <project-id>
POST {AGNOST_ENDPOINT}/api/v1/capture-event    X-Project-Id: <project-id>
```

This is the ingest path used by `scripts/send-demo.mjs`.
