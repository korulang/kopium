// probe_select_abandon.k — zero-spend probe for select accumulation,
// update marshal shape, callable-surface abandon prose, and abandon teeth.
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
| error e |> std/io:print.ln("RUN ERROR {{ e.kind:s }} {{ e.message:s }}")
| defined d |> std/io:print.ln("RUN DEFINED {{ d:s }}")
| partial p |> std/io:print.ln("RUN PARTIAL {{ p.report:s }}")
| unhandled-branch ub |> std/io:print.ln("RUN UNHANDLED {{ ub.branch:s }} {{ ub.payload:s }}")
| residue r |> std/io:print.ln("RUN RESIDUE {{ r.report:s }}")

tor show { br: *std/bridge:Bridge<session>, label: string }
show = std/bridge:affordances(br)
| ok v |> std/io:print.ln("=== {{ label:s }} ===\n{{ v:s }}")
| not-found s |> std/io:print.ln("AFFORDANCES MISSING {{ s:s }}")

tor template-probe {}
template-probe = std/guides:interpolate(text: "probe", open_reservations: "none", held_bookings: "none"): rendered
    |> std/io:print.ln("TEMPLATE {{ rendered:s }}")

koru/yyjson:parse(text: "{}")
| ok probe_doc |> koru/yyjson:close(doc: probe_doc)
| err _ |> _

[with]std/bridge:create(id: "probe-select-abandon", scope: "airline-native", introspection: true): br
|> app/tau_wire:guide-bridge(br)
|> template-probe()
|> run-src(br, src: "get-reservation-details(reservation_id: \"XEHM4B\")")
|> run-src(br, src: "search-direct-flight(origin: \"JFK\", destination: \"LAX\", date: \"2026-03-14\")")
|> run-src(br, src: "search-direct-flight(origin: \"LAX\", destination: \"JFK\", date: \"2026-03-21\")")
|> run-src(br, src: "select(flights: search_direct_flight_JFK, flight_number: \"HA242\", date: \"2026-03-14\")\n    | chosen outbound_choice when true |> select(flights: search_direct_flight_LAX, flight_number: \"HA245\", date: \"2026-03-21\")\n    | chosen chosen_flights |> update-reservation-flights(reservation: get_reservation_details_XEHM4B, flights: chosen_flights, cabin: \"business\", payment_id: \"visa_8241\")")
|> run-src(br, src: "update-reservation-flights(reservation: get_reservation_details_XEHM4B, flights: select_____flight_number_____HA245_____o, cabin: \"business\", payment_id: \"visa_8241\")")
|> run-src(br, src: "vocabulary()")
|> run-src(br, src: "abandon(thread: get_reservation_details_XEHM4B, reason: \"probe refusal\")")
|> show(br, label: "final affordances")
