// probe_obligations.k — zero-spend custody probe for the reservation-open
// state machine: fetch leaves an obligation; cancel discharges it; resolve
// discharges a survivor; an untouched fetch stays open. Input is only the
// tau-wire result lines the synchronous callIO protocol expects.

import std/io
import std/bridge
import std/interpreter
import std/guides
import app/native_protocol
import app/tau_wire
import koru/yyjson

tor run-src { br: *std/bridge:Bridge<session>, src: string<*> }
run-src = std/bridge:run(br, source: src)
| result r |> std/interpreter:value.stringify(r.value): v
    |> std/io:print.ln("RUN VALUE {{ v:s }}")
| error e |> std/io:print.ln("RUN FAIL-ERROR {{ e.kind:s }} {{ e.message:s }}")
| defined d |> std/io:print.ln("RUN FAIL-DEFINED {{ d:s }}")
| partial p |> std/io:print.ln("RUN FAIL-PARTIAL {{ p.report:s }}")
| unhandled-branch ub |> std/io:print.ln("RUN FAIL-UNHANDLED {{ ub.branch:s }} {{ ub.payload:s }}")
| residue r |> std/io:print.ln("RUN FAIL-RESIDUE {{ r.report:s }}")

tor show { br: *std/bridge:Bridge<session>, label: string }
show = std/bridge:affordances(br)
| ok v |> std/io:print.ln("=== {{ label:s }} ===\n{{ v:s }}")
| not-found s |> std/io:print.ln("AFFORDANCES MISSING {{ s:s }}")

tor template-probe {}
template-probe = app/tau_wire:open-reservation-spellings(): orn
    |> app/tau_wire:held-booking-spellings(): hb
    |> std/guides:interpolate(text: "open=[{{open_reservations}}] held=[{{ held_bookings }}]", open_reservations: orn, held_bookings: hb): rendered
    |> std/io:print.ln("TEMPLATE {{ rendered:s }}")

koru/yyjson:parse(text: "{}")
| ok probe_doc |> koru/yyjson:close(doc: probe_doc)
| err _ |> _

[with]std/bridge:create(id: "probe-obligations", scope: "airline-native", introspection: true): br
|> app/tau_wire:guide-bridge(br)
|> run-src(br, src: "get-reservation-details(reservation_id: \"XEHM4B\")")
|> show(br, label: "after fetch XEHM4B — expect open")
|> template-probe()
|> run-src(br, src: "cancel-reservation(reservation: get_reservation_details_XEHM4B)")
|> show(br, label: "after cancel XEHM4B — expect gone")
|> run-src(br, src: "get-reservation-details(reservation_id: \"59XX6W\")")
|> show(br, label: "after fetch 59XX6W — expect open")
|> run-src(br, src: "resolve(reservation: get_reservation_details_59XX6W, resolution: \"kept as-is — nothing owed\")")
|> show(br, label: "after resolve 59XX6W — expect gone")
|> run-src(br, src: "get-reservation-details(reservation_id: \"ABC123\")")
|> show(br, label: "after fetch ABC123 only — expect still open")
