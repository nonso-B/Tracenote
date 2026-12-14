"""S3 Extract claims. The same extractors run on the note and on the sources."""
from __future__ import annotations

from ..models import Claim, Note, Record, Transcript
from ..normalize import DRUG_TABLE, OTHER_ALLERGENS, dose_value
from . import allergy, diagnosis, measurement, medication, negative_finding
from .common import Context, make_claim, reset_ids

_TEXT_EXTRACTORS = (medication, allergy, measurement, negative_finding, diagnosis)

# Record observation names -> measurement subjects
_OBS = {"systolic blood pressure": "bp_systolic", "diastolic blood pressure": "bp_diastolic",
        "heart rate": "heart_rate", "body temperature": "temperature", "hemoglobin a1c": "a1c",
        "oxygen saturation": "oxygen_saturation", "body weight": "weight"}


def extract_note(note: Note) -> list[Claim]:
    claims = []
    for section in note.sections:
        ctx = Context(note.encounter_id, "note", section.section_id, section_name=section.section_name)
        for ex in _TEXT_EXTRACTORS:
            claims.extend(ex.extract(section.text, ctx))
    return claims


def extract_transcript(transcript: Transcript) -> list[Claim]:
    claims = []
    last_clinician = None
    for turn in transcript.turns:
        prev_q = last_clinician if turn.speaker != "clinician" and last_clinician and "?" in last_clinician else None
        ctx = Context(transcript.encounter_id, "transcript", f"turn:{turn.turn_id}",
                      speaker=turn.speaker, prev_question=prev_q)
        for ex in (medication, allergy, measurement, negative_finding):
            claims.extend(ex.extract(turn.text, ctx))
        if turn.speaker == "clinician":
            last_clinician = turn.text
    return claims


def extract_record(record: Record) -> list[Claim]:
    claims = []

    def ctx(entry_id):
        return Context(record.encounter_id, "record", f"record:{entry_id}")

    for a in record.allergies:
        if a.status != "active":
            continue
        allergen = {**DRUG_TABLE, **OTHER_ALLERGENS}.get(a.substance.lower(), a.substance.lower())
        claims.append(make_claim(ctx(a.entry_id), "allergy", a.substance, allergen, allergen, None, None,
                                 "record/0.1", polarity="present"))
    for m in record.medications:
        ingredient = DRUG_TABLE.get(m.name.lower(), m.name.lower())
        status = "active" if m.status == "active" else "stopped"
        med = make_claim(ctx(m.entry_id), "medication", m.name, ingredient, ingredient, None, None,
                         "record/0.1", status=status, attributed_to="patient")
        claims.append(med)
        if m.dose_value is not None and m.dose_unit:
            freq = int(m.frequency_per_day) if m.frequency_per_day else None
            text = f"{m.name} {m.dose_value:g} {m.dose_unit} {m.frequency_text or ''}".strip()
            claims.append(make_claim(ctx(m.entry_id), "dosage", text, ingredient,
                                     dose_value(m.dose_value, m.dose_unit, freq), None, None,
                                     "record/0.1", parent_claim_id=med.claim_id))
    for c in record.conditions:
        if c.status == "active":
            claims.append(make_claim(ctx(c.entry_id), "diagnosis", c.name, c.name.lower(), c.name.lower(),
                                     None, None, "record/0.1", attributed_to="patient"))
    for o in record.observations:
        subject = _OBS.get(o.name.lower())
        if subject:
            claims.append(make_claim(ctx(o.entry_id), "measurement", f"{o.name} {o.value:g} {o.unit}",
                                     subject, f"{o.value:g}", None, None, "record/0.1"))
    return claims


__all__ = ["extract_note", "extract_transcript", "extract_record", "reset_ids", "Context"]
