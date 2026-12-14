"""Evaluation harness (P2 FR-17 to FR-19, T3 Section 7).

Runs the pipeline over every seeded note in a test set, matches flags to the
seeded errors, and computes recall, precision, and false positives per note,
overall and by error type, for Tracenote and for the baseline.

Explanation quality is a human rating (T3 Section 7.4) and is not computed here.
"""
from __future__ import annotations

import json
import statistics
import subprocess
import uuid
from pathlib import Path

from .. import config, pipeline, store
from ..models import ERROR_TYPES
from . import baseline


def _overlaps(a_start, a_end, b_start, b_end) -> bool:
    return None not in (a_start, a_end, b_start, b_end) and a_start < b_end and b_start < a_end


def _flag_matches(flag, seed, claims) -> bool:
    """True positive rule: same discrepancy type, and the same location in the note or the same source."""
    if flag.discrepancy_type != seed["discrepancy_type"]:
        return False
    claim = claims.get(flag.claim_id)
    if claim and claim.origin_ref == seed["section_id"] and _overlaps(claim.start_char, claim.end_char,
                                                                       seed["start_char"], seed["end_char"]):
        return True
    source = claims.get(flag.source_claim_id)
    return bool(source and seed["source_ref"] and source.origin_ref == seed["source_ref"])


def _code_version() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              cwd=config.ROOT, timeout=5).stdout.strip() or "uncommitted"
    except Exception:
        return "uncommitted"


def _score(tp: int, flags: int, seeds: int, fp_per_note: list[int]) -> dict:
    return {"seeded_errors": seeds, "flags": flags, "true_positives": tp,
            "recall": round(tp / seeds, 3) if seeds else None,
            "precision": round(tp / flags, 3) if flags else None,
            "false_positives_per_note_median": statistics.median(fp_per_note) if fp_per_note else None,
            "false_positives_per_note_range": [min(fp_per_note), max(fp_per_note)] if fp_per_note else None}


def evaluate(test_set: str | Path, db_path: str | None = None) -> dict:
    settings = config.load()
    test_set = Path(test_set)
    folders = [d for d in sorted(test_set.iterdir()) if (d / "seeded_errors.json").exists()]
    by_type = {code: {"seeded": 0, "found": 0, "type_agreed": 0} for code in ERROR_TYPES}
    tn = {"tp": 0, "flags": 0, "fp": []}
    bl = {"tp": 0, "flags": 0, "fp": []}
    seeds_total, not_checked = 0, set()

    for folder in folders:
        seeds = json.loads((folder / "seeded_errors.json").read_text())
        result = pipeline.run_encounter(folder, "note_seeded.json", settings)
        claims = result.claims_by_id
        not_checked |= set(result.not_checked)
        seeds_total += len(seeds)

        matched_flags = set()
        for seed in seeds:
            by_type[seed["error_type"]]["seeded"] += 1
            hits = [f for f in result.flags if _flag_matches(f, seed, claims)]
            if hits:
                tn["tp"] += 1
                by_type[seed["error_type"]]["found"] += 1
                by_type[seed["error_type"]]["type_agreed"] += any(f.error_type == seed["error_type"] for f in hits)
                matched_flags |= {f.flag_id for f in hits}
        tn["flags"] += len(result.flags)
        tn["fp"].append(len(result.flags) - len(matched_flags))

        b_flags = baseline.flag_sentences(result.encounter, settings["baseline"]["overlap_cutoff"])
        b_matched = set()
        for seed in seeds:
            hits = [i for i, f in enumerate(b_flags) if f["section_id"] == seed["section_id"]
                    and _overlaps(f["start_char"], f["end_char"], seed["start_char"], seed["end_char"])]
            bl["tp"] += bool(hits)
            b_matched |= set(hits)
        bl["flags"] += len(b_flags)
        bl["fp"].append(len(b_flags) - len(b_matched))

    out = {
        "test_set_version": test_set.name, "notes": len(folders),
        "code_version": _code_version(), "config_version": settings["config_version"],
        "model_version": settings["language_model"]["adapter"],
        "rules_not_implemented": sorted(not_checked),
        "tracenote": _score(tn["tp"], tn["flags"], seeds_total, tn["fp"]),
        "baseline": _score(bl["tp"], bl["flags"], seeds_total, bl["fp"]),
        "by_error_type": by_type,
    }
    if db_path:
        conn = store.connect(db_path)
        for method in ("tracenote", "baseline"):
            metrics = dict(out[method], by_error_type=by_type if method == "tracenote" else None,
                           rules_not_implemented=out["rules_not_implemented"])
            store.save_eval_run(conn, uuid.uuid4().hex[:12], out["code_version"], out["config_version"],
                                out["model_version"], out["test_set_version"], method, metrics)
    return out


def report(out: dict) -> str:
    lines = [f"Evaluation on test set {out['test_set_version']}: {out['notes']} seeded notes",
             f"code {out['code_version']}  config {out['config_version']}  language model: {out['model_version']}", ""]
    if out["rules_not_implemented"]:
        lines += ["INCOMPLETE RUN. Rules not implemented yet: " + ", ".join(out["rules_not_implemented"]),
                  "These figures check that the harness works. They are not results and must not be reported.", ""]
    elif out["notes"] < 50:
        lines += [f"DEVELOPMENT RUN on {out['notes']} notes. The rules were written against these notes, so these",
                  "figures show the rules do what they were written to do. They are not evaluation results and must",
                  "not be reported as performance. Reported results come from the held-out set (T3 Section 7.1).", ""]
    for method in ("tracenote", "baseline"):
        m = out[method]
        lines.append(f"{method:10s} recall {m['recall']}  precision {m['precision']}  "
                     f"false positives per note (median) {m['false_positives_per_note_median']}  "
                     f"[{m['true_positives']} of {m['seeded_errors']} seeded errors found, {m['flags']} flags]")
    lines += ["", "By error type (Tracenote): seeded / found / error type agreed"]
    for code, row in out["by_error_type"].items():
        if row["seeded"]:
            lines.append(f"  {code} {ERROR_TYPES[code][0]:42s} {row['seeded']} / {row['found']} / {row['type_agreed']}")
    lines += ["", "The baseline has no discrepancy types, so it is scored on location only.",
              "Explanation quality is a reviewer rating (T3 Section 7.4) and is recorded separately."]
    return "\n".join(lines)
