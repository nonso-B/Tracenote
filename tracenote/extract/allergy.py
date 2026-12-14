"""Allergy extraction, including statements of no known allergies (T3 Section 4.1)."""
from __future__ import annotations

import re

from ..normalize import find_allergens, sentences
from .common import Context, make_claim, answers_no

VERSION = "allergy/0.1"
_NONE = re.compile(r"\b(no known (drug )?allergies|nkda|no (drug |medication )?allergies|not allergic to any)", re.I)
_CTX = re.compile(r"\ballerg", re.I)


def extract(text: str, ctx: Context):
    claims = []
    in_allergy_section = (ctx.section_name or "").lower() == "allergies"
    answering = bool(ctx.prev_question and _CTX.search(ctx.prev_question))
    for s_start, s_end, sent in sentences(text):
        if not (in_allergy_section or answering or _CTX.search(sent)):
            continue
        if sent.endswith("?"):
            continue
        if _NONE.search(sent) or (answering and answers_no(sent)):
            claims.append(make_claim(ctx, "allergy", sent, "none", "none", s_start, s_end, VERSION, polarity="absent"))
            continue
        for a_start, a_end, surface, allergen in find_allergens(sent):
            claims.append(make_claim(ctx, "allergy", surface, allergen, allergen,
                                     s_start + a_start, s_start + a_end, VERSION, polarity="present"))
    return claims
