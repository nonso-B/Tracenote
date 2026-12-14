"""S1 Ingest and validate (P2 FR-01 to FR-03)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from .models import Note, Record, Transcript


class IntakeError(Exception):
    """The encounter was rejected. The message says why."""


@dataclass
class Encounter:
    transcript: Transcript
    record: Record
    note: Note
    hashes: dict

    @property
    def encounter_id(self) -> str:
        return self.transcript.encounter_id


def _load(path: Path, model, label: str):
    if not path.exists():
        raise IntakeError(f"{label} file is missing: {path.name}")
    raw = path.read_bytes()
    try:
        obj = model.model_validate(json.loads(raw))
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first["loc"])
        raise IntakeError(f"{label}: field '{where}' is missing or malformed ({first['msg']})") from exc
    except json.JSONDecodeError as exc:
        raise IntakeError(f"{label}: not valid JSON ({exc})") from exc
    return obj, hashlib.sha256(raw).hexdigest()


def _check(transcript, record, note, hashes) -> Encounter:
    # FR-03: synthetic data only.
    for label, obj in (("transcript", transcript), ("record", record), ("note", note)):
        if obj.is_synthetic is not True:
            raise IntakeError(f"{label} is not marked synthetic. Tracenote processes synthetic data only.")
    # Encounter-level linking (T1 Section 5).
    if not (transcript.encounter_id == record.encounter_id == note.encounter_id):
        raise IntakeError("the three inputs do not share one encounter_id")
    if transcript.patient_id != record.patient_id:
        raise IntakeError("transcript and record carry different patient_id values")
    return Encounter(transcript, record, note, hashes)


def load_encounter(folder: str | Path, note_file: str = "note_reference.json") -> Encounter:
    folder = Path(folder)
    transcript, h_t = _load(folder / "transcript.json", Transcript, "transcript")
    record, h_r = _load(folder / "record.json", Record, "record")
    note, h_n = _load(folder / note_file, Note, "note")
    return _check(transcript, record, note, {"transcript": h_t, "record": h_r, "note": h_n})


def from_objects(transcript: dict, record: dict, note: dict) -> Encounter:
    """The same intake rules for data already in memory (used by the website)."""
    parsed, hashes = [], {}
    for label, model, body in (("transcript", Transcript, transcript), ("record", Record, record), ("note", Note, note)):
        try:
            parsed.append(model.model_validate(body))
        except ValidationError as exc:
            first = exc.errors()[0]
            where = ".".join(str(p) for p in first["loc"])
            raise IntakeError(f"{label}: field '{where}' is missing or malformed ({first['msg']})") from exc
        hashes[label] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return _check(*parsed, hashes)
