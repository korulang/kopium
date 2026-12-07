#!/usr/bin/env python3
"""Zero-spend SSE fixture replay for the koru reasoning bridge.

Local HTTP stub only; no provider/API traffic. Each case sends init+user to the
real tau-agent binary, closes stdin, and captures the wire stdout/stderr.
Say-producing cases end on EOF; note-only cases exercise the first fold and then
hit the existing silence bound because the canned server keeps answering.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

BIN = str(Path(__file__).parent / "tau-agent-binary")

def sse_obj(obj):
    return b"data: " + json.dumps(obj, ensure_ascii=False).encode() + b"\n\n"

def delta(fields):
    return {"choices": [{"index": 0, "delta": fields}]}

def terminal(reason=None):
    return {"choices": [{"index": 0, "delta": {}, "finish_reason": reason}]}

def usage():
    return {"choices": [], "usage": {"prompt_tokens": 3, "completion_tokens": 2, "cost": 0}}

def void_chunks(reason=None):
    # A genuinely empty completion: role/metadata may stream, but neither
    # delta.content nor any reasoning spelling ever carries a byte.
    return [delta({"role": "assistant"}), terminal(reason)]

def whitespace_void_chunks(reason=None):
    # The whitespace variant of the same invalid completion: bytes arrive in
    # both channels, but neither channel accumulates any non-whitespace.
    return [delta({"content": " \n\t", "reasoning_content": " \t"}), terminal(reason)]

def valid_chunks():
    return [
        delta({"content": 'say(text: "retry survived'}),
        delta({"content": '")'}),
        terminal("stop"),
    ]

def toolcall_chunks():
    args = json.dumps({"program": 'say(text: "tool survived")'})
    return [
        delta({"tool_calls": [{"index": 0, "id": "call_0", "type": "function", "function": {"name": "koru", "arguments": args[:12]}}]}),
        delta({"tool_calls": [{"index": 0, "function": {"arguments": args[12:]}}]}),
        terminal("stop"),
    ]

def body_for(case, attempt=1):
    if case == "toolcall-valid":
        return b"".join(sse_obj(x) for x in toolcall_chunks()) + sse_obj(usage()) + b"data: [DONE]\n\n"
    if case == "void-then-valid":
        chunks = void_chunks() if attempt == 1 else valid_chunks()
        return b"".join(sse_obj(x) for x in chunks) + sse_obj(usage()) + b"data: [DONE]\n\n"
    if case == "void-whitespace-then-valid":
        chunks = whitespace_void_chunks("stop") if attempt == 1 else valid_chunks()
        return b"".join(sse_obj(x) for x in chunks) + sse_obj(usage()) + b"data: [DONE]\n\n"
    if case == "void-persistent":
        chunks = void_chunks("stop")
        return b"".join(sse_obj(x) for x in chunks) + sse_obj(usage()) + b"data: [DONE]\n\n"
    if case == "void-length":
        chunks = void_chunks("length")
        return b"".join(sse_obj(x) for x in chunks) + sse_obj(usage()) + b"data: [DONE]\n\n"
    if case == "empty":
        chunks = [
            delta({"reasoning_content": 'alpha reasoning with quote " and backslash \\ '}),
            delta({"reasoning_content": "line one\nline two\tEND"}),
            delta({"content": ""}),
        ]
    elif case == "thin":
        chunks = [
            delta({"content": 'say(text: "hi', "reasoning_content": "thin fold alpha "}),
            delta({"content": '")'}),
            delta({"reasoning_content": "tail"}),
        ]
    elif case == "normal":
        pad = "x" * 130
        chunks = [
            delta({"content": 'say(text: "' + pad, "reasoning_content": "must not fold"}),
            delta({"content": '")'}),
        ]
    elif case == "plain":
        chunks = [delta({"content": 'say(text: "plain'}), delta({"content": '")'})]
    elif case == "whitespace":
        chunks = [delta({"content": " \n\t", "reasoning_content": "whitespace fold works"})]
    elif case == "long":
        chunks = [delta({"reasoning_content": "H" * 1490 + "T" * 210})]
    elif case == "bare-reasoning":
        chunks = [delta({"reasoning": "bare spelling works"})]
    elif case == "object-reasoning":
        chunks = [delta({"reasoning": {"content": "object content works"}})]
    else:
        raise ValueError(case)
    return b"".join(sse_obj(x) for x in chunks) + sse_obj(usage()) + b"data: [DONE]\n\n"

class Handler(BaseHTTPRequestHandler):
    case = "empty"
    attempts = 0
    def do_POST(self):
        type(self).attempts += 1
        n = int(self.headers.get("content-length") or 0)
        self.rfile.read(n)
        payload = body_for(self.case, type(self).attempts)
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
    def log_message(self, fmt, *args):
        pass

def run_case(case):
    Handler.case = case
    Handler.attempts = 0
    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    with tempfile.TemporaryDirectory(prefix="kopium-reasoning-receipts-") as receipts:
        env = dict(os.environ)
        env.update({
            "KOPIUM_API_URL": f"http://127.0.0.1:{port}/v1/chat/completions",
            "OPENROUTER_API_KEY": "zero-spend-probe",
            "KOPIUM_RECEIPT_DIR": receipts,
            "KOPIUM_MODEL": "fixture/reasoning-model",
            "KOPIUM_CHANNEL": "toolcall" if case.startswith("toolcall-") else "content",
        })
        env.pop("KOPIUM_TRANSPORT_KEY", None)
        wire_in = json.dumps({"kind":"init","policy":"fixture policy"}) + "\n" + json.dumps({"kind":"user","text":"hello"}) + "\n"
        p = subprocess.Popen([BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             cwd="/Users/larsde/src/kopium/bench", env=env)
        try:
            out, err = p.communicate(wire_in.encode(), timeout=35)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            print(f"=== {case}: TIMEOUT ===")
        print(f"=== {case} rc={p.returncode} attempts={Handler.attempts} ===")
        print("STDOUT:")
        print(out.decode("utf-8", "replace"), end="")
        print("STDERR:")
        print(err.decode("utf-8", "replace"), end="")
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)

for case in sys.argv[1:] or ["empty", "thin", "normal", "bare-reasoning", "object-reasoning"]:
    run_case(case)
