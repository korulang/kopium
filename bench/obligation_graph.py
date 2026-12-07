#!/usr/bin/env python3
"""obligation_graph.py — READ-ONLY analysis tool.

Parses the koru wire surface declarations (`pub tor` verbs) and emits a
Mermaid stateDiagram-v2 of the obligation/typed-data flow:

  - nodes  = phantom types (`found`, `held`, `reservation-open`, ...)
  - edges  = verbs, labeled with their role: mint / spend / borrow

Phantom notation (per koru wire semantics):
  outcome `string<T!>`  — mints obligation T
  outcome `string<T>`   — mints typed data T (borrow-checked, discharge-free)
  arg     `string<!T>`  — consumes/discharges T
  arg     `string<T>`   — borrows T
  `string<*>`           — wildcard, no phantom

The parser reads the declarations AS THEY ARE — no semantics are hard-coded,
so the graph automatically reflects whatever the declarations say at
generation time (drift-proof by construction).

Usage:
  python3 obligation_graph.py [declarations.k] [--out path]

Defaults: input  bench/native_protocol.k (canonical airline surface)
          output bench/results/obligation-graph.mmd
"""

import re
import sys
import argparse
from dataclasses import dataclass, field
from pathlib import Path


# ---------------------------------------------------------------------------
# parsing
# ---------------------------------------------------------------------------

# type token: bare word, or string<...> with optional ! markers
TYPE_RE = re.compile(r"string(?:<\s*(!?)([\w-]+|\*)(!?)\s*>)?|(\w+)")


@dataclass
class TypeUse:
    """One typed argument or outcome payload."""
    raw: str               # verbatim text, e.g. "string<!held>"
    phantom: str | None    # phantom name, or None for plain types / wildcards
    consume: bool = False  # <!T> — discharge position
    issue: bool = False    # <T!> — obligation mint marker
    wildcard: bool = False


def parse_type(text: str) -> TypeUse:
    text = text.strip()
    m = TYPE_RE.fullmatch(text)
    if not m:
        return TypeUse(raw=text, phantom=None)
    pre, name, post, bare = m.groups()
    if name is None:
        return TypeUse(raw=text, phantom=None)
    if name == "*":
        return TypeUse(raw=text, phantom=None, wildcard=True)
    return TypeUse(
        raw=text,
        phantom=name,
        consume=(pre == "!"),
        issue=(post == "!"),
    )


@dataclass
class Verb:
    name: str
    args: list = field(default_factory=list)        # list[(argname, TypeUse)]
    outcomes: list = field(default_factory=list)    # list[(outcome, TypeUse)]
    arrow_type: str | None = None                   # `-> type` tail
    line: int = 0


def parse_declarations(text: str) -> tuple[list, list]:
    """Parse `pub tor` declarations. Returns (verbs, warnings)."""
    verbs = []
    warnings = []
    lines = text.splitlines()

    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.search(r"\bpub\s+tor\s+([\w-]+)\s*\{", line)
        if not m:
            i += 1
            continue

        name = m.group(1)
        verb = Verb(name=name, line=i + 1)

        # capture the brace block (braces don't nest in these surfaces)
        rest = line[m.end():]
        collected = rest
        while "}" not in collected and i + 1 < len(lines):
            i += 1
            collected += "\n" + lines[i]
        if "}" not in collected:
            warnings.append(f"{name}: unterminated brace block at line {verb.line}")
            i += 1
            continue

        brace_text, after = collected.split("}", 1)

        # args: comma-separated `name: type`
        for piece in brace_text.split(","):
            piece = piece.strip()
            if not piece:
                continue
            am = re.match(r"([\w-]+)\s*:\s*(.+)", piece, re.S)
            if am:
                argname, typtext = am.group(1), am.group(2).strip()
                # collapse whitespace inside multiline types
                typtext = re.sub(r"\s+", " ", typtext)
                verb.args.append((argname, parse_type(typtext)))
            else:
                warnings.append(f"{name}: unparseable arg fragment: {piece!r}")

        # tail: either `-> type` on the closing line, or `| outcome type` rows
        tail = after.strip()
        am = re.match(r"->\s*(\S+)", tail)
        if am:
            verb.arrow_type = am.group(1)
        elif tail and not tail.startswith("//") and not tail.startswith("|"):
            warnings.append(f"{name}: unexpected text after brace close: {tail!r}")

        # outcome rows: lines starting with |
        j = i + 1
        while j < len(lines):
            ol = lines[j].strip()
            if ol.startswith("|"):
                body = ol[1:].strip()
                om = re.match(r"([\w-]+)\s+(.+)", body)
                if om:
                    typtext = re.sub(r"\s+", " ", om.group(2).strip())
                    verb.outcomes.append((om.group(1), parse_type(typtext)))
                else:
                    warnings.append(f"{name}: unparseable outcome row: {ol!r}")
                j += 1
            elif ol == "" or ol.startswith("//"):
                # blank lines and comments: keep scanning only if we've
                # already started outcome rows; otherwise outcomes are over
                if verb.outcomes:
                    j += 1
                    continue
                break
            else:
                break
        verbs.append(verb)
        i = max(j, i + 1)

    return verbs, warnings


# ---------------------------------------------------------------------------
# graph extraction
# ---------------------------------------------------------------------------

def classify(verbs):
    """Extract mints/spends/borrows per phantom. Purely syntactic."""
    mints = {}     # phantom -> list[(verb, outcome, is_obligation)]
    spends = {}    # phantom -> list[(verb, argname)]
    borrows = {}   # phantom -> list[(verb, argname)]
    anomalies = []

    for v in verbs:
        for argname, t in v.args:
            if not t.phantom:
                continue
            if t.consume:
                spends.setdefault(t.phantom, []).append((v.name, argname))
            elif t.issue:
                anomalies.append(
                    f"{v.name}: arg `{argname}` carries ISSUE marker "
                    f"`{t.raw}` — issue markers belong on outcomes"
                )
            else:
                borrows.setdefault(t.phantom, []).append((v.name, argname))
        for outcome, t in v.outcomes:
            if not t.phantom:
                continue
            if t.consume:
                anomalies.append(
                    f"{v.name}: outcome `{outcome}` carries CONSUME marker "
                    f"`{t.raw}` — an outcome cannot consume"
                )
            else:
                mints.setdefault(t.phantom, []).append((v.name, outcome, t.issue))

    return mints, spends, borrows, anomalies


def mermaid_id(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def render_mermaid(verbs, mints, spends, borrows):
    """Render stateDiagram-v2. Verbs are edges; phantoms are nodes."""
    out = ["stateDiagram-v2", "    direction LR"]

    obligations = {p for p, ms in mints.items() if any(is_ob for _, _, is_ob in ms)}
    data_types = set(mints) - obligations

    # node declarations with human labels
    for p in sorted(obligations):
        out.append(f'    state "{p} — obligation" as {mermaid_id(p)}')
    for p in sorted(data_types):
        out.append(f'    state "{p} — typed data" as {mermaid_id(p)}')
    out.append("")

    edges = []

    for v in verbs:
        consumes = [(a, t) for a, t in v.args if t.phantom and t.consume]
        borrows_ = [(a, t) for a, t in v.args if t.phantom and not t.consume]
        vmints = [(o, t) for o, t in v.outcomes if t.phantom]

        consumed_states = [t.phantom for _, t in consumes]
        borrowed_states = [t.phantom for _, t in borrows_]

        for outcome, t in vmints:
            # origin: the spent state if any, else single borrow, else [*]
            if consumed_states:
                src = mermaid_id(consumed_states[0])
                role = f"spends {consumed_states[0]}, mints"
            elif len(borrowed_states) == 1:
                src = mermaid_id(borrowed_states[0])
                role = f"mints (borrows {borrowed_states[0]})"
            elif len(borrowed_states) > 1:
                src = "[*]"
                role = f"mints (borrows {', '.join(borrowed_states)})"
            else:
                src = "[*]"
                role = "mints"
            label = f"{v.name} / {outcome} — {role}"
            edges.append((src, mermaid_id(t.phantom), label, v.name))

            # extra consumed states beyond the first still need spend edges
            for extra in consumed_states[1:]:
                edges.append((mermaid_id(extra), "[*]",
                              f"{v.name} — also spends {extra}", v.name))

        # consume with no mint: discharge edge to [*]
        if consumed_states and not vmints:
            for cs in consumed_states:
                edges.append((mermaid_id(cs), "[*]",
                              f"{v.name} — discharges", v.name))

        # pure borrows: self-loops (the state does not change)
        if not vmints and not consumed_states:
            for bs in borrowed_states:
                edges.append((mermaid_id(bs), mermaid_id(bs),
                              f"{v.name} — borrow", v.name))
        else:
            # borrows accompanying a mint/spend: self-loop too, but only
            # when not already implied as the mint edge origin
            for bs in borrowed_states:
                already = any(
                    e[3] == v.name and bs in e[2] for e in edges
                )
                if not already:
                    edges.append((mermaid_id(bs), mermaid_id(bs),
                                  f"{v.name} — borrow", v.name))

    for src, dst, label, _ in edges:
        out.append(f"    {src} --> {dst} : {label}")

    return "\n".join(out) + "\n", edges


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?",
                    default=str(Path(__file__).parent / "native_protocol.k"))
    ap.add_argument("--out",
                    default=str(Path(__file__).parent / "results" / "obligation-graph.mmd"))
    args = ap.parse_args()

    text = Path(args.input).read_text()
    verbs, warnings = parse_declarations(text)
    mints, spends, borrows, anomalies = classify(verbs)
    diagram, edges = render_mermaid(verbs, mints, spends, borrows)

    Path(args.out).write_text(diagram)

    # ---- report to stdout ----
    print(f"input:  {args.input}")
    print(f"output: {args.out}")
    print(f"parsed {len(verbs)} verbs, {len(mints)} phantom types")
    print()

    print("PHANTOMS")
    for p in sorted(mints):
        ob = any(is_ob for _, _, is_ob in mints[p])
        kind = "obligation" if ob else "typed data"
        minted_by = ", ".join(f"{v}/{o}" for v, o, _ in mints[p])
        spent_by = ", ".join(f"{v}({a}:)" for v, a in spends.get(p, [])) or "nothing"
        borrowed_by = ", ".join(f"{v}({a}:)" for v, a in borrows.get(p, [])) or "nothing"
        print(f"  <{p}> [{kind}]")
        print(f"    minted by:  {minted_by}")
        print(f"    spent by:   {spent_by}")
        print(f"    borrowed by:{borrowed_by and ' ' + borrowed_by or ' ' + borrowed_by}")
    print()

    print("EDGE TRACE — every diagram edge, back to its declaration")
    for src, dst, label, vname in edges:
        v = next((x for x in verbs if x.name == vname), None)
        print(f"  {src} -> {dst}  «{label}»")
        print(f"      declared at line {v.line if v else '?'}")
    print()

    if warnings:
        print("PARSE WARNINGS")
        for w in warnings:
            print(f"  {w}")
        print()
    if anomalies:
        print("SEMANTIC ANOMALIES in the declarations themselves")
        for a in anomalies:
            print(f"  {a}")
        print()

    # consistency findings — valuable semantic gaps
    print("CONSISTENCY FINDINGS")
    findings = []
    for p in sorted(mints):
        ob_mints = [(v, o) for v, o, is_ob in mints[p] if is_ob]
        data_mints = [(v, o) for v, o, is_ob in mints[p] if not is_ob]
        if ob_mints and data_mints:
            findings.append(
                f"<{p}> is minted BOTH as an obligation "
                f"({', '.join(f'{v}/{o}' for v, o in ob_mints)}) and as plain "
                f"typed data ({', '.join(f'{v}/{o}' for v, o in data_mints)}) — "
                f"the data-minted handles carry no discharge duty, yet spend/"
                f"borrow positions cannot tell them apart from obligation ones"
            )
        if ob_mints and not spends.get(p):
            findings.append(
                f"<{p}> is an obligation with NO discharge path — "
                f"minted by {', '.join(f'{v}/{o}' for v, o in ob_mints)}, "
                f"no verb consumes it"
            )
        if spends.get(p) and not mints.get(p):
            findings.append(f"<{p}> is consumed but never minted")
    for v in verbs:
        phantom_outcomes = [o for o, t in v.outcomes if t.phantom]
        if len(phantom_outcomes) > 1:
            findings.append(
                f"{v.name}: multiple outcomes mint phantoms "
                f"({', '.join(phantom_outcomes)}) — mutually exclusive branches, "
                f"so at most one mint fires per call; the graph shows all of them"
            )
    if findings:
        for f in findings:
            print(f"  {f}")
    else:
        print("  none — declarations are internally consistent")

    print()
    print("MERMAID SOURCE")
    print(diagram)


if __name__ == "__main__":
    main()
