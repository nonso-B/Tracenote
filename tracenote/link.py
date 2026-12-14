"""S4 Link evidence (T3 Section 4.2)."""
from __future__ import annotations

import itertools

from .models import Claim, EvidenceLink
from .normalize import content_words

_ids = itertools.count(1)


def _overlap(a: str, b: str) -> float:
    wa, wb = content_words(a), content_words(b)
    return len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def link_score(claim: Claim, source: Claim, settings: dict) -> float:
    """Score in [0, 1]: exact subject match plus word overlap.

    Sentence-embedding similarity (T3) is a planned third component. Until it
    is added, the two components below carry the full weight.
    """
    cfg = settings["link"]
    subject = 1.0 if claim.subject == source.subject else 0.0
    return round(cfg["subject_weight"] * subject + cfg["overlap_weight"] * _overlap(claim.text_span, source.text_span), 3)


def strength(score: float, settings: dict) -> str:
    cfg = settings["link"]
    if score >= cfg["strong_threshold"]:
        return "Strong"
    return "Weak" if score >= cfg["weak_threshold"] else "None"


def link_claims(note_claims: list[Claim], source_claims: list[Claim], settings: dict) -> list[EvidenceLink]:
    """For each note claim keep the top candidates of the same category. Transcript wins ties."""
    links = []
    keep = settings["link"]["candidates_kept"]
    for claim in note_claims:
        scored = []
        for src in source_claims:
            if src.category != claim.category:
                continue  # category filter
            score = link_score(claim, src, settings)
            if strength(score, settings) != "None":
                scored.append((score, 1 if src.origin == "transcript" else 0, src))
        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
        if not scored:
            links.append(EvidenceLink(f"L{next(_ids):04d}", claim.claim_id, None, 1, 0.0, "None"))
            continue
        for rank, (score, _pref, src) in enumerate(scored[:keep], start=1):
            links.append(EvidenceLink(f"L{next(_ids):04d}", claim.claim_id, src.claim_id, rank, score,
                                      strength(score, settings)))
    return links
