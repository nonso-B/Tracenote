"""Data models. Field definitions follow T2 (Data dictionary)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

CATEGORIES = ("medication", "dosage", "allergy", "diagnosis", "measurement", "negative finding")
DISCREPANCY_TYPES = ("contradiction", "omission", "unsupported claim", "altered value")
PRIORITIES = ("Critical", "High", "Moderate", "Low")

# Error taxonomy, T3 Section 3: code -> (name, discrepancy type, base priority)
ERROR_TYPES = {
    "ET-01": ("Omitted allergy", "omission", "Critical"),
    "ET-02": ("Omitted current medication", "omission", "Critical"),
    "ET-03": ("Changed medication", "contradiction", "Critical"),
    "ET-04": ("Wrong dosage", "altered value", "Critical"),
    "ET-05": ("Unsupported medication or allergy", "unsupported claim", "Critical"),
    "ET-06": ("Medication status error", "contradiction", "High"),
    "ET-07": ("Unsupported diagnosis", "unsupported claim", "High"),
    "ET-08": ("Dropped or reversed negative finding", "omission", "Moderate"),  # reversed: contradiction, High
    "ET-09": ("Altered measurement", "altered value", "High"),
    "ET-10": ("Statement attributed to the wrong person", "contradiction", "Moderate"),
}


# ---------- Source 1: encounter transcript ----------
class Turn(BaseModel):
    turn_id: int
    speaker: Literal["clinician", "patient", "other"]
    speaker_detail: Optional[str] = None
    text: str


class Transcript(BaseModel):
    encounter_id: str
    patient_id: str
    is_synthetic: bool
    encounter_type: str
    origin: str
    turns: list[Turn] = Field(min_length=2)


# ---------- Source 2: structured record excerpt ----------
class AllergyEntry(BaseModel):
    entry_id: str
    substance: str
    reaction: Optional[str] = None
    status: Literal["active", "inactive"]


class MedicationEntry(BaseModel):
    entry_id: str
    name: str
    dose_value: Optional[float] = None
    dose_unit: Optional[str] = None
    route: Optional[str] = None
    frequency_per_day: Optional[float] = None
    frequency_text: Optional[str] = None
    status: Literal["active", "stopped", "on hold"]


class ConditionEntry(BaseModel):
    entry_id: str
    name: str
    status: Literal["active", "resolved"]
    onset_date: Optional[str] = None


class ObservationEntry(BaseModel):
    entry_id: str
    name: str
    value: float
    unit: str
    taken_at: str


class Record(BaseModel):
    encounter_id: str
    patient_id: str
    is_synthetic: bool
    age_years: int
    sex: str
    origin: str
    allergies: list[AllergyEntry] = []
    medications: list[MedicationEntry] = []
    conditions: list[ConditionEntry] = []
    observations: list[ObservationEntry] = []


# ---------- Source 3: draft AI note ----------
class NoteSection(BaseModel):
    section_id: str
    section_name: str
    text: str


class Note(BaseModel):
    note_id: str
    encounter_id: str
    is_synthetic: bool
    note_kind: Literal["reference", "seeded", "edited"]
    note_source: str
    sections: list[NoteSection] = Field(min_length=1)


# ---------- Derived records ----------
@dataclass
class Claim:
    """A note claim (origin == 'note') or a source fact (origin 'transcript' or 'record')."""
    claim_id: str
    encounter_id: str
    origin: str            # note | transcript | record
    origin_ref: str        # section id, 'turn:<n>', or 'record:<entry id>'
    category: str
    text_span: str
    subject: str           # what the claim is about: ingredient, measurement name, finding term
    normalized_value: str  # the value compared between note and source
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    polarity: Optional[str] = None       # present | absent
    status: Optional[str] = None         # medication claims: active | started | stopped
    attributed_to: Optional[str] = None  # patient | family member | clinician
    parent_claim_id: Optional[str] = None
    speaker: Optional[str] = None
    extractor: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass
class EvidenceLink:
    link_id: str
    claim_id: str
    source_claim_id: Optional[str]
    rank: int
    link_score: float
    link_strength: str  # Strong | Weak | None


@dataclass
class Flag:
    flag_id: str
    encounter_id: str
    note_id: str
    claim_id: Optional[str]
    source_claim_id: Optional[str]
    discrepancy_type: str
    error_type: str
    reason: str
    method: str = "rule"
    base_priority: Optional[str] = None  # set by the rule when it differs from the taxonomy default
    link_strength: str = "Strong"
    priority: str = ""
    priority_rule: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    def to_dict(self):
        return asdict(self)
