"""Builds seeded notes from scripted edits (T3 Section 7.1).

Each encounter folder holds note_reference.json and seed_edits.json. An edit
replaces original_text with seeded_text in one note section (an empty
seeded_text removes the text, which is how omissions are seeded). This tool
writes note_seeded.json and seeded_errors.json with the positions filled in.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..models import ERROR_TYPES, DISCREPANCY_TYPES, Note


def build_encounter(folder: Path) -> str:
    edits_path = folder / "seed_edits.json"
    if not edits_path.exists():
        return f"{folder.name}: no seed_edits.json, skipped"
    note = Note.model_validate(json.loads((folder / "note_reference.json").read_text()))
    edits = json.loads(edits_path.read_text())
    sections = {s.section_name: s for s in note.sections}
    pending = []
    for i, e in enumerate(edits, start=1):
        if e["error_type"] not in ERROR_TYPES or e["discrepancy_type"] not in DISCREPANCY_TYPES:
            raise ValueError(f"{folder.name} edit {i}: unknown error or discrepancy type")
        sec = sections[e["section_name"]]
        if sec.text.count(e["original_text"]) != 1:
            raise ValueError(f"{folder.name} edit {i}: original_text must occur exactly once in section {sec.section_name}")
        sec.text = sec.text.replace(e["original_text"], e["seeded_text"])
        pending.append((i, e, sec))
    # positions are computed after all edits, so they refer to the final seeded note
    seeds = []
    for i, e, sec in pending:
        if e["seeded_text"]:
            start = sec.text.index(e["seeded_text"])
            span = (start, start + len(e["seeded_text"]))
        else:
            span = (None, None)
        seeds.append({"seed_id": f"S{i:02d}", "note_id": f"{note.encounter_id}-seeded", "error_type": e["error_type"],
                      "discrepancy_type": e["discrepancy_type"], "section_id": sec.section_id,
                      "start_char": span[0], "end_char": span[1], "source_ref": e.get("source_ref", ""),
                      "original_text": e["original_text"], "seeded_text": e["seeded_text"]})
    note.note_id = f"{note.encounter_id}-seeded"
    note.note_kind = "seeded"
    (folder / "note_seeded.json").write_text(json.dumps(note.model_dump(), indent=2) + "\n")
    (folder / "seeded_errors.json").write_text(json.dumps(seeds, indent=2) + "\n")
    return f"{folder.name}: {len(seeds)} seeded errors"


def build_test_set(test_set: str | Path) -> list[str]:
    return [build_encounter(d) for d in sorted(Path(test_set).iterdir()) if d.is_dir()]
