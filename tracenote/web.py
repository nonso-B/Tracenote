"""One entry point for the website.

check() runs the full pipeline on one visit and returns plain data the site can
draw. The same function is used twice:
  - by tools/build_site.py, to store the results for the built-in visits, and
  - inside the visitor's browser (through Pyodide), when they edit a note and
    press "Check my changes".
So the site never has a second implementation of the checks.
"""
from __future__ import annotations

import json

from . import ingest, pipeline


def check(transcript: dict, record: dict, note: dict, seeds: list | None = None) -> dict:
    enc = ingest.from_objects(transcript, record, note)
    result = pipeline.run(enc)
    claims = result.claims_by_id
    flags = []
    for f in result.flags:
        claim, src = claims.get(f.claim_id), claims.get(f.source_claim_id)
        flags.append({
            "id": f.flag_id, "priority": f.priority, "type": f.discrepancy_type, "error": f.error_type,
            "reason": f.reason, "rule": f.priority_rule, "method": f.method, "link": f.link_strength,
            "note": {"sec": claim.origin_ref, "a": claim.start_char, "b": claim.end_char} if claim else None,
            "src": {"ref": src.origin_ref, "a": src.start_char, "b": src.end_char, "text": src.text_span} if src else None,
        })
    planted = []
    if seeds:
        from .evaluate.harness import _flag_matches
        planted = [{"error": s["error_type"], "type": s["discrepancy_type"], "sec": s["section_id"],
                    "was": s["original_text"].strip(), "now": s["seeded_text"].strip(),
                    "caught": any(_flag_matches(f, s, claims) for f in result.flags)} for s in seeds]
    return {"sections": [s.model_dump() for s in enc.note.sections], "flags": flags, "planted": planted,
            "claims": len(result.note_claims), "facts": len(result.source_claims),
            "checked": result.checked, "not_checked": result.not_checked}


def check_json(payload: str) -> str:
    """Browser entry point: JSON in, JSON out. An intake problem comes back as {"error": "..."}."""
    data = json.loads(payload)
    try:
        return json.dumps(check(data["transcript"], data["record"], data["note"]))
    except ingest.IntakeError as exc:
        return json.dumps({"error": str(exc)})
