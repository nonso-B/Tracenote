"""Shared helpers for the claim extractors (S3)."""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from typing import Optional

from ..models import Claim

_counter = itertools.count(1)


def reset_ids():
    global _counter
    _counter = itertools.count(1)


@dataclass
class Context:
    """Where a piece of text came from."""
    encounter_id: str
    origin: str                       # note | transcript
    origin_ref: str                   # section id or 'turn:<n>'
    section_name: Optional[str] = None
    speaker: Optional[str] = None
    prev_question: Optional[str] = None   # the clinician question a patient turn answers


def make_claim(ctx: Context, category: str, text_span: str, subject: str, value: str,
               start: Optional[int], end: Optional[int], extractor: str, **extra) -> Claim:
    return Claim(
        claim_id=f"C{next(_counter):04d}", encounter_id=ctx.encounter_id, origin=ctx.origin,
        origin_ref=ctx.origin_ref, category=category, text_span=text_span, subject=subject,
        normalized_value=value, start_char=start, end_char=end, speaker=ctx.speaker,
        extractor=extractor, **extra)


_FAMILY = re.compile(r"\b(mother|father|mom|dad|brother|sister|grandmother|grandfather|aunt|uncle|family history)\b", re.I)


def attribution(ctx: Context, sentence: str) -> str:
    """Who the statement is about: patient, family member, or clinician."""
    if (ctx.section_name or "").lower() == "family history" or _FAMILY.search(sentence):
        return "family member"
    return "patient"


def answers_no(text: str) -> bool:
    return bool(re.match(r"\s*(no\b|nope\b|not really|none\b|never\b)", text, re.I))


def answers_yes(text: str) -> bool:
    return bool(re.match(r"\s*(yes\b|yeah\b|yep\b|i do\b|i have\b)", text, re.I))
