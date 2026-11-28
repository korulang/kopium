// PROBE — outcome-arm enforcement, both directions of wrongness.
// read(path:) issues `ok | missing | too-large`. Pin what the bridge says
// when a non-ok branch fires UNARMED, when a real branch is armed beside a
// dead one, and when a dead arm's binding is later referenced.
import std/bridge
import std/io
import app/notes

tor holdrun { br: *std/bridge:Bridge<session>, source: string, tag: string }
holdrun = std/bridge:run(br, source)
| result r |> std/io:print.ln("[{{ tag:s }}] result")
| partial p |> std/io:print.ln("[{{ tag:s }}] partial\n{{ p.report:s }}")
| unhandled-branch ub |> std/io:print.ln("[{{ tag:s }}] unhandled {{ ub.branch:s }}")
| parse-error e |> std/io:print.ln("[{{ tag:s }}] parse-error {{ e.message:s }}")
| validation-error v |> std/io:print.ln("[{{ tag:s }}] validation-error {{ v:s }}")
| event-denied d |> std/io:print.ln("[{{ tag:s }}] event-denied {{ d:s }}")
| dispatch-error e |> std/io:print.ln("[{{ tag:s }}] dispatch-error {{ e.message:s }}")
| exhausted e |> std/io:print.ln("[{{ tag:s }}] exhausted")
| residue r2 |> std/io:print.ln("[{{ tag:s }}] residue")
| shape-error s |> std/io:print.ln("[{{ tag:s }}] shape-error")
| scope-not-found s |> std/io:print.ln("[{{ tag:s }}] scope-not-found")
| defined d2 |> std/io:print.ln("[{{ tag:s }}] defined")

[with]std/bridge:create(id: "unarmed", scope: "notes", world: "scope-world"): br
|> std/io:print.ln("--- missing fires unarmed: only ok is armed ---")
|> holdrun(br, source: "read(path: \"no-such-file.txt\") | ok r |>\nsay(text: \"got {{ r }}\")", tag: "unarmed-miss")
|> std/io:print.ln("--- missing fires while only a dead invented arm is written ---")
|> holdrun(br, source: "read(path: \"no-such-file.txt\") | banana b |>\nsay(text: \"{{ b }}\")", tag: "dead-arm-miss")
|> std/io:print.ln("--- missing armed correctly: m binds the payload ---")
|> holdrun(br, source: "read(path: \"no-such-file.txt\") | missing m |>\nsay(text: \"missed {{ m }}\")", tag: "armed-miss")
|> std/io:print.ln("--- ok armed + invented arm beside it; invented name referenced later ---")
|> holdrun(br, source: "read(path: \"no-such-file.txt\") | ok r | nope n |>\nsay(text: \"{{ n }}\")", tag: "dead-extra")
|> std/bridge:close(br)
|> std/io:print.ln("[closed]")
