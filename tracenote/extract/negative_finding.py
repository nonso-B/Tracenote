"""Findings stated as present or absent, with negation rules (T3 Section 4.1).

Present findings are extracted too, so that a reversed negative finding can be detected.
"""
from __future__ import annotations

import re

from ..normalize import FINDINGS, sentences
from .common import Context, make_claim, attribution, answers_no, answers_yes

VERSION = "negative_finding/0.1"
_TERM = re.compile(r"\b(" + "|".join(map(re.escape, FINDINGS)) + r")\b", re.I)
_NEG = re.compile(r"\b(no|not|denies|denied|deny|without|negative for|never|free of|any)\b|n't", re.I)
_NEG_STRICT = re.compile(r"\b(no|not|denies|denied|deny|without|negative for|never|free of)\b|n't", re.I)


def extract(text: str, ctx: Context):
    claims = []
    # A patient turn answering a clinician question: "Any chest pain?" / "No."
    if ctx.prev_question and ctx.origin == "transcript":
        asked = [m.group(1).lower() for m in _TERM.finditer(ctx.prev_question)]
        if asked and (answers_no(text) or answers_yes(text)) and not _TERM.search(text):
            polarity = "absent" if answers_no(text) else "present"
            for term in asked:
                claims.append(make_claim(ctx, "negative finding", text.strip(), term, polarity,
                                         0, len(text), VERSION, polarity=polarity, attributed_to="patient"))
            return claims
    for s_start, _s_end, sent in sentences(text):
        if sent.endswith("?"):
            continue
        for m in _TERM.finditer(sent):
            negated = bool(_NEG_STRICT.search(sent[:m.start()]))
            polarity = "absent" if negated else "present"
            claims.append(make_claim(ctx, "negative finding", sent, m.group(1).lower(), polarity,
                                     s_start, s_start + len(sent), VERSION, polarity=polarity,
                                     attributed_to=attribution(ctx, sent)))
    return claims
