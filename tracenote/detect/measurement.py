"""ET-09 Altered measurement (T3 Section 4.3)."""
from __future__ import annotations

from .base import DetectContext, make_flag, source_label

LABELS = {"bp_systolic": "systolic blood pressure", "bp_diastolic": "diastolic blood pressure",
          "heart_rate": "heart rate", "temperature": "temperature", "a1c": "A1c",
          "oxygen_saturation": "oxygen saturation", "weight": "weight"}


def check(ctx: DetectContext):
    flags = []
    tol = ctx.settings["detect"]["measurement_tolerance"]
    for claim in ctx.note_of("measurement"):
        sources = ctx.sources_of("measurement", claim.subject)
        if not sources:
            continue  # nothing to compare with; an unsupported measurement is not in the taxonomy
        # precedence: compare with transcript facts when there are any, otherwise the record
        top_origin = sources[0].origin
        top = [s for s in sources if s.origin == top_origin]
        if any(abs(float(s.normalized_value) - float(claim.normalized_value)) <= tol for s in top):
            continue
        src = top[0]
        label = LABELS.get(claim.subject, claim.subject)
        flags.append(make_flag(
            ctx, "ET-09", "altered value",
            f"Note states {label} {claim.normalized_value}. {source_label(src)} states {src.normalized_value}.",
            claim=claim, source=src, link_strength=ctx.link_strength(claim, src)))
    return flags
