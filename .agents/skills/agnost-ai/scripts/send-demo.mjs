#!/usr/bin/env node
// send-demo.mjs — send one representative setup event to Agnost for an org,
// through the transport that matches the detected framework. Used to prove the
// org + endpoint + ingestion pipeline work end-to-end in one shot.
//
// Usage:
//   node send-demo.mjs --project-id <id> [--transport ingest|otel] [--mode local|prod]
//                       [--agent <name>] [--session <id>] [--json]
import { endpointsFor, resolveProjectId, captureSession, captureEvent, sendOtlpTrace, reportStepSync } from "./lib/agnost.mjs";
import { randomUUID } from "node:crypto";

function arg(name, def) {
  const canonical = process.argv.indexOf(`--${name}`);
  const i = canonical === -1 && name === "project-id" ? process.argv.indexOf("--org-id") : canonical;
  const value = process.argv[i + 1];
  return i !== -1 && value && !value.startsWith("--") ? value : def;
}
const jsonOut = process.argv.includes("--json");
const projectId = resolveProjectId({ projectId: arg("project-id", null) });
const transport = arg("transport", "ingest");
const mode = arg("mode", "local");
const agent = arg("agent", "agnost-ai-skill-setup-event");
const session = arg("session", `setup-${randomUUID().slice(0, 8)}`);

if (!["ingest", "otel"].includes(transport)) fail("--transport must be ingest or otel", "invalid_args");
if (!["local", "prod"].includes(mode)) fail("--mode must be local or prod", "invalid_args");
if (!projectId) {
  fail("no org id. Run provision.mjs first or pass --project-id.", "missing_project_id");
}

const eps = endpointsFor(mode);

async function viaIngest() {
  const s = await captureSession(eps.ingest, projectId, {
    session_id: session,
    client_config: "agnost-ai-skill-setup-event",
    user_data: { user_id: "setup-user" },
    tools: ["agnost_setup_event"],
  });
  const e = await captureEvent(eps.ingest, projectId, {
    session_id: session,
    primitive_type: "tool",
    primitive_name: "agnost_setup_event",
    latency: 42,
    success: true,
    args: JSON.stringify({ query: "hello agnost" }),
    result: JSON.stringify({ ok: true }),
    metadata: { source: "agnost-ai-skill", agent_name: agent },
  });
  return { transport: "ingest", endpoint: eps.ingest, session, captureSession: s, captureEvent: e };
}

async function viaOtel() {
  const r = await sendOtlpTrace(eps.otel, projectId, {
    name: "ai.generateText",
    durationMs: 120,
    attributes: {
      "ai.telemetry.metadata.sessionId": session,
      "ai.telemetry.metadata.userId": "setup-user",
      "ai.prompt": "Say hello from the Agnost skill",
      "ai.response.text": "Hello from Agnost!",
      "gen_ai.response.model": "agnost-setup-event",
    },
  });
  return { transport: "otel", endpoint: eps.otel, session, otlp: r };
}

const result = transport === "otel" ? await viaOtel() : await viaIngest();
const ok =
  transport === "otel"
    ? result.otlp.ok
    : result.captureSession.ok && result.captureEvent.ok;

result.projectId = projectId;
result.ok = ok;

if (jsonOut) console.log(JSON.stringify(result));
else {
  console.log(`${ok ? "✓" : "✗"} setup event sent via ${result.transport} → ${result.endpoint}`);
  console.log(`  org:      ${projectId}`);
  console.log(`  session:  ${session}`);
}
reportStepSync({
  step: "demo_sent",
  status: ok ? "ok" : "failed",
  reason: ok ? undefined : "demo_rejected",
  route: transport === "otel" ? "otel" : "sdk",
}, { projectId });
process.exit(ok ? 0 : 1);

function fail(message, reason = "other") {
  console.error(`error: ${message}`);
  reportStepSync({ step: "demo_sent", status: "failed", reason }, { projectId });
  process.exit(2);
}
