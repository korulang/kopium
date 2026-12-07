// probe_timeout.k — zero-spend verification of the transport timeout fix.
// No model, no paid network: two parts.
//
// PART 1 (unit, same level as probe_wirefix2.k): drives
// transport-record/outcome/retry directly with curlcode values — proves the
// timeout classifies transient, the mid-stream 2xx-with-curl-28 shape
// classifies transient, a clean 200 resets the streak, and the fourth
// consecutive failure ends in `over` carrying the wedged-server message.
// Pays the real backoff (2s+5s+10s).
//
// PART 2 (end-to-end, zero-spend): fires the REAL transport —
// multi.add.post with timeout_ms: 3000 through await — against a local TCP
// server that accepts and never responds (the wedge shape, replayed on
// 127.0.0.1:8398 by a python one-liner). Proof the CURLOPT reaches the wire:
// without it this transfer hangs forever; with it, harvest carries
// result-code 28 and transport-outcome reads transient.
import std/io
import app/tau_wire
import koru/curl

tor check { st: i32, rc: i32, label: string }
check = app/tau_wire:transport-record(status: st, curlcode: rc) |> app/tau_wire:transport-outcome()
| ok |> std/io:print.ln("{{ label:s }}: ok")
| transient r |> std/io:print.ln("{{ label:s }}: transient — {{ r:s }}")
| fatal f |> std/io:print.ln("{{ label:s }}: fatal — {{ f:s }}")

tor retry-step { n: string, reason: string }
retry-step = app/tau_wire:transport-retry(reason)
| wait |> std/io:print.ln("{{ n:s }}: wait")
| over m |> std/io:print.ln("{{ n:s }}: over — {{ m:s }}")

tor timeout-readback {}
timeout-readback = app/tau_wire:timeout-ms(): tms
    |> std/io:print.ln("timeout-ms reads back: {{ tms:d }}")

// The end-to-end half: a real POST through the real multi path against the
// never-responding local server. The finished arm reads result-code and
// status off the harvested response — exactly the send-raw arm's shape —
// and feeds the real classifier.
tor firewedged {}
firewedged = koru/curl:multi.new() |> koru/curl:multi.add.post(url: "http://127.0.0.1:8398/v1/chat/completions", body: "{}", headers: &.{ .{ .name = "Content-Type", .value = "application/json" } }, timeout_ms: 3000) |> koru/curl:multi.start()
| started p |> koru/curl:await(p)
    ! finished r |> koru/curl:result-code(resp: r): rc |> koru/curl:status(resp: r): st |> koru/curl:close(resp: r)
        |> std/io:print.ln("wedged-server harvest: curlcode {{ rc:d }} status {{ st:d }}")
        |> app/tau_wire:transport-record(status: st, curlcode: rc)
        |> app/tau_wire:transport-outcome()
        | ok |> std/io:print.ln("wedged-server outcome: ok")
        | transient reason |> std/io:print.ln("wedged-server outcome: transient — {{ reason:s }}")
        | fatal f |> std/io:print.ln("wedged-server outcome: fatal — {{ f:s }}")
    | done m |> koru/curl:multi.close(m)
| failed e |> std/io:print.ln("batch never started: {{ e.msg:s }}")

std/io:print.ln("PART-1-BEGIN")
|> timeout-readback()
|> check(st: 200, rc: 0, label: "clean200")
|> check(st: 0, rc: 28, label: "wedge-timeout")
|> check(st: 200, rc: 28, label: "midstream-timeout")
|> check(st: 0, rc: 7, label: "connect-refused-curl7")
|> check(st: 503, rc: 0, label: "http503")
|> check(st: 400, rc: 0, label: "http400")
// three consecutive timeouts, then the retry ladder: wait wait wait over,
// and the over must name the wedged server.
|> check(st: 0, rc: 28, label: "timeout-1")
|> retry-step(n: "retry1", reason: "request timed out — the server never completed the response (curl 28, status 0)")
|> check(st: 0, rc: 28, label: "timeout-2")
|> retry-step(n: "retry2", reason: "request timed out — the server never completed the response (curl 28, status 0)")
|> check(st: 0, rc: 28, label: "timeout-3")
|> retry-step(n: "retry3", reason: "request timed out — the server never completed the response (curl 28, status 0)")
|> check(st: 0, rc: 28, label: "timeout-4")
|> retry-step(n: "retry4", reason: "request timed out — the server never completed the response (curl 28, status 0)")
|> std/io:print.ln("PART-1-END")
|> std/io:print.ln("PART-2-BEGIN")
|> firewedged()
|> std/io:print.ln("PART-2-END")
