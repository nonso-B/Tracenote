"""ET-08 Dropped or reversed negative finding (T3 Section 4.3)."""
from __future__ import annotations

from .base import DetectContext, make_flag, source_label


def check(ctx: DetectContext):
    flags = []
    note_claims = [c for c in ctx.note_of("negative finding") if c.attributed_to != "family member"]
    note_terms = {c.subject for c in ctx.note_of("negative finding")}

    # Reversed: polarity in the note differs from every transcript statement about the finding.
    for claim in note_claims:
        sources = [s for s in ctx.sources_of("negative finding", claim.subject)
                   if s.origin == "transcript" and s.attributed_to != "family member"]
        if not sources or any(s.polarity == claim.polarity for s in sources):
            continue
        src = sources[0]
        flags.append(make_flag(
            ctx, "ET-08", "contradiction",
            f"Note records {claim.subject} as {claim.polarity}. {source_label(src)} states it is {src.polarity}.",
            claim=claim, source=src, base_priority="High", link_strength=ctx.link_strength(claim, src)))

    # Dropped: a finding the patient denied does not appear in the note at all.
    seen = set()
    for src in ctx.sources_of("negative finding"):
        if src.origin != "transcript" or src.polarity != "absent" or src.attributed_to == "family member":
            continue
        if src.subject in note_terms or src.subject in seen:
            continue
        seen.add(src.subject)
        flags.append(make_flag(
            ctx, "ET-08", "omission",
            f"{source_label(src)} states {src.subject} is absent. The note does not record this.",
            source=src, base_priority="Moderate"))
    return flags
