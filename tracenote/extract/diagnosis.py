"""Diagnosis extraction from the assessment section (T3 Section 4.1).

Version 0.1 is rule-only: it lists the items of the assessment section. The
language-model-assisted extraction described in T3 plugs in through
tracenote.adapters.lm and is not enabled yet.
"""
from __future__ import annotations

import re

from .common import Context, make_claim, attribution

VERSION = "diagnosis/0.1"


def extract(text: str, ctx: Context):
    if (ctx.section_name or "").lower() != "assessment":
        return []
    claims = []
    for m in re.finditer(r"[^\n;.]+", text):
        item = re.sub(r"^\s*(\d+[.)]|[-*])\s*", "", m.group(0)).strip()
        if len(item) < 3:
            continue
        subject = re.sub(r"[^a-z0-9 ]", "", item.lower()).strip()
        start = m.start() + m.group(0).find(item)
        claims.append(make_claim(ctx, "diagnosis", item, subject, subject, start, start + len(item),
                                 VERSION, attributed_to=attribution(ctx, item)))
    return claims
