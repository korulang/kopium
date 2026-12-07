// probe_wirefix.k — zero-spend verification of the wire fixes. No model, no
// network: reads a fixture of ill-formed UTF-8 bytes, runs it through the
// sanitize-utf8 tor (part a), then through the REAL request-body path —
// headless/wire:msg into a transcript String, then app/tau_wire:body —
// exactly the serialization a live ask performs (part b). stdout is the
// evidence; python compares bytes.
import std/io
import std/string
import app/tau_wire
import headless/wire

std/io:read-file(path: "probe-sanitize-input.bin")
| ok raw |> app/tau_wire:sanitize-utf8(text: raw): clean
    |> std/io:print.ln("PART-A-BEGIN")
    |> std/io:print.ln("{{ clean:s }}")
    |> std/io:print.ln("PART-A-END")
    |> headless/wire:msg(role: "assistant", content: raw): m
    |> std/string:from-page(text: "")
    | ok sv |> std/string:take(s: sv): h
        |> std/string:append(s: h, text: m)
        | ok |> app/tau_wire:body(model: "probe-model", max_tokens: 800, temperature: "0", syshead: "SYSHEAD", history: h): req
            |> std/io:print.ln("PART-B-BEGIN")
            |> std/io:print.ln("{{ req:s }}")
            |> std/io:print.ln("PART-B-END")
            |> std/io:free(content: raw)
        | err e |> std/io:eprint.ln("append failed: {{ e:s }}")
    | err e2 |> std/io:eprint.ln("string alloc failed: {{ e2:s }}")
| not-found |> std/io:eprint.ln("fixture missing")
| failed f |> std/io:eprint.ln("read failed: {{ f:s }}")
