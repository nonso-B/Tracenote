"""Shared context and helpers for the decision rules (S5)."""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from ..models import Claim, EvidenceLink, Flag, Note

_ids = itertools.count(1)


@dataclass
class DetectContext:
    note: Note
    note_claims: list[Claim]
    source_claims: list[Claim]
    links: list[EvidenceLink]
    settings: dict
    transcript_turns: list = field(default_factory=list)
    by_id: dict = field(default_factory=dict)

    def __post_init__(self):
        self.by_id = {c.claim_id: c for c in self.note_claims + self.source_claims}

    def add_source(self, claim: Claim) -> None:
        """Register an evidence passage found by a rule, so its flag stays traceable."""
        self.source_claims.append(claim)
        self.by_id[claim.claim_id] = claim

    def note_of(self, category: str) -> list[Claim]:
        return [c for c in self.note_claims if c.category == category]

    def sources_of(self, category: str, subject: str | None = None) -> list[Claim]:
        """Source facts of a category (and subject). Transcript facts come first.

        Source precedence (T3 Section 4.3): what was said in this encounter takes
        precedence over the earlier structured record when the two differ.
        """
        found = [c for c in self.source_claims if c.category == category and (subject is None or c.subject == subject)]
        return sorted(found, key=lambda c: 0 if c.origin == "transcript" else 1)

    def best_link(self, claim: Claim) -> EvidenceLink | None:
        ranked = [l for l in self.links if l.claim_id == claim.claim_id and l.rank == 1]
        return ranked[0] if ranked else None

    def link_strength(self, claim: Claim, source: Claim) -> str:
        for l in self.links:
            if l.claim_id == claim.claim_id and l.source_claim_id == source.claim_id:
                return l.link_strength
        return "Strong" if claim.subject == source.subject else "Weak"


def source_label(src: Claim) -> str:
    if src.origin == "transcript":
        turn = src.origin_ref.split(":")[1]
        return f"Transcript ({src.speaker or 'speaker'}, turn {turn})"
    return f"Record ({src.origin_ref.split(':')[1]})"


def make_flag(ctx: DetectContext, error_type: str, discrepancy_type: str, reason: str,
              claim: Claim | None = None, source: Claim | None = None, base_priority: str | None = None,
              method: str = "rule", link_strength: str = "Strong") -> Flag:
    return Flag(
        flag_id=f"F{next(_ids):04d}", encounter_id=ctx.note.encounter_id, note_id=ctx.note.note_id,
        claim_id=claim.claim_id if claim else None, source_claim_id=source.claim_id if source else None,
        discrepancy_type=discrepancy_type, error_type=error_type, reason=reason, method=method,
        base_priority=base_priority, link_strength=link_strength)
