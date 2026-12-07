#!/usr/bin/env python3
"""Marshal-side guide engine for the Kopium wire.

The interpreter shell emits structured guide-context events and accepts the
rendered injections this module chooses. All trigger evaluation, dedup,
wildcard matching, and keyword-template interpolation live here — never in
the wire.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GuideInjection:
    key: str
    text: str


class GuideEngine:
    def __init__(self, table_path: Path):
        self.table_path = Path(table_path)
        self.rows: dict[str, str] = {}
        self.keywords: list[tuple[str, str, str]] = []  # key, regex, prose
        self.seen: set[str] = set()
        self.open_reservations = "none"
        self.held_bookings = "none"
        self._load()

    def _load(self) -> None:
        if not self.table_path.exists():
            raise FileNotFoundError(f"guide table missing: {self.table_path}")
        for raw in self.table_path.read_text().splitlines():
            if not raw or "\t" not in raw:
                continue
            key, rest = raw.split("\t", 1)
            if key.startswith("keyword/"):
                pat, sep, prose = rest.partition("\t")
                if sep:
                    self.keywords.append((key, pat, prose))
            else:
                self.rows[key] = rest

    @staticmethod
    def _side_matches(pattern: str, actual: str) -> bool:
        return pattern == "*" or pattern == actual

    @classmethod
    def _match_score(cls, pattern: str, query: str) -> int:
        """Mirror std/guides.matchKey: exact=2, one wildcard side=1, no=0."""
        pa = pattern.split("->", 1)
        qa = query.split("->", 1)
        if len(pa) == 1 and len(qa) == 1:
            return 2 if cls._side_matches(pa[0], qa[0]) else 0
        if len(pa) == 1 or len(qa) == 1:
            return 0
        if not cls._side_matches(pa[0], qa[0]) or not cls._side_matches(pa[1], qa[1]):
            return 0
        return 1 if "*" in (pa[0], pa[1]) else 2

    def lookup(self, query: str) -> str | None:
        if query in self.rows:
            return self.rows[query]
        best_score = 0
        best: str | None = None
        for key, template in self.rows.items():
            score = self._match_score(key, query)
            if score > best_score:
                best_score = score
                best = template
        return best

    @staticmethod
    def interpolate(text: str, open_reservations: str, held_bookings: str) -> str:
        """The two-variable liquid-style render the keyword tier declares."""
        for name, value in (
            ("open_reservations", open_reservations),
            ("held_bookings", held_bookings),
        ):
            text = text.replace("{{ " + name + " }}", value)
            text = text.replace("{{" + name + "}}", value)
        return text

    def _keyword_guides(self, text: str) -> list[GuideInjection]:
        out: list[GuideInjection] = []
        for key, pattern, prose in self.keywords:
            if key in self.seen:
                continue
            if re.search(pattern, text):
                self.seen.add(key)
                out.append(GuideInjection(
                    key=key,
                    text=self.interpolate(prose, self.open_reservations, self.held_bookings),
                ))
        return out

    def _transition_guides(self, transitions: list[str]) -> list[GuideInjection]:
        out: list[GuideInjection] = []
        for query in transitions:
            if query in self.seen:
                continue
            template = self.lookup(query)
            if template is None:
                continue
            # Dedup is against the transition key that entered context, not
            # the table row that matched; this preserves wildcard-per-verb
            # behavior exactly (a second tor's `->error` is a new teaching).
            self.seen.add(query)
            out.append(GuideInjection(key=query, text=template))
        return out

    def guides_for_context(self, event: dict) -> list[GuideInjection]:
        """Evaluate one structured wire context and return injections."""
        self.open_reservations = event.get("open_reservations") or self.open_reservations
        self.held_bookings = event.get("held_bookings") or self.held_bookings
        phase = event.get("phase")
        if phase in ("user", "assistant"):
            return self._keyword_guides(event.get("text") or "")
        if phase == "turn":
            transitions = event.get("transitions") or []
            if not isinstance(transitions, list):
                raise TypeError("guide-context transitions must be a list")
            return self._transition_guides([str(x) for x in transitions])
        raise ValueError(f"unknown guide-context phase: {phase!r}")
