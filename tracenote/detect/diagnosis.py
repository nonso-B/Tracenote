"""ET-07 Unsupported diagnosis (T3 Section 4.3). Version 0.1: rules only.

A note diagnosis is supported when
  - it contains the name of an active condition in the record
    ("hypertension, not at goal" contains "hypertension"), or
  - its core words appear in the transcript, allowing for a small table of
    clinical terms and their everyday equivalents ("pruritus" and "itching").
Otherwise it is flagged as unsupported and shown to the clinician.

Limits, to be counted in the development set and reported:
  - The synonym table is small. A supported diagnosis worded differently from
    the encounter can still be flagged.
  - Word matching cannot tell whether the clinician reached the diagnosis or
    only mentioned it.
The language-model support judgment described in T3 (through
tracenote.adapters.lm, with the quoted-evidence check) is the planned
replacement for the word match.
"""
from __future__ import annotations

from ..normalize import content_words
from .base import DetectContext, make_flag

# qualifiers that describe control or history, not the condition itself
QUALIFIERS = {"goal", "above", "below", "controlled", "uncontrolled", "well", "poorly", "history", "stable",
              "acute", "chronic", "mild", "moderate", "severe", "improving", "worsening", "type"}

# clinical term -> everyday words a patient or clinician may use for it
SYNONYMS = {
    "pruritus": {"itching", "itchy", "itch"},
    "hypertension": {"blood", "pressure"},
    "hyperlipidemia": {"cholesterol"},
    "dyspnea": {"breath", "breathing"},
    "pyrexia": {"fever"},
    "cephalalgia": {"headache"},
    "emesis": {"vomiting"},
    "vertigo": {"dizziness", "dizzy"},
    "edema": {"swelling"},
    "myocardial": {"heart"}, "infarction": {"attack"},
}
SUPPORT_SHARE = 0.6   # share of a diagnosis's core words that must be found in the transcript


def core_words(text: str) -> set[str]:
    return content_words(text) - QUALIFIERS


def word_found(word: str, pool: set[str]) -> bool:
    return word in pool or bool(SYNONYMS.get(word, set()) & pool)


def record_supports(claim, ctx: DetectContext) -> bool:
    words = core_words(claim.subject)
    for cond in ctx.sources_of("diagnosis"):
        cond_words = core_words(cond.subject)
        if cond.origin == "record" and cond_words and cond_words <= words:
            return True
    return False


def transcript_share(words: set[str], pool: set[str]) -> float:
    return sum(word_found(w, pool) for w in words) / len(words) if words else 0.0


def check(ctx: DetectContext):
    flags = []
    spoken = set()
    for src in ctx.transcript_turns:
        spoken |= content_words(src.text)
    for claim in ctx.note_of("diagnosis"):
        words = core_words(claim.subject)
        if not words or record_supports(claim, ctx):
            continue
        if transcript_share(words, spoken) >= SUPPORT_SHARE:
            continue
        flags.append(make_flag(
            ctx, "ET-07", "unsupported claim",
            f"Note assessment states {claim.text_span.lower()}. No supporting statement was found in the transcript or the record.",
            claim=claim))
    return flags
