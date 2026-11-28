// PROBE — arm bindings scope to the rest of the turn, not the next call.
// `| ok n |>` on item 1 must resolve on item 5 — in `{{ }}` interpolation,
// in bare-arg position, and inside a chained continuation — while the same
// name on the NEXT turn is correctly unbound, and a name bound on a sibling
// arm's subtree stays invisible beside it.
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

[with]std/bridge:create(id: "turn-scope", scope: "notes", world: "scope-world"): br
|> std/io:print.ln("--- turn1: h bound item 1, used items 2+5; t bound item 3, used items 4+5 ---")
|> holdrun(br, source: "open(path: \"scope-a.txt\") | ok h |>\nappend(handle: h, text: \"first\")\nread(path: \"scope-a.txt\") | ok t |>\nsay(text: \"t says {{ t }}\")\nappend(handle: h, text: t)\nclose(handle: h)", tag: "turn1")
|> std/io:print.ln("--- turn2: h and t are dead — this turn's tree is new ---")
|> holdrun(br, source: "say(text: \"{{ t }}\")", tag: "turn2-interp")
|> holdrun(br, source: "open(path: \"scope-b.txt\")\n    | ok h2 |> append(handle: h, text: \"x\")", tag: "turn2-bare")
|> std/io:print.ln("--- sibling: m bound on the missing arm's subtree is invisible beside ok ---")
|> holdrun(br, source: "read(path: \"scope-a.txt\")\n    | ok o |> say(text: m)\n    | missing m |> say(text: \"never\")", tag: "sibling")
|> std/bridge:close(br)
|> std/io:print.ln("[closed]")
