"""Medication checks: ET-02, ET-03, ET-05, ET-06 (T3 Section 4.3).

ET-05  Unsupported claim: a note medication in neither the transcript nor the record.
ET-02  Omission: a medication the sources confirm as current, absent from the note.
ET-03  Contradiction (changed medication): the note starts one drug where the
       encounter started a different one. One ET-03 flag replaces the ET-05 and
       ET-02 pair it would otherwise produce.
ET-06  Contradiction (status): same drug, but one side says stopped and the
       other says current.

A drug can be mentioned more than once on each side (taking it, then told to
stop it). The status that counts is the latest: a drug is stopped if any
mention on that side says stopped. The transcript takes precedence over the
record. Brand and generic names are already mapped to one ingredient, and
family members' medications are left out.
"""
from __future__ import annotations

from collections import defaultdict

from .base import DetectContext, make_flag, source_label


def _group(claims):
    by_subject = defaultdict(list)
    for c in claims:
        if c.attributed_to != "family member":
            by_subject[c.subject].append(c)
    return by_subject


def _stopped(mentions) -> bool:
    """Status of a drug on the source side: transcript first, record when the transcript is silent."""
    spoken = [m for m in mentions if m.origin == "transcript"]
    return any(m.status == "stopped" for m in (spoken or mentions))


def _pick(mentions, status=None):
    """The mention to show as evidence: a transcript one, with the given status when asked."""
    pool = [m for m in mentions if status is None or m.status == status] or mentions
    spoken = [m for m in pool if m.origin == "transcript"]
    return (spoken or pool)[-1]


def check(ctx: DetectContext):
    flags = []
    note = _group(ctx.note_of("medication"))
    source = _group(ctx.sources_of("medication"))

    unsupported = [s for s in note if s not in source]
    omitted = [s for s in source if s not in note and not _stopped(source[s])]

    # ET-03: a drug started in the note where a different drug was started in the encounter
    started_in_note = [s for s in unsupported if any(m.status == "started" for m in note[s])]
    started_in_source = [s for s in omitted if any(m.status == "started" for m in source[s])]
    for wrong, right in zip(started_in_note, started_in_source):
        claim, src = _pick(note[wrong], "started"), _pick(source[right], "started")
        flags.append(make_flag(
            ctx, "ET-03", "contradiction",
            f"Note starts {wrong}. {source_label(src)} starts {right}.", claim=claim, source=src))
        unsupported.remove(wrong)
        omitted.remove(right)

    for subject in unsupported:
        flags.append(make_flag(
            ctx, "ET-05", "unsupported claim",
            f"Note lists {subject}. It does not appear in the transcript or the record.",
            claim=note[subject][-1]))

    for subject in omitted:
        src = _pick(source[subject])
        flags.append(make_flag(
            ctx, "ET-02", "omission",
            f"{source_label(src)} states the patient takes {subject}. The note does not list it.", source=src))

    for subject in note:
        if subject not in source:
            continue
        note_stopped = any(m.status == "stopped" for m in note[subject])
        source_stopped = _stopped(source[subject])
        if note_stopped == source_stopped:
            continue
        src = _pick(source[subject], "stopped" if source_stopped else None)
        claim = _pick(note[subject], "stopped" if note_stopped else None)
        said = lambda stopped: "stopped" if stopped else "continuing"
        flags.append(make_flag(
            ctx, "ET-06", "contradiction",
            f"Note records {subject} as {said(note_stopped)}. {source_label(src)} states it is {said(source_stopped)}.",
            claim=claim, source=src))
    return flags
