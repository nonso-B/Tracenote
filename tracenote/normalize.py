"""S2 Segment and normalize: drug names, units, frequencies, sentences."""
from __future__ import annotations

import re

# Starter drug-name table: name (brand or generic) -> ingredient.
# To be replaced by a table built from public NLM RxNorm content once its
# terms are confirmed and logged in data/synthetic/LICENSE_LOG.md.
DRUG_TABLE = {
    "lisinopril": "lisinopril", "zestril": "lisinopril",
    "metformin": "metformin", "glucophage": "metformin",
    "atorvastatin": "atorvastatin", "lipitor": "atorvastatin",
    "metoprolol": "metoprolol", "lopressor": "metoprolol",
    "amlodipine": "amlodipine", "norvasc": "amlodipine",
    "losartan": "losartan", "cozaar": "losartan",
    "hydrochlorothiazide": "hydrochlorothiazide",
    "warfarin": "warfarin", "coumadin": "warfarin",
    "apixaban": "apixaban", "eliquis": "apixaban",
    "insulin glargine": "insulin glargine", "lantus": "insulin glargine",
    "glipizide": "glipizide",
    "oxycodone": "oxycodone",
    "ibuprofen": "ibuprofen", "advil": "ibuprofen", "motrin": "ibuprofen",
    "acetaminophen": "acetaminophen", "tylenol": "acetaminophen",
    "aspirin": "aspirin",
    "amoxicillin": "amoxicillin",
    "penicillin": "penicillin",
    "sulfamethoxazole": "sulfamethoxazole", "sulfa": "sulfamethoxazole", "bactrim": "sulfamethoxazole",
    "hydroxyzine": "hydroxyzine", "hydralazine": "hydralazine",
    "omeprazole": "omeprazole", "prilosec": "omeprazole",
    "levothyroxine": "levothyroxine", "synthroid": "levothyroxine",
    "albuterol": "albuterol",
    "sertraline": "sertraline", "zoloft": "sertraline",
    "gabapentin": "gabapentin",
    "prednisone": "prednisone",
}

# Non-drug allergens recognized in allergy statements.
OTHER_ALLERGENS = {"latex": "latex", "peanuts": "peanut", "peanut": "peanut", "shellfish": "shellfish"}

# T3 Section 4.4: anticoagulants, insulin, opioids raise priority one level.
HIGH_ALERT = {"warfarin", "apixaban", "insulin glargine", "oxycodone"}

# Finding terms checked for presence or absence.
FINDINGS = [
    "chest pain", "shortness of breath", "fever", "chills", "nausea", "vomiting", "headache",
    "dizziness", "cough", "swelling", "palpitations", "abdominal pain", "blurred vision",
    "numbness", "bleeding", "itching",
]

UNITS = {"mg": "mg", "milligram": "mg", "milligrams": "mg", "mcg": "mcg", "microgram": "mcg",
         "micrograms": "mcg", "g": "g", "ml": "mL", "unit": "units", "units": "units"}

_FREQ = [
    (r"\b(four times (a|per) day|four times daily|qid|every 6 hours)\b", 4),
    (r"\b(three times (a|per) day|three times daily|tid|every 8 hours)\b", 3),
    (r"\b(twice (a|per) day|twice daily|two times (a|per) day|bid|every 12 hours)\b", 2),
    (r"\b(once (a|per) day|once daily|daily|every day|each day|nightly|at bedtime|every night|every morning|each morning|qd)\b", 1),
]

_DRUG_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, DRUG_TABLE), key=len, reverse=True)) + r")\b", re.I)
_ALLERGEN_RE = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, {**DRUG_TABLE, **OTHER_ALLERGENS}), key=len, reverse=True)) + r")\b", re.I)
_STOP = set("a an the and or of to in on for with is are was were be been has have had he she it his her "
            "they this that at as by from i you we my your our me not no patient pt will".split())


def find_drugs(text: str):
    """Yield (start, end, surface, ingredient) for each drug mention."""
    for m in _DRUG_RE.finditer(text):
        yield m.start(), m.end(), m.group(0), DRUG_TABLE[m.group(0).lower()]


def find_allergens(text: str):
    table = {**DRUG_TABLE, **OTHER_ALLERGENS}
    for m in _ALLERGEN_RE.finditer(text):
        yield m.start(), m.end(), m.group(0), table[m.group(0).lower()]


def normalize_unit(unit: str) -> str:
    return UNITS.get(unit.lower().rstrip("."), unit.lower())


def frequency_per_day(text: str):
    """Return times per day found in the text, or None. Equivalent wording maps to one number."""
    low = text.lower()
    for pattern, n in _FREQ:
        if re.search(pattern, low):
            return n
    return None


def dose_value(value: float, unit: str, freq) -> str:
    """Canonical dosage value used for comparison, e.g. '25 mg|1/day'."""
    return f"{float(value):g} {normalize_unit(unit)}|{freq if freq is not None else '?'}/day"


def sentences(text: str):
    """Yield (start, end, sentence) with character positions kept."""
    for m in re.finditer(r"[^.!?\n]+[.!?]?", text):
        s = m.group(0)
        if s.strip():
            lead = len(s) - len(s.lstrip())
            yield m.start() + lead, m.end(), s.strip()


def content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP and len(w) > 1}
