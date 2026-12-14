"""ET-04 Wrong dosage (T3 Section 4.3).

For each dosage in the note, compare with the source dosage for the same
ingredient. Any difference in dose, unit, or frequency is flagged.

Source precedence: when the transcript states a dose for the ingredient, the
note is compared with the transcript (its latest statement), because the
clinician may have changed the dose in this encounter. The record is used only
when the transcript states no dose.

A frequency of "?" means it was not stated on that side. Dose and unit are
compared alone in that case, so a missing frequency is not flagged.
"""
from __future__ import annotations

from .base import DetectContext, make_flag, source_label

_FREQ_WORDS = {"1": "once daily", "2": "twice daily", "3": "three times daily", "4": "four times daily"}


def _parts(value: str):
    dose, freq = value.split("|")
    return dose, freq.split("/")[0]


def describe(value: str) -> str:
    """'20 mg|1/day' -> '20 mg once daily'."""
    dose, freq = _parts(value)
    return dose if freq == "?" else f"{dose} {_FREQ_WORDS.get(freq, freq + ' times daily')}"


def _turn(claim) -> int:
    return int(claim.origin_ref.split(":")[1]) if claim.origin == "transcript" else 0


def same_dosage(a: str, b: str) -> bool:
    dose_a, freq_a = _parts(a)
    dose_b, freq_b = _parts(b)
    if dose_a != dose_b:
        return False
    return "?" in (freq_a, freq_b) or freq_a == freq_b


def check(ctx: DetectContext):
    flags, seen = [], set()
    for claim in ctx.note_of("dosage"):
        sources = ctx.sources_of("dosage", claim.subject)
        if not sources:
            continue
        spoken = [s for s in sources if s.origin == "transcript"]
        src = max(spoken, key=_turn) if spoken else sources[0]
        if same_dosage(claim.normalized_value, src.normalized_value):
            continue
        key = (claim.subject, claim.normalized_value)
        if key in seen:
            continue
        seen.add(key)
        flags.append(make_flag(
            ctx, "ET-04", "altered value",
            f"Note states {claim.subject} {describe(claim.normalized_value)}. "
            f"{source_label(src)} states {describe(src.normalized_value)}.",
            claim=claim, source=src, link_strength=ctx.link_strength(claim, src)))
    return flags
