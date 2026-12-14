"""Tests for the parts built in the scaffold: intake, extraction, linking, priority,
the measurement and negative-finding rules, storage, and the evaluation harness."""
import json
import shutil
from pathlib import Path

import pytest

from tracenote import config, pipeline, prioritize, store
from tracenote.adapters.lm import quote_exists
from tracenote.evaluate import harness
from tracenote.extract import allergy, measurement, medication, negative_finding
from tracenote.extract.common import Context
from tracenote.ingest import IntakeError, load_encounter
from tracenote.models import Claim, Flag
from tracenote.normalize import dose_value, frequency_per_day

DATA = Path(__file__).resolve().parents[1] / "data" / "synthetic" / "v0.1"
ENCOUNTERS = sorted(p.name for p in DATA.iterdir() if p.is_dir())


def ctx(**kw):
    return Context("ENC-T", kw.pop("origin", "note"), kw.pop("ref", "sec-1"), **kw)


# ---------- S1 intake ----------
def test_rejects_non_synthetic(tmp_path):
    shutil.copytree(DATA / "ENC-0001", tmp_path / "e")
    path = tmp_path / "e" / "transcript.json"
    body = json.loads(path.read_text())
    body["is_synthetic"] = False
    path.write_text(json.dumps(body))
    with pytest.raises(IntakeError, match="synthetic"):
        load_encounter(tmp_path / "e")


def test_rejects_missing_field(tmp_path):
    shutil.copytree(DATA / "ENC-0001", tmp_path / "e")
    path = tmp_path / "e" / "record.json"
    body = json.loads(path.read_text())
    del body["patient_id"]
    path.write_text(json.dumps(body))
    with pytest.raises(IntakeError, match="patient_id"):
        load_encounter(tmp_path / "e")


# ---------- S2 normalization ----------
def test_equivalent_frequency_wording_matches():
    assert frequency_per_day("twice daily") == frequency_per_day("every 12 hours") == 2
    assert dose_value(25, "mg", 1) == dose_value(25.0, "milligrams", 1)


# ---------- S3 extraction ----------
def test_medication_brand_maps_to_ingredient_with_dose():
    claims = medication.extract("Continue Lipitor 20 mg at bedtime.", ctx())
    assert [(c.category, c.subject) for c in claims] == [("medication", "atorvastatin"), ("dosage", "atorvastatin")]
    assert claims[1].normalized_value == "20 mg|1/day"


def test_dose_change_takes_the_new_dose():
    claims = medication.extract("Increase lisinopril from 10 mg to 20 mg once daily.", ctx())
    assert claims[1].normalized_value == "20 mg|1/day"


def test_status_word_applies_to_the_next_drug_only():
    claims = medication.extract("Stop ibuprofen and continue warfarin.", ctx())
    assert {c.subject: c.status for c in claims} == {"ibuprofen": "stopped", "warfarin": "active"}


def test_drug_in_allergy_statement_is_not_a_medication():
    assert medication.extract("Patient is allergic to penicillin.", ctx()) == []
    found = allergy.extract("Patient is allergic to penicillin.", ctx())
    assert [c.subject for c in found] == ["penicillin"]


def test_no_known_allergies():
    found = allergy.extract("No known drug allergies.", ctx(section_name="allergies"))
    assert [c.subject for c in found] == ["none"]


def test_blood_pressure_splits_into_two_values():
    found = measurement.extract("Blood pressure 148/92. Heart rate 76.", ctx())
    assert {c.subject: c.normalized_value for c in found} == {"bp_systolic": "148", "bp_diastolic": "92", "heart_rate": "76"}
    spoken = measurement.extract("Your blood pressure today is 148 over 92.", ctx(origin="transcript", ref="turn:1"))
    assert [c.normalized_value for c in spoken] == ["148", "92"]


def test_negation_and_question_answer():
    note = negative_finding.extract("Denies chest pain and dizziness. Reports cough.", ctx())
    assert {c.subject: c.polarity for c in note} == {"chest pain": "absent", "dizziness": "absent", "cough": "present"}
    answer = negative_finding.extract("No.", ctx(origin="transcript", ref="turn:4", speaker="patient", prev_question="Any chest pain?"))
    assert [(c.subject, c.polarity) for c in answer] == [("chest pain", "absent")]


# ---------- S4 to S6 on the test set ----------
@pytest.mark.parametrize("enc", ENCOUNTERS)
def test_reference_notes_raise_no_flags(enc):
    result = pipeline.run_encounter(DATA / enc, "note_reference.json")
    assert result.flags == []


def test_every_note_claim_has_a_link_record():
    result = pipeline.run_encounter(DATA / "ENC-0001", "note_reference.json")
    linked = {l.claim_id for l in result.links}
    assert all(c.claim_id in linked for c in result.note_claims)


def test_altered_measurement_is_flagged_with_evidence():
    result = pipeline.run_encounter(DATA / "ENC-0001", "note_seeded.json")
    flags = [f for f in result.flags if f.error_type == "ET-09"]
    assert flags and all(f.discrepancy_type == "altered value" and f.source_claim_id for f in flags)
    assert "148" in flags[0].reason and "128" in flags[0].reason


def test_reversed_negative_finding_is_a_high_contradiction():
    result = pipeline.run_encounter(DATA / "ENC-0002", "note_seeded.json")
    flags = [f for f in result.flags if f.error_type == "ET-08"]
    assert [(f.discrepancy_type, f.priority) for f in flags] == [("contradiction", "High")]


def test_dropped_negative_finding_is_a_moderate_omission():
    result = pipeline.run_encounter(DATA / "ENC-0003", "note_seeded.json")
    flags = [f for f in result.flags if f.error_type == "ET-08"]
    assert [(f.discrepancy_type, f.priority) for f in flags] == [("omission", "Moderate")]
    assert flags[0].claim_id is None and flags[0].source_claim_id


def test_unimplemented_rules_are_reported_not_skipped():
    result = pipeline.run_encounter(DATA / "ENC-0001", "note_reference.json")
    assert set(result.checked) | set(result.not_checked) == {
        "medication", "dosage", "allergy", "diagnosis", "measurement", "negative finding", "attribution"}
    assert "Checked:" in pipeline.describe(result)


# ---------- S6 priority rules ----------
def _flag(error_type, link_strength="Strong", claim_id="C1"):
    return Flag("F1", "E", "N", claim_id, None, "altered value", error_type, "r", link_strength=link_strength)


def _claim(subject):
    return Claim("C1", "E", "note", "sec-1", "dosage", "x", subject, "v")


def test_priority_rules():
    plain = {"C1": _claim("lisinopril")}
    assert prioritize.assign([_flag("ET-04")], plain)[0].priority == "Critical"
    assert prioritize.assign([_flag("ET-04", "Weak")], plain)[0].priority == "High"      # floor for Critical types
    assert prioritize.assign([_flag("ET-09", "Weak")], plain)[0].priority == "Moderate"
    assert prioritize.assign([_flag("ET-10", "Weak")], plain)[0].priority == "Low"
    assert prioritize.assign([_flag("ET-06")], {"C1": _claim("warfarin")})[0].priority == "Critical"  # high-alert


# ---------- adapter safeguard, storage, harness ----------
def test_quoted_evidence_must_exist_in_source():
    assert quote_exists("blood pressure is 148", "Your blood  pressure is 148 over 92.")
    assert not quote_exists("blood pressure is 128", "Your blood pressure is 148 over 92.")
    assert not quote_exists(None, "anything")


def test_store_round_trip(tmp_path):
    result = pipeline.run_encounter(DATA / "ENC-0001", "note_seeded.json")
    conn = store.connect(tmp_path / "t.db")
    store.save_result(conn, result)
    store.save_result(conn, result)  # rerun replaces, does not duplicate
    assert conn.execute("SELECT COUNT(*) FROM flag").fetchone()[0] == len(result.flags)
    store.save_decision(conn, result.encounter.note.note_id, result.flags[0].flag_id, "confirm error", "checked")
    assert conn.execute("SELECT decision FROM review_decision").fetchone()[0] == "confirm error"
    with pytest.raises(ValueError):
        store.save_decision(conn, "n", "f", "delete the note")


def test_harness_runs_and_marks_incomplete(tmp_path):
    out = harness.evaluate(DATA, db_path=str(tmp_path / "e.db"))
    assert out["notes"] == len(ENCOUNTERS)
    assert out["tracenote"]["seeded_errors"] == sum(v["seeded"] for v in out["by_error_type"].values())
    assert out["by_error_type"]["ET-09"]["found"] == out["by_error_type"]["ET-09"]["seeded"]
    if out["rules_not_implemented"]:
        assert "INCOMPLETE RUN" in harness.report(out)


def test_settings_load():
    s = config.load()
    assert s["link"]["strong_threshold"] > s["link"]["weak_threshold"]
