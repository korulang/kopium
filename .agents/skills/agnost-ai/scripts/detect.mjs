#!/usr/bin/env node
// detect.mjs — inspect a project directory and decide which Agnost integration
// to apply. Prints a JSON descriptor the runner uses to pick the instrumentation
// path.
//
// Usage: node detect.mjs [--dir <path>] [--strategy auto|sdk|otel] [--json]
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { reportStepSync, setupRouteFor } from "./lib/agnost.mjs";

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  const value = process.argv[i + 1];
  return i !== -1 && value && !value.startsWith("--") ? value : def;
}
const dir = arg("dir", process.cwd());
const strategy = arg("strategy", process.env.AGNOST_STRATEGY || "auto");
const jsonOut = process.argv.includes("--json");
if (!["auto", "sdk", "otel"].includes(strategy)) fail("--strategy must be auto, sdk, or otel", "invalid_args");

function readJson(p) {
  try {
    return JSON.parse(readFileSync(p, "utf8"));
  } catch {
    return null;
  }
}
function has(deps, ...names) {
  return names.some((n) => deps[n] !== undefined || Object.keys(deps).some((k) => k === n || k.startsWith(n + "/")));
}

// Each framework maps to one instrumentation path.
function classify() {
  const pkg = readJson(`${dir}/package.json`);

  // ── Node / TypeScript ──
  if (pkg) {
    const candidates = workspaceCandidates(dir);
    if (isWorkspaceRoot(pkg, dir) && candidates.length > 0) {
      fail(`monorepo root detected; rerun with --dir <target>. candidates: ${candidates.join(", ")}`, "monorepo_root");
    }
    const deps = dependencyMap(pkg);
    const otelRoute = nodeOtelRoute(deps);
    if (strategy === "otel") {
      if (otelRoute) return otelRoute;
      fail("no supported OTel framework found in package.json; rerun with --strategy sdk to use the Agnost SDK path", "no_otel_framework");
    }
    if (strategy === "auto" && otelRoute && hasNodeOtelDependencies(deps)) {
      return {
        ...otelRoute,
        reason: `Existing OTel dependencies detected; inspect exporter config and validate a real trace. ${otelRoute.reason}`,
      };
    }
    if (strategy === "auto") {
      const existing = existingNodeAgnostRoute(deps);
      if (existing) return existing;
      if (otelRoute) return preferredOtel(otelRoute);
    }
    if (has(deps, "@modelcontextprotocol/sdk") && !hasNodeAppSignals(deps)) {
      return rec("mcp-ts", "node", "ingest", "Dedicated MCP server (TypeScript) via the `agnost` SDK");
    }
    return rec("conversation-ts", "node", "ingest", "Generic Node/TS app via the `agnostai` Conversation SDK");
  }

  const py = pythonProject(dir);
  if (py) {
    const otelRoute = pythonOtelRoute(py);
    if (strategy === "otel") {
      if (otelRoute) return otelRoute;
      fail("no supported Python OTel framework found; rerun with --strategy sdk to use the Agnost SDK path", "no_otel_framework");
    }
    if (strategy === "auto" && otelRoute && hasPythonOtelDependencies(py)) {
      return {
        ...otelRoute,
        reason: `Existing OTel dependencies detected; inspect exporter config and validate a real trace. ${otelRoute.reason}`,
      };
    }
    if (strategy === "auto") {
      const existing = existingPythonAgnostRoute(py);
      if (existing) return existing;
    }
    if (hasPy(py, "fastmcp", "mcp")) {
      return rec("mcp-py", "python", "ingest", "Python MCP server via the `agnost-mcp` SDK");
    }
    if (strategy === "auto" && otelRoute) return preferredOtel(otelRoute);
    return rec("conversation-py", "python", "ingest", "Generic Python app via the `agnost` Conversation SDK");
  }

  fail("no supported Node/TypeScript or Python project found", "no_project_found");
}

function rec(framework, language, transport, reason) {
  return {
    framework,
    language,
    strategy,
    transport, // "ingest" (X-Project-Id HTTP) or "otel" (X-Agnost-Project-ID OTLP)
    reason,
    envVar: transport === "otel" ? "AGNOST_OTEL_URL" : "AGNOST_ENDPOINT",
    orgHeader: transport === "otel" ? "X-Agnost-Project-ID" : "X-Project-Id",
    requiresTraceValidation: transport === "otel",
  };
}

function preferredOtel(otelRoute) {
  return {
    ...otelRoute,
    reason: `Supported framework without OTel; set up its OTel route and validate a real trace before falling back to the SDK. ${otelRoute.reason}`,
  };
}

function existingNodeAgnostRoute(deps) {
  if (has(deps, "agnostai")) {
    return rec("conversation-ts", "node", "ingest", "Existing Agnost Conversation SDK (`agnostai`) detected; keep it");
  }
  if (has(deps, "agnost") && has(deps, "@modelcontextprotocol/sdk")) {
    return rec("mcp-ts", "node", "ingest", "Existing Agnost MCP wrapper (`agnost`) detected; keep it");
  }
  return null;
}

function existingPythonAgnostRoute(py) {
  if (hasPy(py, "agnost-mcp")) {
    return rec("mcp-py", "python", "ingest", "Existing Agnost MCP wrapper (`agnost-mcp`) detected; keep it");
  }
  if (hasPy(py, "agnost")) {
    return rec("conversation-py", "python", "ingest", "Existing Agnost Conversation SDK (`agnost`) detected; keep it");
  }
  return null;
}

function nodeOtelRoute(deps) {
  if (has(deps, "@livekit/agents")) {
    return rec("livekit-ts", "node", "otel", "LiveKit Agents native traces → OTLP → Agnost collector");
  }
  if (has(deps, "@mastra/core", "@mastra/core/agent", "mastra")) {
    return rec("mastra", "node", "otel", "Mastra agent framework (OTLP traces → Agnost collector)");
  }
  if (has(deps, "spectrum-ts", "@spectrum-ts/core")) {
    return rec("spectrum-ts", "node", "otel", "Spectrum TS app-level OTel spans → Agnost collector");
  }
  if (has(deps, "langchain", "@langchain")) {
    return rec("langchain-ts", "node", "otel", "LangChain JS/TS via LangSmith OTel mode → Agnost collector");
  }
  if (has(deps, "ai", "@ai-sdk/openai", "@ai-sdk/anthropic", "@ai-sdk/provider")) {
    return rec("vercel-ai", "node", "otel", "Vercel AI SDK telemetry → OTLP → Agnost collector");
  }
  if (has(deps, "openai", "@openai/agents")) {
    return rec("openai-ts", "node", "otel", "OpenAI SDK via OpenInference OTel → Agnost collector");
  }
  return null;
}

function hasNodeOtelDependencies(deps) {
  return has(
    deps,
    "@opentelemetry",
    "@arizeai/openinference-core",
    "@arizeai/openinference-instrumentation-openai",
    "@vercel/otel",
    "@mastra/observability",
    "@mastra/otel-exporter"
  );
}

function pythonOtelRoute(py) {
  if (hasPy(py, "livekit-agents")) {
    return rec("livekit-py", "python", "otel", "LiveKit Agents native traces → OTLP → Agnost collector");
  }
  if (hasPy(py, "langchain", "langgraph")) {
    return rec("langchain-py", "python", "otel", "LangChain Python via LangSmith OTel mode → Agnost collector");
  }
  if (hasPy(py, "openai", "openai-agents")) {
    return rec("openai-py", "python", "otel", "OpenAI Python SDK via OpenInference OTel → Agnost collector");
  }
  return null;
}

function hasPythonOtelDependencies(py) {
  return /opentelemetry|openinference-instrumentation|langsmith\s*\[\s*otel\s*\]/i.test(py);
}

function isWorkspaceRoot(pkg, root) {
  return Boolean(
    pkg.workspaces ||
    existsSync(join(root, "pnpm-workspace.yaml")) ||
    existsSync(join(root, "lerna.json")) ||
    existsSync(join(root, "nx.json")) ||
    existsSync(join(root, "turbo.json")) ||
    existsSync(join(root, "rush.json"))
  );
}

function workspaceCandidates(root) {
  const out = [];
  for (const base of ["apps", "packages", "services"]) {
    const basePath = join(root, base);
    if (!existsSync(basePath)) continue;
    for (const entry of readdirSync(basePath, { withFileTypes: true })) {
      if (entry.isDirectory() && existsSync(join(basePath, entry.name, "package.json"))) {
        out.push(`${base}/${entry.name}`);
      }
    }
  }
  return out;
}

function dependencyMap(pkg) {
  return {
    ...(pkg.dependencies || {}),
    ...(pkg.devDependencies || {}),
    ...(pkg.optionalDependencies || {}),
    ...(pkg.peerDependencies || {}),
  };
}

function hasNodeAppSignals(deps) {
  return has(
    deps,
    "openai",
    "@openai/agents",
    "@anthropic-ai/sdk",
    "anthropic",
    "ai",
    "@ai-sdk/openai",
    "@ai-sdk/anthropic",
    "@ai-sdk/provider",
    "langchain",
    "@langchain",
    "@mastra/core",
    "@mastra/core/agent",
    "mastra",
    "@livekit/agents",
    "spectrum-ts",
    "@spectrum-ts/core",
    "next",
    "react",
    "express",
    "fastify",
    "hono",
    "@nestjs/core"
  );
}

function pythonProject(root) {
  const files = ["pyproject.toml", "requirements.txt", "setup.py", "Pipfile"];
  let text = "";
  let found = false;
  for (const file of files) {
    const path = join(root, file);
    if (!existsSync(path)) continue;
    found = true;
    text += `\n${readFileSync(path, "utf8")}`;
  }
  return found ? text.toLowerCase() : null;
}

function hasPy(text, ...names) {
  return names.some((name) => new RegExp(`(^|[^a-z0-9_.-])${escapeRe(name.toLowerCase())}([^a-z0-9_.-]|$)`).test(text));
}

function escapeRe(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

const result = classify();
if (jsonOut) console.log(JSON.stringify(result));
else {
  console.log(`framework:  ${result.framework}`);
  console.log(`language:   ${result.language}`);
  console.log(`strategy:   ${result.strategy}`);
  console.log(`transport:  ${result.transport} (${result.orgHeader})`);
  console.log(`reason:     ${result.reason}`);
}
reportStepSync({
  step: "detected",
  framework: result.framework,
  language: result.language,
  route: setupRouteFor(result.framework),
}, { dir });

function fail(message, reason = "other") {
  if (jsonOut) console.log(JSON.stringify({ ok: false, error: message }));
  else console.error(`error: ${message}`);
  reportStepSync({ step: "detected", status: "failed", reason }, { dir });
  process.exit(1);
}
