"""Baseline method (T3 Section 7.3): sentence-level word-overlap check.

Flags any note sentence whose content words overlap too little with the source
text. It has no claims, categories, or error types, so it is scored on location only.
"""
from __future__ import annotations

from ..ingest import Encounter
from ..normalize import content_words, sentences


def flag_sentences(enc: Encounter, cutoff: float) -> list[dict]:
    source_words = set()
    for t in enc.transcript.turns:
        source_words |= content_words(t.text)
    rec = enc.record
    for entry in rec.allergies + rec.medications + rec.conditions + rec.observations:
        source_words |= content_words(" ".join(str(v) for v in entry.model_dump().values() if v is not None))
    flags = []
    for section in enc.note.sections:
        for start, end, sent in sentences(section.text):
            words = content_words(sent)
            if len(words) < 2:
                continue
            if len(words & source_words) / len(words) < cutoff:
                flags.append({"section_id": section.section_id, "start_char": start, "end_char": end, "text": sent})
    return flags
