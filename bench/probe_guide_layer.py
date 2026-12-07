#!/usr/bin/env python3
"""Zero-spend probe for the marshal-side guide layer.

Runs tau-agent-binary against a localhost SSE stub; no benchmark tasks and no
provider spend. This is a probe harness, not a shipped surface.
"""

import json
import os
import re
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).parent


def sse_response(program: str) -> bytes:
    # JSON-encode the program as the chat content string. One content chunk,
    # one usage chunk, then DONE — the exact OpenAI-compatible SSE shape the
    # wire already consumes.
    content = json.dumps(program)
    c1 = {"choices": [{"delta": {"content": json.loads(content)}}]}
    c2 = {"choices": [], "usage": {"prompt_tokens": 11, "completion_tokens": 7, "cost": 0.0}}
    return (
        "data: " + json.dumps(c1) + "\n\n" +
        "data: " + json.dumps(c2) + "\n\n" +
        "data: [DONE]\n\n"
    ).encode()


class Stub:
    def __init__(self, programs):
        self.programs = list(programs)
        self.requests = []
        self.httpd = None

    def start(self):
        outer = self
        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("content-length", "0"))
                body = self.rfile.read(n).decode()
                outer.requests.append(body)
                i = min(len(outer.requests) - 1, len(outer.programs) - 1)
                payload = sse_response(outer.programs[i])
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                self.send_header("content-length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            def log_message(self, fmt, *args):
                pass
        self.httpd = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{self.httpd.server_port}/v1/chat/completions"

    def stop(self):
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()


def make_agent(url, tmp, programs):
    os.environ["KOPIUM_API_URL"] = url
    os.environ["OPENROUTER_API_KEY"] = "probe-no-spend"
    os.environ["KOPIUM_MODEL"] = "probe-model"
    os.environ["KOPIUM_RECEIPT_DIR"] = str(tmp)
    os.environ["KOPIUM_REASONING"] = "default"
    from kopium_agent import KopiumAgent
    return KopiumAgent(tools=[], domain_policy="probe policy", llm="openrouter/probe-model")


def transcript_text(request_body):
    req = json.loads(request_body)
    return "\n".join(str(m.get("content", "")) for m in req.get("messages", []))


def logged_raw(agent):
    raw = bytearray()
    orig = agent._readline
    def logged():
        line = orig()
        if line:
            raw.extend(line + b"\n")
        return line
    agent._readline = logged
    return raw


def probe_upgrade():
    tmp = Path(tempfile.mkdtemp(prefix="kopium-guide-probe-up-"))
    stub = Stub(['say(text: "understood")'])
    url = stub.start()
    agent = make_agent(url, tmp, None)
    raw = logged_raw(agent)
    try:
        agent._ensure_proc()
        agent._send({"kind": "user", "text": "I want an upgrade to first class"})
        out = agent._recv()
        assert out["kind"] == "say", out
        assert len(stub.requests) >= 1, "stub saw no model request"
        text = transcript_text(stub.requests[0])
        raw_s = raw.decode(errors="replace")
        return {
            "request_has_upgrade_key": "domain reference — keyword/Upgrade:" in text,
            "request_has_upgrade_prose": "A cabin upgrade is NOT a modification under policy" in text,
            "raw_has_guide_context": '"kind":"guide-context"' in raw_s,
            "raw_has_upgrade_prose": "A cabin upgrade is NOT a modification under policy" in raw_s,
            "say": out["text"],
        }
    finally:
        agent.stop()
        stub.stop()


def probe_error():
    tmp = Path(tempfile.mkdtemp(prefix="kopium-guide-probe-err-"))
    stub = Stub(['calculate(expression: "1+")', 'say(text: "recovered")'])
    url = stub.start()
    agent = make_agent(url, tmp, None)
    raw = logged_raw(agent)
    try:
        agent._ensure_proc()
        agent._send({"kind": "user", "text": "please calculate"})
        call = agent._recv()
        assert call["kind"] == "call", call
        agent._send({"kind": "result", "id": call["id"], "content": "transport failure", "error": True})
        out = agent._recv()
        assert out["kind"] == "say", out
        assert len(stub.requests) >= 2, f"stub saw {len(stub.requests)} requests"
        text = transcript_text(stub.requests[1])
        raw_s = raw.decode(errors="replace")
        return {
            "request_has_error_key": "domain reference — calculate->error:" in text,
            "request_has_error_prose": "A call failed at the transport or environment layer" in text,
            "raw_has_error_prose": "A call failed at the transport or environment layer" in raw_s,
            "transitions_echoed": "calculate->error" in raw_s,
            "say": out["text"],
        }
    finally:
        agent.stop()
        stub.stop()


def probe_interpolation_component():
    # Component-level zero-spend proof of the exact render rule against a
    # wire-shaped state payload (integration of the same state stream is
    # covered by the two probes above).
    from guide_engine import GuideEngine
    eng = GuideEngine(HERE / "guide_table.txt")
    ev = {
        "kind": "guide-context", "seq": 99, "phase": "user",
        "text": "###STOP###", "open_reservations": "get_reservation_details_XEHM4B",
        "held_bookings": "none",
    }
    guides = eng.guides_for_context(ev)
    assert len(guides) == 1, guides
    return {
        "key": guides[0].key,
        "interpolated": "get_reservation_details_XEHM4B" in guides[0].text,
        "placeholder_remaining": "{{open_reservations}}" in guides[0].text or "{{ open_reservations }}" in guides[0].text,
    }


def probe_hangup_integration():
    tmp = Path(tempfile.mkdtemp(prefix="kopium-guide-probe-hang-"))
    stub = Stub([
        'get-reservation-details(reservation_id: "XEHM4B")',
        'say(text: "details held")',
        'say(text: "closed")',
    ])
    url = stub.start()
    agent = make_agent(url, tmp, None)
    raw = logged_raw(agent)
    try:
        agent._ensure_proc()
        agent._send({"kind": "user", "text": "look up XEHM4B"})
        call = agent._recv()
        assert call["kind"] == "call", call
        reservation = json.dumps({"reservation_id":"XEHM4B","user_id":"u1","flights":[],"passengers":[],"payment_history":[],"status":"active"})
        agent._send({"kind":"result","id":call["id"],"content":reservation,"error":False})
        first = agent._recv()
        assert first["kind"] == "say", first
        agent._send({"kind":"user","text":"###STOP###"})
        final = agent._recv()
        assert final["kind"] == "say", final
        assert len(stub.requests) >= 3, f"stub saw {len(stub.requests)} requests"
        text = transcript_text(stub.requests[2])
        m = re.search(r"reservation-open binding now open — ([^ —]+)", text)
        return {
            "request_has_hangup_key": "domain reference — keyword/Hangup:" in text,
            "request_has_live_spelling": "get_reservation_details_XEHM4B" in text,
            "placeholder_remaining": "{{open_reservations}}" in text or "{{ open_reservations }}" in text,
            "spelling_context": (m.group(1) if m else ""),
            "raw_has_hangup_prose": "The user has hung up" in raw.decode(errors="replace"),
        }
    finally:
        agent.stop()
        stub.stop()


def probe_shell_purity():
    # Bare wire: init deliberately omits guide_layer. The same localhost stub
    # answers the model call; stdout must contain neither context events nor
    # any guide prose.
    import subprocess
    tmp = Path(tempfile.mkdtemp(prefix="kopium-guide-probe-shell-"))
    stub = Stub(['say(text: "bare")'])
    url = stub.start()
    env = dict(os.environ)
    env.update({
        "KOPIUM_API_URL": url,
        "OPENROUTER_API_KEY": "probe-no-spend",
        "KOPIUM_MODEL": "probe-model",
        "KOPIUM_RECEIPT_DIR": str(tmp),
        "KOPIUM_REASONING": "default",
    })
    inp = json.dumps({"kind": "init", "policy": "probe policy"}) + "\n" + json.dumps({"kind": "user", "text": "upgrade please"}) + "\n"
    try:
        proc = subprocess.Popen([str(HERE / "tau-agent-binary")], cwd=HERE, env=env,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = proc.communicate(inp.encode(), timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = proc.communicate()
            return {"error": "bare wire timed out", "stdout": out.decode(errors="replace"), "stderr": err.decode(errors="replace")[-1000:]}
        s = out.decode(errors="replace")
        return {
            "stdout": s,
            "has_guide_context": "guide-context" in s,
            "has_upgrade_prose": "A cabin upgrade is NOT a modification under policy" in s,
            "has_domain_reference": "domain reference" in s,
        }
    finally:
        stub.stop()


def main():
    results = {
        "upgrade": probe_upgrade(),
        "error": probe_error(),
        "interpolation": probe_interpolation_component(),
        "hangup_integration": probe_hangup_integration(),
        "shell_purity": probe_shell_purity(),
    }
    print(json.dumps(results, indent=2, ensure_ascii=False))
    ok = (
        results["upgrade"]["request_has_upgrade_key"] and
        results["upgrade"]["request_has_upgrade_prose"] and
        not results["upgrade"]["raw_has_upgrade_prose"] and
        results["error"]["request_has_error_key"] and
        results["error"]["request_has_error_prose"] and
        not results["error"]["raw_has_error_prose"] and
        results["interpolation"]["interpolated"] and
        not results["interpolation"]["placeholder_remaining"] and
        results["hangup_integration"]["request_has_hangup_key"] and
        results["hangup_integration"]["request_has_live_spelling"] and
        not results["hangup_integration"]["placeholder_remaining"] and
        not results["hangup_integration"]["raw_has_hangup_prose"] and
        not results["shell_purity"].get("has_guide_context", True) and
        not results["shell_purity"].get("has_upgrade_prose", True) and
        not results["shell_purity"].get("has_domain_reference", True)
    )
    print("PROBE_GUIDE_LAYER", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
