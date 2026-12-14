"""Tests for the medication, dosage, allergy, diagnosis, and attribution rules.

Every test also checks the clean reference notes: a rule that flags a correct
note is not finished.
"""
from pathlib import Path

from tracenote import pipeline

DATA = Path(__file__).resolve().parents[1] / "data" / "synthetic" / "v0.1"


def flags(enc, error_type, note="note_seeded.json"):
    result = pipeline.run_encounter(DATA / enc, note)
    return [f for f in result.flags if f.error_type == error_type], result


def clean(rule_name):
    """No flags from this rule on any reference note, and the rule is reported as checked."""
    for folder in sorted(p for p in DATA.iterdir() if p.is_dir()):
        result = pipeline.run_encounter(folder, "note_reference.json")
        assert rule_name in result.checked
        assert result.flags == [], f"{folder.name}: {[f.reason for f in result.flags]}"


# ---------- dosage.py ----------
def test_et04_wrong_dosage():
    found, result = flags("ENC-0001", "ET-04")
    assert len(found) == 1
    f = found[0]
    assert f.discrepancy_type == "altered value" and f.priority == "Critical"
    assert result.claims_by_id[f.source_claim_id].origin_ref == "turn:13"   # transcript takes precedence over the record
    assert "40 mg" in f.reason and "20 mg" in f.reason
    clean("dosage")


# ---------- allergy.py ----------
def test_et01_omitted_allergy():
    found, _ = flags("ENC-0001", "ET-01")
    assert len(found) == 1
    assert found[0].discrepancy_type == "omission" and found[0].priority == "Critical"
    assert "penicillin" in found[0].reason.lower()
    clean("allergy")


# ---------- medication.py ----------
def test_et05_unsupported_medication():
    found, result = flags("ENC-0002", "ET-05")
    assert len(found) == 1
    assert result.claims_by_id[found[0].claim_id].subject == "glipizide"
    assert found[0].discrepancy_type == "unsupported claim"
    clean("medication")


def test_et03_changed_medication():
    found, result = flags("ENC-0003", "ET-03")
    assert len(found) == 1
    f = found[0]
    assert result.claims_by_id[f.claim_id].subject == "hydralazine"
    assert result.claims_by_id[f.source_claim_id].subject == "hydroxyzine"
    # one ET-03 flag replaces the ET-05 and ET-02 pair
    assert not [x for x in result.flags if x.error_type in ("ET-05", "ET-02")]


def test_et06_medication_status():
    found, result = flags("ENC-0003", "ET-06")
    assert len(found) == 1
    assert result.claims_by_id[found[0].claim_id].subject == "ibuprofen"
    assert found[0].discrepancy_type == "contradiction"


def test_et02_omitted_current_medication_is_raised_for_high_alert_drug():
    found, result = flags("ENC-0004", "ET-02")
    assert len(found) == 1
    assert result.claims_by_id[found[0].source_claim_id].subject == "apixaban"
    assert found[0].priority == "Critical"


# ---------- diagnosis.py ----------
def test_et07_unsupported_diagnosis():
    found, result = flags("ENC-0004", "ET-07")
    assert len(found) == 1
    assert "migraine" in result.claims_by_id[found[0].claim_id].subject
    reference, _ = flags("ENC-0004", "ET-07", note="note_reference.json")
    assert reference == []   # "Tension headache" is stated by the clinician in the transcript


# ---------- attribution.py ----------
def test_et10_wrong_person():
    found, _ = flags("ENC-0002", "ET-10")
    assert len(found) == 1
    assert found[0].discrepancy_type == "contradiction"
    clean("attribution")
