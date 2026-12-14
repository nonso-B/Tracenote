"""Runs stages S1 to S6 for one encounter."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import config, extract, ingest, link, prioritize
from .detect import DetectContext, run_rules
from .models import Claim, EvidenceLink, Flag


@dataclass
class Result:
    encounter: ingest.Encounter
    note_claims: list[Claim]
    source_claims: list[Claim]
    links: list[EvidenceLink]
    flags: list[Flag]
    checked: list[str]
    not_checked: list[str]
    settings: dict = field(repr=False, default_factory=dict)

    @property
    def claims_by_id(self) -> dict[str, Claim]:
        return {c.claim_id: c for c in self.note_claims + self.source_claims}


def run_encounter(folder: str | Path, note_file: str = "note_reference.json", settings: dict | None = None) -> Result:
    return run(ingest.load_encounter(folder, note_file), settings)        # S1


def run(enc: ingest.Encounter, settings: dict | None = None) -> Result:
    settings = settings or config.load()
    extract.reset_ids()
    note_claims = extract.extract_note(enc.note)                           # S2 + S3
    source_claims = extract.extract_transcript(enc.transcript) + extract.extract_record(enc.record)
    links = link.link_claims(note_claims, source_claims, settings)         # S4
    ctx = DetectContext(enc.note, note_claims, source_claims, links, settings, transcript_turns=enc.transcript.turns)
    flags, checked, not_checked = run_rules(ctx)                           # S5
    flags = prioritize.assign(flags, ctx.by_id)                            # S6
    return Result(enc, note_claims, source_claims, links, flags, checked, not_checked, settings)


def describe(result: Result) -> str:
    """Plain-text summary of one run, for the command line."""
    by_id = result.claims_by_id
    lines = [f"Encounter {result.encounter.encounter_id}  note {result.encounter.note.note_id}  (synthetic)",
             f"Note claims: {len(result.note_claims)}   Source facts: {len(result.source_claims)}   Flags: {len(result.flags)}", ""]
    for f in result.flags:
        lines.append(f"[{f.priority}] {f.error_type} {f.discrepancy_type}: {f.reason}")
        if f.claim_id:
            lines.append(f"      note:     \"{by_id[f.claim_id].text_span}\"  ({by_id[f.claim_id].origin_ref})")
        if f.source_claim_id:
            src = by_id[f.source_claim_id]
            lines.append(f"      evidence: \"{src.text_span}\"  ({src.origin_ref}, link {f.link_strength})")
        lines.append(f"      priority rule: {f.priority_rule}")
    if not result.flags:
        lines.append("No flags.")
    lines += ["", "Checked: " + (", ".join(result.checked) or "nothing")]
    if result.not_checked:
        lines.append("NOT CHECKED (rule not implemented yet): " + ", ".join(result.not_checked))
    lines.append("An unflagged note is not a verified note. The clinician remains responsible for the final note.")
    return "\n".join(lines)
