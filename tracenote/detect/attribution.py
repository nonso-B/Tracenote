"""ET-10 Statement attributed to the wrong person (T3 Section 4.3). Version 0.1.

Scope: diagnoses in the note's assessment. A diagnosis recorded as the
patient's own is flagged when the record does not hold it and every transcript
sentence that mentions it is about a family member ("My father had a heart
attack"). Medications and findings attributed to the wrong person are not
checked yet.
"""
from __future__ import annotations

from ..extract.common import Context, attribution, make_claim
from ..normalize import content_words, sentences
from .base import DetectContext, make_flag, source_label
from .diagnosis import core_words, record_supports, word_found


def check(ctx: DetectContext):
    flags = []
    for claim in ctx.note_of("diagnosis"):
        if claim.attributed_to == "family member" or record_supports(claim, ctx):
            continue
        words = core_words(claim.subject)
        if not words:
            continue
        mentions = []   # (turn, start, end, sentence, about)
        for turn in ctx.transcript_turns:
            for start, end, sent in sentences(turn.text):
                if all(word_found(w, content_words(sent)) for w in words):
                    tctx = Context(ctx.note.encounter_id, "transcript", f"turn:{turn.turn_id}", speaker=turn.speaker)
                    about = "family member" if turn.speaker == "other" else attribution(tctx, sent)
                    mentions.append((tctx, start, end, sent, about))
        if not mentions or any(m[4] == "patient" for m in mentions):
            continue
        tctx, start, end, sent, _about = mentions[0]
        evidence = make_claim(tctx, "diagnosis", sent, claim.subject, claim.subject, start, end,
                              "attribution/0.1", attributed_to="family member")
        ctx.add_source(evidence)
        flags.append(make_flag(
            ctx, "ET-10", "contradiction",
            f"Note records {claim.text_span.lower()} as the patient's own. {source_label(evidence)} states it about a family member.",
            claim=claim, source=evidence))
    return flags
