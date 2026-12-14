"""Medication and dosage extraction (T3 Section 4.1)."""
from __future__ import annotations

import re

from ..normalize import find_drugs, sentences, frequency_per_day, dose_value
from .common import Context, make_claim, attribution

VERSION = "medication/0.1"
_ALLERGY_CTX = re.compile(r"\ballerg", re.I)
_STOPPED = re.compile(r"\b(stop|stopped|stopping|discontinue\w*|hold off|held|no longer|quit)\b", re.I)
_STARTED = re.compile(r"\b(start|started|starting|begin|prescrib\w+|add|adding|initiate\w*)\b", re.I)
_DOSE = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|milligrams?|micrograms?|ml|units?|g)\b", re.I)


def _status(sentence: str, start: int, prev_end: int) -> str:
    # a status word applies to the next drug named after it, not to drugs further along
    before = sentence[prev_end:start]
    if _STOPPED.search(before):
        return "stopped"
    if _STARTED.search(before):
        return "started"
    return "active"


def extract(text: str, ctx: Context):
    """Return medication claims, each followed by its dosage claim when one is stated."""
    claims = []
    if (ctx.section_name or "").lower() == "allergies":
        return claims
    if ctx.prev_question and _ALLERGY_CTX.search(ctx.prev_question):
        return claims  # the turn answers a question about allergies
    for s_start, _s_end, sent in sentences(text):
        if _ALLERGY_CTX.search(sent):
            continue  # a drug named in an allergy statement is an allergy, not a medication
        if sent.endswith("?"):
            continue  # a question is not a statement of fact
        drugs = list(find_drugs(sent))
        for i, (d_start, d_end, surface, ingredient) in enumerate(drugs):
            med = make_claim(ctx, "medication", surface, ingredient, ingredient,
                             s_start + d_start, s_start + d_end, VERSION,
                             status=_status(sent, d_start, drugs[i - 1][1] if i else 0), attributed_to=attribution(ctx, sent))
            claims.append(med)
            # the dosage window runs from this drug to the next drug or the end of the sentence
            win_end = drugs[i + 1][0] if i + 1 < len(drugs) else len(sent)
            window = sent[d_end:win_end]
            doses = list(_DOSE.finditer(window))
            if not doses:
                continue
            # "from 10 mg to 20 mg": the dose that applies now is the last one stated
            dose = doses[-1] if re.search(r"\bto\b", window[:doses[-1].start()]) and len(doses) > 1 else doses[0]
            freq = frequency_per_day(window)
            claims.append(make_claim(
                ctx, "dosage", f"{surface}{window[:dose.end()]}", ingredient,
                dose_value(float(dose.group(1)), dose.group(2), freq),
                s_start + d_start, s_start + d_end + dose.end(), VERSION, parent_claim_id=med.claim_id))
    return claims
