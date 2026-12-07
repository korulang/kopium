// probe_wirefix2.k — zero-spend probe of the transport-retry classification.
// No network: drives transport-record/outcome/retry directly. The retry
// sequence pays the real backoff (2s+5s+10s) and must end in `over` on the
// fourth consecutive failure; stderr carries the `[wire] transport retry`
// lines.
import std/io
import app/tau_wire

tor check { st: i32, label: string }
check = app/tau_wire:transport-record(status: st, curlcode: 0) |> app/tau_wire:transport-outcome()
| ok |> std/io:print.ln("{{ label:s }}: ok")
| transient r |> std/io:print.ln("{{ label:s }}: transient — {{ r:s }}")
| fatal f |> std/io:print.ln("{{ label:s }}: fatal — {{ f:s }}")

tor retry-step { n: string }
retry-step = app/tau_wire:transport-retry(reason: "HTTP 503")
| wait |> std/io:print.ln("{{ n:s }}: wait")
| over m |> std/io:print.ln("{{ n:s }}: over — {{ m:s }}")

check(st: 200, label: "http200")
|> check(st: 503, label: "http503")
|> check(st: 429, label: "http429")
|> check(st: 502, label: "http502")
|> check(st: 400, label: "http400")
|> check(st: 404, label: "http404")
|> check(st: 0, label: "status0")
// ok resets the streak — then four consecutive failures: wait, wait, wait, over.
|> check(st: 200, label: "reset")
|> retry-step(n: "retry1")
|> retry-step(n: "retry2")
|> retry-step(n: "retry3")
|> retry-step(n: "retry4")
