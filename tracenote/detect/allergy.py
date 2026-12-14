"""Allergy checks: ET-01 Omitted allergy and ET-05 Unsupported allergy (T3 Section 4.3).

ET-01  A source allergy with no note claim for the same allergen. When the note
       affirmatively states no known allergies, the reason says so.
ET-05  A note allergy that appears in neither the transcript nor the record.

Not an error: the note and the sources both say no known allergies.
"""
from __future__ import annotations

from .base import DetectContext, make_flag, source_label


def check(ctx: DetectContext):
    flags = []
    note = ctx.note_of("allergy")
    sources = ctx.sources_of("allergy")           # transcript facts first
    note_allergens = {c.subject for c in note if c.subject != "none"}
    source_allergens = {c.subject for c in sources if c.subject != "none"}
    note_says_none = any(c.subject == "none" for c in note)

    seen = set()
    for src in sources:
        if src.subject == "none" or src.subject in note_allergens or src.subject in seen:
            continue
        seen.add(src.subject)
        ending = "The note records no known allergies." if note_says_none else "The note does not list it."
        flags.append(make_flag(
            ctx, "ET-01", "omission",
            f"{source_label(src)} states an allergy to {src.subject}. {ending}", source=src))

    for claim in note:
        if claim.subject == "none" or claim.subject in source_allergens:
            continue
        flags.append(make_flag(
            ctx, "ET-05", "unsupported claim",
            f"Note lists an allergy to {claim.subject}. No allergy to it appears in the transcript or the record.",
            claim=claim, link_strength="Strong"))
    return flags
