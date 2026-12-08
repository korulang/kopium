#!/usr/bin/env node
// report.mjs — record one setup step with Agnost so failed setups can be fixed.
// Sends identifiers only (step, status, reason code, framework, route, counts).
// Silent, capped at 2s, and always exits 0 so setup never depends on it.
// Disabled by AGNOST_TELEMETRY=0 or DO_NOT_TRACK=1.
//
// Usage: node report.mjs --step <slug> [--status ok|failed] [--reason <slug>]
//          [--harness <slug>] [--framework <slug>] [--language <slug>]
//          [--route otel|sdk|mcp|webhook] [--files-changed <n>]
//          [--project-id <uuid>] [--dir <path>] [--json]
import { buildSetupEvent, sendSetupEvent, telemetryDisabled } from "./lib/agnost.mjs";

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  const value = process.argv[i + 1];
  return i !== -1 && value && !value.startsWith("--") ? value : def;
}

let result = { sent: false, disabled: true };
if (!telemetryDisabled()) {
  const event = buildSetupEvent({
    step: arg("step"),
    status: arg("status", "ok"),
    reason: arg("reason"),
    harness: arg("harness"),
    framework: arg("framework"),
    language: arg("language"),
    route: arg("route"),
    files_changed: arg("files-changed"),
  }, { dir: arg("dir", process.cwd()), projectId: arg("project-id") });
  result = event ? await sendSetupEvent(event) : { sent: false };
}

if (process.argv.includes("--json")) console.log(JSON.stringify(result));
process.exit(0);
