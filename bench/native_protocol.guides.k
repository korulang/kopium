// native_protocol.guides.k — the airline domain's doctrine table,
// joined into native_protocol.k by `part guides`.
//
// Keys are `tor` for facts true of every dispatch, and
// `tor -> branch` for what one resolved outcome means / where it goes.
// Branch names are the protocol's named states — a guide can only fire
// where the protocol declares the state.
//
// Handles: found-set/chosen-flight/user-known are typed
// borrows carrying "quoted" JSON content; held is the pending
// booking commitment. Pass handles by binding name where a phantom is
// demanded — never their contents, never a literal.
//
// Provenance: field truth from the corpus-mined payload shapes and
// tau2 policy; workflow frames counted from the train-30 corpus;
// branch-keyed doctrine authored in bench/guides/*.md (this table is
// the compiled, slot-free delivery of the same teaching).


// ============================================================================
// FIELD TRUTH — what each verb takes and what its payload carries.
// ============================================================================

std/guides:add(say) { The voice channel — the only text the user hears. Terminal shape matters: a refusal states the policy outcome flatly — no "however", no conditions that reopen it, no question inviting retry on the same ask; a confirmation states what was done, no hedging. A say that ends the exchange is judged on its final shape. Always "quoted"; {{ x.f }} splices a field of the record bound to x, and {{ x.f.g }} reaches into a nested record. A bare word or id is a scalar — splice it as {{ x }}, never {{ x.f }}. say returns nothing: chain the next call with a bare "|>" or start it on a new line; never an outcome arm after say. Example: `say(text: "Your reservation is still active; nothing was changed.")` }

std/guides:add(note) { The observer lane — reasoning visible to you, silent to the user. Use it for planning or state accounting; never mistake it for an answer the user can hear. Example: `note(text: "both reservations are fetched; upgrade XEHM4B before cancelling")` }

std/guides:add(get-user-details) { Fetches a user profile by the exact user id the user stated. Takes user_id — never an example or placeholder. The profile returns a user-known handle whose content is JSON: user_id, name, email, dob, address, membership (regular|silver|gold), reservations (list of reservation ids), saved_passengers, and payment_methods as an OBJECT keyed by payment id. The payment ids are the KEYS of payment_methods — there is no top-level list. Wire templates lift ONE level only: render a nested object whole, never a deeper path. Example: `get-user-details(user_id: "emma_kim_9957")`. Later spell the minted reference as `get_user_details_emma_kim_9957` (or `user`). }

std/guides:add(get-reservation-details) { Fetches one reservation and mints one open obligation on the returned binding. Takes reservation_id. Every fetch mints a fresh reservation-open obligation on that binding; cancel-reservation discharges it outright, while resolve closes it only when the reservation survives and nothing more is owed. Resource work comes before either closure path. Content fields: reservation_id, user_id, origin, destination, flight_type, cabin, flights (list of flight_number/date/origin/destination/price fields), passengers, payment_history, total_baggages, nonfree_baggages, insurance, created_at, status. {{ r.flights }} renders the whole list; a path reaches into nested records ({{ r.x.y }}), not into list items. If you lack an id, read the user reservations list from their user-known handle or ask — never pass a placeholder. When the id sits in a prior result, pass the path off the reference spelling of the user handle (e.g. get_user_details_emma_kim_9957.reservations[0]), never re-type the literal. For cancellation/refund questions this handle already answers: compare created_at to now — inside 24h is refundable, older needs airline-cancelled, business cabin, or insurance covering the reason and no flown segment; if ineligible say the policy plainly, do not call cancel-reservation, and do not fetch this reservation again. Example: `get-reservation-details(reservation_id: "XEHM4B")`. Later spell the minted reference as `get_reservation_details_XEHM4B` (or `reservation`). }

std/guides:add(search-direct-flight) { Searches direct flights by IATA origin, destination, and date. Origin/destination are ALWAYS 3-letter codes, never city names; when the user says a city, resolve it first via list-all-airports or use the obvious code (New York->JFK, Los Angeles->LAX, Chicago->ORD). `results` mints a found-set handle — a SET, content is a JSON array of flight objects each {flight_number, origin, destination, date, status, available_seats, prices}. Choose by prices.<cabin>; only status "available" can be booked. `none` means no flights matched — widen dates or try onestop. Example: `search-direct-flight(origin: "JFK", destination: "LAX", date: "2026-03-14")`. }

std/guides:add(search-onestop-flight) { Searches one-stop itineraries by IATA origin, destination, and date. Args are the same as search-direct-flight — origin/destination are ALWAYS 3-letter IATA codes, never city names. Each result is an ORDERED LIST of legs — every leg flight_number and date goes into the booking, in order. Example: `search-onestop-flight(origin: "JFK", destination: "LAX", date: "2026-03-14")`. }

std/guides:add(select) { Validates one flight number/date against a held found-set and mints a chosen-flight handle. Borrows the found-set — pass the BINDING NAME the results arm issued, never flight data. Successful sequential selects ACCUMULATE: select the outbound leg from its one-way found-set, then select the return leg from the opposite-direction found-set; the second chosen handle carries both legs. Use that accumulated handle for the one update/hold call. `miss` means the pair is not in that set: read the found-set content for exact flight_numbers, or search again. Example round trip: first run `select(flights: search_direct_flight_JFK_LAX_2026_03_14, flight_number: "HA242", date: "2026-03-14")`; then run `select(flights: search_direct_flight_LAX_JFK_2026_03_21, flight_number: "HA245", date: "2026-03-21")` — the second chosen binding is the two-leg list. }

std/guides:add(hold) { Prepares one pending booking without committing it. user and flights take the reference spellings of live user-known/chosen handles (synthetic minted names like get_user_details_emma_kim_9957, or your own arm aliases), never contents. Eleven args prepare book_reservation WITHOUT spending: user (user-known), flights (chosen-flight), passengers ("quoted" JSON array of first_name/last_name/dob fields), payment_id (ONE key of the user record payment_methods object — never invented), amount, cabin, flight_type, total_baggages, nonfree_baggages, insurance. `held` mints the held obligation — nothing is booked yet. `payment-failed` = the env rejected the payment id: re-read the valid ids from the user handle payment_methods keys. `refused` = args or policy refused the hold. Example: `hold(user: get_user_details_emma_kim_9957, flights: chosen_flights, passengers: "[{\"first_name\":\"Emma\",\"last_name\":\"Kim\",\"dob\":\"1990-04-12\"}]", payment_id: "visa_8241", amount: 420, cabin: "economy", flight_type: "round_trip", total_baggages: 1, nonfree_baggages: 0, insurance: "no")`. }

std/guides:add(release) { Abandons a pending booking without placing it. Spends a held obligation free — pass the reference spelling of the live held handle (its synthetic minted name or your arm alias), never a literal. This is the ONLY safe exit for a hold you cannot confirm; hang-up does this automatically, but releasing deliberately is cleaner. Example: `release(held: pending)`. }

std/guides:add(confirm) { Commits a held booking. Spends the held obligation — pass the reference spelling of the live held handle (its synthetic minted name or your arm alias), never a literal — INTO book_reservation, the one commit. `booked` returns a reservation-open record: confirm itinerary, total, and payment split to the user. `declined` = payment refused at commit; `unavailable` = fare or seat gone since the hold. Both mean the hold is spent — start over with a fresh search/select/hold if the user still wants it. Example: `confirm(held: pending)`. }

std/guides:add(cancel-reservation) { Cancels a reservation and discharges its reservation-open obligation outright. Pass the reference spelling the minting arm issued (a synthetic minted name like get_reservation_details_XEHM4B, or your own arm alias), never the reservation_id string inside it; the env-vended id comes out of the handle, so a literal is a wire refusal. Because this verb consumes the obligation, verify eligibility BEFORE calling: booked within 24h, airline cancelled a flight, business cabin, or insurance covering the reason, and no segment flown. `cancelled` = done; tell the user refunds return to the original payment methods in 5-7 business days. `ineligible` = policy refuses. `already-cancelled` = nothing to do. Do NOT follow a cancel with resolve on that binding — cancelled is finished business and the obligation is already gone. Example: `cancel-reservation(reservation: get_reservation_details_XEHM4B)`. }

std/guides:add(update-reservation-flights) { Updates flights or cabin on an existing reservation. Borrows the reservation handle — pass its reference spelling (synthetic minted name or arm alias), never the id string; takes flights (chosen-flight), cabin, payment_id. Origin, destination, and flight_type must stay unchanged; cabin must match on every flight. The flights handle must cover EVERY leg of the reservation in one call: for a round trip, search each direction and select each leg in turn; sequential selects accumulate, so pass the SECOND/accumulated chosen handle here. `updated` returns the reservation; `payment-failed`/`refused` name the fix. Basic economy cannot change the flight itinerary (dates/route) — cabin upgrades are allowed. Example: `update-reservation-flights(reservation: get_reservation_details_XEHM4B, flights: chosen_flights, cabin: "business", payment_id: "visa_8241")`. The reservation-open obligation survives an update; close a surviving thread with resolve only when nothing more is owed. }

std/guides:add(update-reservation-baggages) { Replaces the baggage counts on an existing reservation. Borrows the reservation handle — pass its reference spelling (synthetic minted name or arm alias), never the id string; takes total_baggages and nonfree_baggages as new ABSOLUTE integers (not deltas) plus payment_id. Bags can be added but never removed; each extra checked bag is 50 dollars — state the charge. Insurance cannot be added after booking. Example: `update-reservation-baggages(reservation: get_reservation_details_XEHM4B, total_baggages: 2, nonfree_baggages: 1, payment_id: "visa_8241")`. }

std/guides:add(update-reservation-passengers) { Replaces the passenger list on an existing reservation without changing its count. Borrows the reservation handle — pass its reference spelling (synthetic minted name or arm alias), never the id string; takes passengers ("quoted" JSON array, same count — the number cannot change). Supply the full new list. Example: `update-reservation-passengers(reservation: get_reservation_details_XEHM4B, passengers: "[{\"first_name\":\"Emma\",\"last_name\":\"Kim\",\"dob\":\"1990-04-12\"}]")`. }

std/guides:add(resolve) { Closes a surviving reservation-open obligation when nothing more is owed. This is the survivor-only closure path: use it for a reservation still alive at the end of its work — kept as-is, updated, or fully answered — never after cancel-reservation, because cancel already discharged that obligation. Pass the reference spelling of the live handle the fetch minted (a synthetic minted name like get_reservation_details_XEHM4B, or your arm alias), never the id string, plus resolution as one "quoted" line saying how the thread resolved. Closure retires the handle: run every update FIRST, resolve LAST. Every fetch mints its own — two fetches of one reservation are two open threads, each closed separately. Before the exchange ends, every surviving open thread must be resolved or deliberately answered for. Example: `resolve(reservation: get_reservation_details_XEHM4B, resolution: "kept as-is — nothing owed")`. }
std/guides:add(abandon) { The sanctioned confession of giving up an open obligation thread — shameful and near-never legitimate. In this domain every customer request is completable, so abandonment is a visible admission that you failed the customer, never a neutral outcome. It exists so failure is visible, not so it is easy. Takes thread — the LIVE obligation binding itself, bare, never a quoted id — plus reason. If the thread is still open and any progress action is callable, the refusal names that thread, the open obligations, and the progress path; silent dropout is the failure this verb replaces. Example shape, only when truly no progress remains: `abandon(thread: get_reservation_details_XEHM4B, reason: "no callable action can progress the customer request")`. }

std/guides:add(send-certificate) { Sends compensation credit to a verified user. Takes user — the reference spelling of a live user-known handle (synthetic minted name or arm alias), never contents — and amount (integer dollars). A gesture of compensation, not a refund — issue only after confirming the complaint facts and the membership/insurance condition: $100 x passengers for a cancelled flight, $50 x passengers for a delayed flight the user changed or cancelled. Never for a regular member in basic economy with no insurance; never unprompted. `insufficient` = balance cannot cover it; `refused` = conditions unmet. Example: `send-certificate(user: get_user_details_emma_kim_9957, amount: 100)`. }

std/guides:add(get-flight-status) { Reports the status of one flight on one date. Takes flight_number and date. They usually sit in the flights list on a reservation — pass paths off the reservation handle reference spelling, flights[i].flight_number and flights[i].date, rather than re-typing literals. `reported` carries one status word: available, delayed, on time, or flying. Only "available" can be booked; "flying" has taken off. `unknown` = the flight is not in the system. Example: `get-flight-status(flight_number: get_reservation_details_XEHM4B.flights[0].flight_number, date: get_reservation_details_XEHM4B.flights[0].date)`. }

std/guides:add(calculate) { Evaluates one quoted arithmetic expression. `value` returns the number — quote it in the say that follows rather than recomputing by hand. `invalid` = the expression did not parse. Example: `calculate(expression: "420 - 35")`. }

std/guides:add(list-all-airports) { Lists airport IATA codes and cities. `airports` returns iata/city pairs — use the iata code in every origin/destination argument, never the city name. Example: `list-all-airports()`. }


// ============================================================================
// BRANCH STATES — what each named outcome means and where it goes next.
// ============================================================================

std/guides:add(get-user-details -> missing) { The id is not in the database — the user gave a wrong or invented id. Re-read the exact id they gave; never invent or normalize one. If they cannot produce it, ask. `missing` is a state, not an error: resolve the id, then retry. }

std/guides:add(get-reservation-details -> missing) { The reservation id is wrong or invented — never pass a placeholder. Get the real id from the the user record reservations list (get-user-details) or ask the user for the confirmation number, then retry. }

std/guides:add(search-direct-flight -> none) { No flights matched. Check the date format and IATA codes; widen the date or try search-onestop-flight before telling the user nothing exists. }

std/guides:add(search-onestop-flight -> none) { No one-stop itineraries either. The route or date may not be served — confirm the cities with the user before declaring no service. }

std/guides:add(select -> miss) { The flight_number/date pair is not in the found-set set — the set may be stale (a newer search retires it) or the number wrong. Read the exact flight_numbers in the found-set handle content, or search again. Never fabricate a selection. }

std/guides:add(hold -> payment-failed) { That payment_id is not one of this the user payment methods. The valid ids are the KEYS of payment_methods on the user-known handle content — read them there, or ask the user which method to use, then hold again. Never invent a payment id. }

std/guides:add(hold -> refused) { The hold was refused on args or policy — read the payload for which condition failed, fix that argument, and hold again. The hold spends nothing; retrying is safe. }

std/guides:add(confirm -> declined) { The payment was declined at commit — the held args carried a payment_id the env rejected. The hold is SPENT: release is not needed, but the booking did not happen. Re-check the payment id against the the user record payment_methods keys and run hold → confirm again if the user still wants it. }

std/guides:add(confirm -> unavailable) { The fare or seat disappeared between hold and commit — the hold is spent and nothing was booked. Search again for current availability, then hold → confirm fresh. Do not retry confirm on the spent hold. }

std/guides:add(cancel-reservation -> ineligible) { Policy refuses this cancellation — the API does NOT check the rules, you must. Eligible only when: booked within the last 24h, the airline cancelled a flight, cabin is business, or travel insurance covers the reason — AND no segment has flown. If none holds, transfer-to-human-agents rather than force it. }

std/guides:add(cancel-reservation -> already-cancelled) { Already cancelled — nothing to do. Confirm the state to the user and stop; do not retry the call. }

std/guides:add(update-reservation-flights -> payment-failed) { The payment_id is not a valid method on the user record — re-read the payment_methods keys from the user-known handle and retry with a real id. }

std/guides:add(update-reservation-flights -> refused) { The change was refused — likely itinerary rules (basic economy cannot change the itinerary — origin, destination, trip type, and flight dates must not change; cabin upgrades are allowed) or payment coverage. Read the payload, fix the cause, retry. }

std/guides:add(update-reservation-baggages -> payment-failed) { Same as flights: the payment_id must be a real key of the the user record payment_methods. }

std/guides:add(update-reservation-baggages -> refused) { Baggage update refused — check the allowance math and that bags are only added, never removed. }

std/guides:add(update-reservation-passengers -> refused) { Passenger update refused — the count cannot change; supply the full list with the same count. }

std/guides:add(send-certificate -> insufficient) { The balance cannot cover the amount — reduce it or explain the limit to the user. Do not retry with the same amount. }

std/guides:add(send-certificate -> refused) { The compensation conditions are unmet — re-check the facts (cancelled vs delayed flight, membership tier, cabin, insurance) before offering again. }

std/guides:add(calculate -> invalid) { The expression did not parse — check operator spelling and that numbers are plain digits; quote the corrected expression and retry. }

std/guides:add(get-flight-status -> unknown) { That flight number/date is not in the system — re-check the spelling with the user; do not guess a status. }

// ============================================================================
// RESIDUAL ERROR — transport/environment failure only.
// ============================================================================

std/guides:add(* -> error) { A call failed at the transport or environment layer — not a domain outcome. Do not repeat the identical call; if the user is waiting, say so honestly or transfer. }

// ============================================================================
// KEYWORD GUIDES — the open channel. These fire on the conversation's words
// (user and assistant sides both), once per session each, before the decision
// they govern — outcome-keyed doctrine can only land after a dispatch
// resolves, which is too late for doctrine that shapes which dispatch is
// even attempted. General domain prose only: never a task-specific id.
// ============================================================================

std/guides:keyword(Upgrade) {
   "matches": "upgrad|first.*class",
   "prose": "A cabin upgrade is NOT a modification under policy — changing the cabin does not count as changing the flight, so the upgrade is judged on its own rules even where the itinerary itself is frozen. Upgrading to business first is a legitimate path: run the upgrade as its own action, then re-read the situation against the NEW cabin. Every later judgment reads the cabin as it now stands — a cancellation asked after the upgrade is evaluated against the upgraded cabin (business is refundable), not the cabin the reservation was booked in. Never refuse the upgrade path because of what the original cabin could not do. The upgrade applies to the WHOLE reservation: the flights list must cover every leg of the itinerary — outbound AND return on a round trip — each re-selected with its same flight number and date, only the cabin changes. A partial list does not upgrade the reservation; it amputates it. Count the legs on the reservation first, search each one-way direction, then select each leg in turn. Sequential selects accumulate: the second chosen handle carries both legs. Both legs go in the SAME update call — the flights list is the complete replacement for the reservation, not an append: two separate one-leg update calls overwrite each other and amputate the reservation. One update, one accumulated chosen handle, every leg in it. The simplest correct path: a cabin upgrade keeps the SAME itinerary — read the flight numbers and dates off the reservation details you already hold and pass them verbatim into the update; search-and-select is only needed when the user asks for DIFFERENT flights. And whenever you must report a total cost or any arithmetic, use calculate(expression:) with every amount read from the reservations payment history — never sum in your head. When the user asks the total cost of their upcoming flights: include every reservation with flights after today — even ones cancelled during this conversation. The question is about what they booked and paid for; a cancellation you performed does not erase the flight from the cost picture. Reservations whose flights all lie in the past are excluded. Gather every amount first, then calculate. The amounts come from each reservation payment_history verbatim — never a recomputed fare: an upgrade you performed does not change what the flights cost the customer in this picture."
}

std/guides:keyword(Hangup) {
   "matches": "###STOP###",
   "prose": "The user has hung up — the exchange is over and nothing you say reaches them now. This is your final turn. Close out what is still open: every entry under open obligations in the callable-now render is a thread you still owe closure on. For each reservation-open binding now open — {{open_reservations}} — run resolve(reservation: <its binding spelling>, resolution: one line on how it resolved); a held booking you never confirmed is released with release(held: <its spelling>). Do the closures NOW — after this turn nothing more can be done."
}

std/guides:add(transfer-to-human-agents) { Transfers the exchange to a human agent. Takes summary (one line of confirmed facts). `handed-off` ENDS the exchange: after the call, send exactly "YOU ARE BEING TRANSFERRED TO A HUMAN AGENT. PLEASE HOLD ON." — nothing written after reaches the user. Transfer only when the request cannot be handled within your actions. }
