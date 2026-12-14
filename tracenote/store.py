"""SQLite storage (T1 Section 8). One file holds the whole run history."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS encounter (encounter_id TEXT, note_id TEXT, patient_id TEXT, is_synthetic INTEGER,
    hash_transcript TEXT, hash_record TEXT, hash_note TEXT, processed_at TEXT, PRIMARY KEY (encounter_id, note_id));
CREATE TABLE IF NOT EXISTS transcript_turn (encounter_id TEXT, turn_id INTEGER, speaker TEXT, speaker_detail TEXT, text TEXT,
    PRIMARY KEY (encounter_id, turn_id));
CREATE TABLE IF NOT EXISTS record_entry (encounter_id TEXT, entry_id TEXT, kind TEXT, body TEXT, PRIMARY KEY (encounter_id, entry_id));
CREATE TABLE IF NOT EXISTS note_section (note_id TEXT, section_id TEXT, section_name TEXT, text TEXT, PRIMARY KEY (note_id, section_id));
CREATE TABLE IF NOT EXISTS claim (note_id TEXT, claim_id TEXT, encounter_id TEXT, origin TEXT, origin_ref TEXT, category TEXT,
    text_span TEXT, subject TEXT, normalized_value TEXT, start_char INTEGER, end_char INTEGER, polarity TEXT, status TEXT,
    attributed_to TEXT, parent_claim_id TEXT, speaker TEXT, extractor TEXT, PRIMARY KEY (note_id, claim_id));
CREATE TABLE IF NOT EXISTS evidence_link (note_id TEXT, link_id TEXT, claim_id TEXT, source_claim_id TEXT, rank INTEGER,
    link_score REAL, link_strength TEXT, PRIMARY KEY (note_id, link_id));
CREATE TABLE IF NOT EXISTS flag (flag_id TEXT, encounter_id TEXT, note_id TEXT, claim_id TEXT, source_claim_id TEXT,
    discrepancy_type TEXT, error_type TEXT, priority TEXT, priority_rule TEXT, reason TEXT, method TEXT, link_strength TEXT,
    created_at TEXT, PRIMARY KEY (note_id, flag_id));
CREATE TABLE IF NOT EXISTS review_decision (decision_id INTEGER PRIMARY KEY AUTOINCREMENT, note_id TEXT, flag_id TEXT,
    decision TEXT, comment TEXT, reviewer_role TEXT, decided_at TEXT);
CREATE TABLE IF NOT EXISTS seeded_error (seed_id TEXT, note_id TEXT, error_type TEXT, discrepancy_type TEXT, section_id TEXT,
    start_char INTEGER, end_char INTEGER, source_ref TEXT, original_text TEXT, seeded_text TEXT, PRIMARY KEY (note_id, seed_id));
CREATE TABLE IF NOT EXISTS eval_run (run_id TEXT PRIMARY KEY, run_at TEXT, code_version TEXT, config_version TEXT,
    model_version TEXT, test_set_version TEXT, method_name TEXT, metrics TEXT);
"""


def connect(path: str | Path = "tracenote.db") -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.executescript(SCHEMA)
    return conn


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_result(conn: sqlite3.Connection, result) -> None:
    """Store one pipeline result. Rerunning the same note replaces its earlier rows."""
    enc, note = result.encounter, result.encounter.note
    for table in ("claim", "evidence_link", "flag", "note_section"):
        conn.execute(f"DELETE FROM {table} WHERE note_id = ?", (note.note_id,))
    conn.execute("INSERT OR REPLACE INTO encounter VALUES (?,?,?,?,?,?,?,?)",
                 (enc.encounter_id, note.note_id, enc.transcript.patient_id, 1, enc.hashes["transcript"],
                  enc.hashes["record"], enc.hashes["note"], now()))
    conn.executemany("INSERT OR REPLACE INTO transcript_turn VALUES (?,?,?,?,?)",
                     [(enc.encounter_id, t.turn_id, t.speaker, t.speaker_detail, t.text) for t in enc.transcript.turns])
    rec = enc.record
    entries = [(k, e) for k, group in (("allergy", rec.allergies), ("medication", rec.medications),
                                       ("condition", rec.conditions), ("observation", rec.observations)) for e in group]
    conn.executemany("INSERT OR REPLACE INTO record_entry VALUES (?,?,?,?)",
                     [(enc.encounter_id, e.entry_id, k, e.model_dump_json()) for k, e in entries])
    conn.executemany("INSERT INTO note_section VALUES (?,?,?,?)",
                     [(note.note_id, s.section_id, s.section_name, s.text) for s in note.sections])
    conn.executemany("INSERT INTO claim VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        (note.note_id, c.claim_id, c.encounter_id, c.origin, c.origin_ref, c.category, c.text_span, c.subject,
         c.normalized_value, c.start_char, c.end_char, c.polarity, c.status, c.attributed_to, c.parent_claim_id,
         c.speaker, c.extractor) for c in result.note_claims + result.source_claims])
    conn.executemany("INSERT INTO evidence_link VALUES (?,?,?,?,?,?,?)", [
        (note.note_id, l.link_id, l.claim_id, l.source_claim_id, l.rank, l.link_score, l.link_strength) for l in result.links])
    conn.executemany("INSERT INTO flag VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        (f.flag_id, f.encounter_id, f.note_id, f.claim_id, f.source_claim_id, f.discrepancy_type, f.error_type,
         f.priority, f.priority_rule, f.reason, f.method, f.link_strength, f.created_at) for f in result.flags])
    conn.commit()


def save_decision(conn, note_id: str, flag_id: str, decision: str, comment: str = "", reviewer_role: str = "reviewer"):
    if decision not in ("confirm error", "dismiss", "unsure"):
        raise ValueError(decision)
    conn.execute("INSERT INTO review_decision (note_id, flag_id, decision, comment, reviewer_role, decided_at) VALUES (?,?,?,?,?,?)",
                 (note_id, flag_id, decision, comment, reviewer_role, now()))
    conn.commit()


def save_eval_run(conn, run_id, code_version, config_version, model_version, test_set_version, method_name, metrics: dict):
    conn.execute("INSERT OR REPLACE INTO eval_run VALUES (?,?,?,?,?,?,?,?)",
                 (run_id, now(), code_version, config_version, model_version, test_set_version, method_name, json.dumps(metrics)))
    conn.commit()
