// stress-distinct.k — the HONEST possession claim: held vs forged, at volume.
//
// The claim possession must PROVE is the DISTINCTION, shown in the same
// session at the same time where the pool demonstrably holds its real
// handles:
//   - close(handle: "<actually held>")     -> ACCEPTED, proc runs
//   - close(handle: "<forged>")            -> REFUSED before the proc runs
// "Refuse everything" is not possession (an empty pool refuses by default);
// distinguishing is. This version holds TWO real handles concurrently and
// forges a third, so the concurrency of the claim is under test too:
//
//   0. open(path_a), open(path_b)   -> mint TWO real opaque handles
//   1. loop N: close(forged_N)      -> MUST refuse possession (never minted;
//      bare names nothing in the session env resolves)
//   2. close(<real a>), close(<real b>) -> BOTH MUST accept: pool holds them
// If any forged accept, or either real close refuses, possession is broken.
// The real handles are READ from the pool — the only legal way to know an
// opaque handle (Lars ruling 2026-09-07/08). Since the issuance-identity
// migration (koru b323b35d9) custody resolves arg text through the session
// env to a ref_id: handles pass as binding NAMES, unquoted — quoted id
// strings are dead by construction. The pool's reference_name IS that name.
//
// Uses the bridge's OWN pool (br.pool — exactly what std/bridge:run guards
// against). The loop lives in a |zig proc body (the dialect's loop
// construct), mirroring std/runtime:run|zig's exact dispatch fields.
//
//      koruc stress-distinct.k && ./a.out 900
//
// Exit contract: exit 0 = possession held (all forged refused, reals
// accepted); exit 1 = possession broken. Nothing parses stdout; the
// process itself is the verdict.

import std/bridge
import std/io
import app/notes

// ============================================================================
// THE BOTH-ARMS HAMMER — over the bridge's real pool
// ============================================================================

tor hammer { br: *std/bridge:Bridge<session>, n: u32 }

proc hammer|zig {
    const rt = @import("root").koru_std.koru_runtime;
    const interp = @import("root").koru_std.koru_interpreter;
    const std = @import("std");
    const scope_name = "notes";

    const scope_result = rt.get_scope_event.handler(.{ .name = scope_name });
    const scope = switch (scope_result) { .scope => |s| s, .not_found => @panic("stress: scope 'notes' not registered") };

    // The bridge's own pool — exactly what std/bridge:run dispatches against.
    const pool: *interp.HandlePool = &br.pool;
    // Custody resolves arg text through session-env bindings (issuance-
    // identity migration): the bridge session's own env + rN binder is the
    // real path — raw run_event calls must wire it explicitly or every
    // result binds nowhere and even real handles read as forged.
    const bind_fn: ?interp.SessionBindFn = interp.sessionBindAdapter;

    // N from argv[1], default is the passed n (900 in the driver).
    var count: u32 = n;
    const alloc = std.heap.page_allocator;
    if (std.process.argsAlloc(alloc)) |args| {
        defer std.process.argsFree(alloc, args);
        if (args.len > 1) {
            count = std.fmt.parseInt(u32, args[1], 10) catch count;
        }
    } else |_| {}

    // ---- ARM 0: open TWO real notes into the session -----------------------
    // Real handles minted: note_0 (slot 0), note_1 (slot 1). Both must be
    // held by br.pool afterwards.
    var src0a: [256]u8 = undefined;
    const s0a = std.fmt.bufPrint(&src0a, "open(path: \"/tmp/kopium_2hold_a.txt\")", .{}) catch unreachable;
    _ = interp.run_event.handler(.{
        .source = s0a, .dispatcher = scope.dispatcher, .cost_fn = scope.cost_fn,
        .creates_obligations_fn = scope.creates_obligations_fn, .discharges_obligations_fn = scope.discharges_obligations_fn,
        .discharge_event_fn = scope.discharge_event_fn, .creates_spec_fn = scope.creates_spec_fn, .discharges_spec_fn = scope.discharges_spec_fn,
        .budget = null, .handle_pool = pool, .fail_fast = true, .scope_name = scope_name,
        .auto_discharge = false, .defined = null,
        .session_env = br.session_env, .session_bind_fn = bind_fn,
        .session_bind_env = br.session_env, .session_bind_counter = &br.bound_count,
    });
    var src0b: [256]u8 = undefined;
    const s0b = std.fmt.bufPrint(&src0b, "open(path: \"/tmp/kopium_2hold_b.txt\")", .{}) catch unreachable;
    _ = interp.run_event.handler(.{
        .source = s0b, .dispatcher = scope.dispatcher, .cost_fn = scope.cost_fn,
        .creates_obligations_fn = scope.creates_obligations_fn, .discharges_obligations_fn = scope.discharges_obligations_fn,
        .discharge_event_fn = scope.discharge_event_fn, .creates_spec_fn = scope.creates_spec_fn, .discharges_spec_fn = scope.discharges_spec_fn,
        .budget = null, .handle_pool = pool, .fail_fast = true, .scope_name = scope_name,
        .auto_discharge = false, .defined = null,
        .session_env = br.session_env, .session_bind_fn = bind_fn,
        .session_bind_env = br.session_env, .session_bind_counter = &br.bound_count,
    });

    // The two real handles, READ from the pool — the only legal way to know
    // an opaque handle. Nothing is predictable; possession is observation.
    var held_names: [2][]const u8 = undefined;
    var held_count: usize = 0;
    for (pool.handles.items) |hh| {
        if (hh.discharged or held_count >= 2) continue;
        // The usable spelling is the session-env binding name, not the
        // handle_id — find the env entry carrying this handle's ref_id.
        var name: ?[]const u8 = null;
        var bit = br.session_env.bindings.iterator();
        while (bit.next()) |e| {
            if (hh.ref_id != 0 and e.value_ptr.ref_id == hh.ref_id) {
                name = e.key_ptr.*;
                break;
            }
        }
        held_names[held_count] = name orelse @panic("stress: live handle has no session binding");
        held_count += 1;
    }
    if (held_count != 2) @panic("stress: expected 2 live handles after ARM 0");

    // ---- ARM 1: N forged closes, while both real handles are held ----------
    var forged_refused: u32 = 0;
    var i: u32 = 0;
    while (i < count) : (i += 1) {
        // A fabricated binding name — no session-env entry resolves it, so
        // custody must refuse before the proc runs. `forged_N` can never
        // collide with the `open_*` names the mints auto-bind.
        var src2: [256]u8 = undefined;
        const s2 = std.fmt.bufPrint(&src2, "close(handle: forged_{d})", .{i}) catch unreachable;
        const r2 = interp.run_event.handler(.{
            .source = s2, .dispatcher = scope.dispatcher, .cost_fn = scope.cost_fn,
            .creates_obligations_fn = scope.creates_obligations_fn, .discharges_obligations_fn = scope.discharges_obligations_fn,
            .discharge_event_fn = scope.discharge_event_fn, .creates_spec_fn = scope.creates_spec_fn, .discharges_spec_fn = scope.discharges_spec_fn,
            .budget = null, .handle_pool = pool, .fail_fast = true, .scope_name = scope_name,
            .auto_discharge = false, .defined = null,
        .session_env = br.session_env, .session_bind_fn = bind_fn,
        .session_bind_env = br.session_env, .session_bind_counter = &br.bound_count,
        });
        switch (r2) {
            .dispatch_error => |e| {
                if (std.mem.indexOf(u8, e.message, "names nothing the session holds") != null) forged_refused += 1;
            },
            // An unbound bare name dies even earlier — flow validation
            // refuses it before custody is consulted. Still a pre-proc
            // refusal: the forged close never ran.
            .validation_error => forged_refused += 1,
            else => {},
        }
    }

    // ---- ARM 2: BOTH real handles must ACCEPT (pool holds them, procs run).
    var src3a: [256]u8 = undefined;
    const s3a = std.fmt.bufPrint(&src3a, "close(handle: {s})", .{held_names[0]}) catch unreachable;
    const r3a = interp.run_event.handler(.{
        .source = s3a, .dispatcher = scope.dispatcher, .cost_fn = scope.cost_fn,
        .creates_obligations_fn = scope.creates_obligations_fn, .discharges_obligations_fn = scope.discharges_obligations_fn,
        .discharge_event_fn = scope.discharge_event_fn, .creates_spec_fn = scope.creates_spec_fn, .discharges_spec_fn = scope.discharges_spec_fn,
        .budget = null, .handle_pool = pool, .fail_fast = true, .scope_name = scope_name,
        .auto_discharge = false, .defined = null,
        .session_env = br.session_env, .session_bind_fn = bind_fn,
        .session_bind_env = br.session_env, .session_bind_counter = &br.bound_count,
    });
    const held_a_accepted = switch (r3a) { .result => true, else => false };

    var src3b: [256]u8 = undefined;
    const s3b = std.fmt.bufPrint(&src3b, "close(handle: {s})", .{held_names[1]}) catch unreachable;
    const r3b = interp.run_event.handler(.{
        .source = s3b, .dispatcher = scope.dispatcher, .cost_fn = scope.cost_fn,
        .creates_obligations_fn = scope.creates_obligations_fn, .discharges_obligations_fn = scope.discharges_obligations_fn,
        .discharge_event_fn = scope.discharge_event_fn, .creates_spec_fn = scope.creates_spec_fn, .discharges_spec_fn = scope.discharges_spec_fn,
        .budget = null, .handle_pool = pool, .fail_fast = true, .scope_name = scope_name,
        .auto_discharge = false, .defined = null,
        .session_env = br.session_env, .session_bind_fn = bind_fn,
        .session_bind_env = br.session_env, .session_bind_counter = &br.bound_count,
    });
    const held_b_accepted = switch (r3b) { .result => true, else => false };

    std.debug.print("--- possession DISTINCTION: {d} forged closes while TWO real handles are held\n", .{count});
    std.debug.print("    forged close REFUSED pre-proc   : {d}/{d}\n", .{ forged_refused, count });
    std.debug.print("    held {s} close ACCEPTED       : {s}\n", .{ held_names[0], if (held_a_accepted) "yes — proc ran" else "NO — BROKEN" });
    std.debug.print("    held {s} close ACCEPTED       : {s}\n", .{ held_names[1], if (held_b_accepted) "yes — proc ran" else "NO — BROKEN" });
    if (forged_refused == count and held_a_accepted and held_b_accepted) {
        std.debug.print("    RESULT: POSSESSION DISTINGUISHES — {d}/{d} forged refused, both held accepted\n", .{ count, count });
    } else {
        std.debug.print("    RESULT: POSSESSION BROKEN\n", .{});
        // The exit contract: a broken run must fail the process, so the
        // harness works as a scriptable gate (CI, status checks) without
        // anything parsing stdout. Exit 0 is the holds verdict, exit 1 is
        // possession broken.
        std.process.exit(1);
    }
}

tor drive { br: *std/bridge:Bridge<session> }
drive = hammer(br, n: 900)

[with]std/bridge:create(id: "possession-distinct", scope: "notes"): br
|> drive(br)