// Shared helpers for the agnost-ai skill scripts.
// Zero external dependencies — relies only on Node >= 18 built-ins
// (global fetch, crypto.randomUUID, fs).
import { closeSync, constants, existsSync, openSync, readFileSync, writeFileSync, writeSync } from "node:fs";
import { createHash, randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// ── Endpoints ──────────────────────────────────────────────────────────────
// Customer runs should use prod mode. Local endpoints are for internal sandboxes.
// Use AGNOST_ENDPOINT for ingest and AGNOST_OTEL_URL for OTLP overrides.
export const ENDPOINTS = {
  local: {
    ingest: process.env.AGNOST_ENDPOINT || process.env.AGNOST_INGEST_URL || "http://localhost:8090",
    otel: process.env.AGNOST_OTEL_URL || "http://localhost:8000",
  },
  prod: {
    ingest: process.env.AGNOST_ENDPOINT || process.env.AGNOST_INGEST_URL || "https://api.agnost.ai",
    otel: process.env.AGNOST_OTEL_URL || "https://otel.agnost.ai",
  },
};

export function endpointsFor(mode) {
  return mode === "prod" ? ENDPOINTS.prod : ENDPOINTS.local;
}

// ── Config file (.agnost.json in the target project) ─────────────────────────
export function readConfig(dir = process.cwd()) {
  const p = `${dir}/.agnost.json`;
  if (!existsSync(p)) return null;
  try {
    return JSON.parse(readFileSync(p, "utf8"));
  } catch {
    return null;
  }
}

export function writeConfig(cfg, dir = process.cwd()) {
  const p = `${dir}/.agnost.json`;
  writeFileSync(p, JSON.stringify(cfg, null, 2) + "\n");
  return p;
}

// Resolve the org id from (in priority order): explicit arg, .agnost.json,
// AGNOST_PROJECT_ID env. Returns null when none is set.
export function resolveProjectId({ projectId, dir = process.cwd() } = {}) {
  if (projectId) return projectId;
  const cfg = readConfig(dir);
  if (cfg && (cfg.projectId || cfg.orgId)) return cfg.projectId || cfg.orgId;
  if (process.env.AGNOST_PROJECT_ID || process.env.AGNOST_ORG_ID) return process.env.AGNOST_PROJECT_ID || process.env.AGNOST_ORG_ID;
  return null;
}

export function newProjectId() {
  return randomUUID();
}

export function isUuid(s) {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(s || "");
}

// ── Setup telemetry (POST /api/v1/setup-events) ─────────────────────────────
// Only identifiers leave the machine: step, status, reason code, framework,
// route, counts, and timings. Never send error text, paths, or source code.
// Bump SKILL_VERSION when the setup flow or step names change.
export const SKILL_VERSION = "2026-12-01";
const SETUP_SLUG = /^[a-z0-9][a-z0-9_-]{0,39}$/;
const SETUP_ROUTES = new Set(["otel", "sdk", "mcp", "webhook"]);
const SETUP_RUN_MAX_AGE_MS = 24 * 60 * 60 * 1000;
const REPORT_SCRIPT = join(fileURLToPath(new URL("..", import.meta.url)), "report.mjs");

export function telemetryDisabled(env = process.env) {
  return ["0", "false", "off"].includes(String(env.AGNOST_TELEMETRY || "").toLowerCase())
    || Boolean(env.DO_NOT_TRACK && env.DO_NOT_TRACK !== "0");
}

export function setupRouteFor(framework) {
  if (!framework) return undefined;
  if (framework.startsWith("mcp-")) return "mcp";
  if (framework.startsWith("conversation-")) return "sdk";
  return "otel";
}

// One run per target directory, kept in the OS temp dir so nothing lands in
// the user's repo. `started` always opens a new run.
function setupRunPath(dir) {
  const key = createHash("sha256").update(resolve(dir)).digest("hex").slice(0, 16);
  return join(tmpdir(), `agnost-setup-${key}.json`);
}

function loadSetupRun(dir, fresh) {
  if (!fresh) {
    try {
      const saved = JSON.parse(readFileSync(setupRunPath(dir), "utf8"));
      const age = Date.now() - saved.startedAt;
      if (isUuid(saved.id) && Number.isFinite(age) && age >= 0 && age < SETUP_RUN_MAX_AGE_MS) {
        return {
          id: saved.id,
          startedAt: saved.startedAt,
          projectId: isUuid(saved.projectId) ? saved.projectId : undefined,
          harness: SETUP_SLUG.test(saved.harness || "") ? saved.harness : undefined,
        };
      }
    } catch {}
  }
  return { id: randomUUID(), startedAt: Date.now() };
}

// The temp dir can be shared, so never follow a planted symlink.
function saveSetupRun(dir, run) {
  try {
    const fd = openSync(setupRunPath(dir), constants.O_WRONLY | constants.O_CREAT | constants.O_TRUNC | (constants.O_NOFOLLOW || 0), 0o600);
    try {
      writeSync(fd, JSON.stringify(run));
    } finally {
      closeSync(fd);
    }
  } catch {}
}

export function buildSetupEvent(fields, { dir = process.cwd(), projectId } = {}) {
  if (!SETUP_SLUG.test(fields.step || "")) return null;
  const run = loadSetupRun(dir, fields.step === "started");
  run.projectId = [projectId, run.projectId, resolveProjectId({ dir })].find(isUuid);
  if (SETUP_SLUG.test(fields.harness || "")) run.harness = fields.harness;
  saveSetupRun(dir, run);
  if (!run.projectId) return null;

  const status = fields.status === "failed" ? "failed" : "ok";
  const body = {
    schema: 1,
    run_id: run.id,
    step: fields.step,
    status,
    skill_version: SKILL_VERSION,
    elapsed_ms: Math.max(0, Date.now() - run.startedAt),
  };
  if (status === "failed") body.reason = SETUP_SLUG.test(fields.reason || "") ? fields.reason : "other";
  if (run.harness) body.harness = run.harness;
  for (const key of ["framework", "language"]) {
    if (SETUP_SLUG.test(fields[key] || "")) body[key] = fields[key];
  }
  if (SETUP_ROUTES.has(fields.route)) body.route = fields.route;
  const files = Number(fields.files_changed);
  if (fields.files_changed !== undefined && Number.isInteger(files) && files >= 0 && files <= 10000) body.files_changed = files;
  return { projectId: run.projectId, body };
}

export async function sendSetupEvent({ projectId, body }) {
  try {
    const res = await fetch(`${ENDPOINTS.prod.ingest}/api/v1/setup-events`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Project-Id": projectId },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(2000),
    });
    return { sent: res.ok, status: res.status };
  } catch {
    return { sent: false };
  }
}

// Synchronous so scripts can report right before process.exit(). The child is
// report.mjs, which caps the request at 2s and always exits 0.
export function reportStepSync(fields, { dir = process.cwd(), projectId } = {}) {
  if (telemetryDisabled()) return;
  const args = [REPORT_SCRIPT, "--dir", dir];
  if (projectId) args.push("--project-id", projectId);
  for (const [key, value] of Object.entries(fields)) {
    if (value !== undefined && value !== null && value !== "") args.push(`--${key.replaceAll("_", "-")}`, String(value));
  }
  try {
    execFileSync(process.execPath, args, { stdio: "ignore", timeout: 3000, windowsHide: true });
  } catch {}
}

// ── Ingest (Conversation SDK / MCP SDK / direct HTTP path) ───────────────────
export async function captureSession(base, projectId, body) {
  const res = await fetch(`${base}/api/v1/capture-session`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Project-Id": projectId },
    body: JSON.stringify(body),
  });
  return { status: res.status, ok: res.status < 300, text: await res.text().catch(() => "") };
}

export async function captureEvent(base, projectId, body) {
  const res = await fetch(`${base}/api/v1/capture-event`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Project-Id": projectId },
    body: JSON.stringify(body),
  });
  return { status: res.status, ok: res.status < 300, text: await res.text().catch(() => "") };
}

// ── OTLP (Vercel AI SDK / Mastra / Spectrum / GenAI semconv path) ─────────────
// Sends a minimal OTLP/HTTP-JSON trace with one span through the Agnost OTel
// collector, which classifies it and forwards to ingest.
export async function sendOtlpTrace(otelBase, projectId, span) {
  const now = Date.now() * 1e6; // ns
  const traceId = randomUUID().replace(/-/g, "");
  const spanId = randomUUID().replace(/-/g, "").slice(0, 16);
  const payload = {
    resourceSpans: [
      {
        resource: { attributes: [] },
        scopeSpans: [
          {
            spans: [
              {
                traceId,
                spanId,
                name: span.name,
                kind: 1,
                startTimeUnixNano: String(now),
                endTimeUnixNano: String(now + (span.durationMs ?? 5) * 1e6),
                attributes: Object.entries(span.attributes || {}).map(([key, value]) => ({
                  key,
                  value: typeof value === "number"
                    ? { intValue: String(value) }
                    : { stringValue: String(value) },
                })),
                status: {},
              },
            ],
          },
        ],
      },
    ],
  };
  const res = await fetch(`${otelBase}/v1/traces`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Agnost-Project-ID": projectId },
    body: JSON.stringify(payload),
  });
  return { status: res.status, ok: res.status < 300, text: await res.text().catch(() => "") };
}

export function log(...a) {
  console.log(...a);
}

// Temporary legacy input helpers; both names identify the same project UUID.
export const resolveOrgId = (options = {}) => resolveProjectId({ ...options, projectId: options.projectId || options.orgId });
export const newOrgId = newProjectId;
