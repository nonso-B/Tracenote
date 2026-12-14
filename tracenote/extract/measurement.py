"""Vital sign and laboratory value extraction (T3 Section 4.1)."""
from __future__ import annotations

import re

from .common import Context, make_claim

VERSION = "measurement/0.1"

_BP = re.compile(r"(?:blood pressure|\bbp\b)\D{0,30}?(\d{2,3})\s*(?:/|over)\s*(\d{2,3})", re.I)
_SINGLE = [
    ("heart_rate", "bpm", re.compile(r"(?:heart rate|pulse|\bhr\b)\D{0,20}?(\d{2,3})\b", re.I)),
    ("temperature", "F", re.compile(r"(?:temperature|\btemp\b)\D{0,20}?(\d{2,3}(?:\.\d)?)", re.I)),
    ("a1c", "%", re.compile(r"\ba1c\b\D{0,25}?(\d{1,2}(?:\.\d)?)", re.I)),
    ("oxygen_saturation", "%", re.compile(r"(?:oxygen saturation|o2 sat|spo2)\D{0,20}?(\d{2,3})\s*(?:%|percent)", re.I)),
    ("weight", "lb", re.compile(r"(?:weight|weighs?)\D{0,20}?(\d{2,3}(?:\.\d)?)\s*(?:pounds|lbs?)", re.I)),
]


def extract(text: str, ctx: Context):
    claims = []
    for m in _BP.finditer(text):
        for name, value in (("bp_systolic", m.group(1)), ("bp_diastolic", m.group(2))):
            claims.append(make_claim(ctx, "measurement", m.group(0), name, f"{float(value):g}",
                                     m.start(), m.end(), VERSION))
    for name, _unit, pattern in _SINGLE:
        for m in pattern.finditer(text):
            claims.append(make_claim(ctx, "measurement", m.group(0), name, f"{float(m.group(1)):g}",
                                     m.start(), m.end(), VERSION))
    return claims
