"""S7 Review screen (P2 FR-13 to FR-16, T1 Section 9).

    streamlit run tracenote/review/app.py

Shows each flag with the note statement, the source evidence, the discrepancy
type, and the review priority. The reviewer records a decision. Nothing here
edits the note.
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tracenote import pipeline, store  # noqa: E402
from tracenote.ingest import IntakeError  # noqa: E402
from tracenote.models import ERROR_TYPES  # noqa: E402

DATA = ROOT / "data" / "synthetic"
COLORS = {"Critical": "#B42318", "High": "#C4620A", "Moderate": "#1F6FB2", "Low": "#667085"}

st.set_page_config(page_title="Tracenote review", layout="wide")
st.title("Tracenote review")
st.warning("Research prototype on synthetic data. Not a medical device and not in clinical use. "
           "The clinician remains responsible for the final note. Tracenote never changes the note.")

# ---- choose an encounter ----
versions = sorted(p.name for p in DATA.iterdir() if p.is_dir())
version = st.sidebar.selectbox("Test set version", versions)
encounters = sorted(p.name for p in (DATA / version).iterdir() if p.is_dir())
encounter = st.sidebar.selectbox("Encounter", encounters)
notes = sorted(p.name for p in (DATA / version / encounter).glob("note_*.json"))
note_file = st.sidebar.selectbox("Note version", notes)

try:
    result = pipeline.run_encounter(DATA / version / encounter, note_file)
except IntakeError as exc:
    st.error(f"Encounter rejected: {exc}")
    st.stop()

conn = store.connect(ROOT / "tracenote.db")
store.save_result(conn, result)
claims = result.claims_by_id
note = result.encounter.note

st.sidebar.markdown(f"**Checked:** {', '.join(result.checked) or 'nothing'}")
if result.not_checked:
    st.sidebar.error("Not checked (rule not implemented yet): " + ", ".join(result.not_checked))
st.sidebar.caption("An unflagged note is not a verified note.")


def highlight(text: str, start, end) -> str:
    if start is None or end is None:
        return html.escape(text)
    return (html.escape(text[:start]) + "<mark style='background:#FFE58F'>" + html.escape(text[start:end])
            + "</mark>" + html.escape(text[end:]))


left, center, right = st.columns([1.1, 1.5, 1.4])

# ---- flag list ----
with left:
    st.subheader(f"Flags ({len(result.flags)})")
    if not result.flags:
        st.info("No flags for this note.")
        st.stop()
    labels = [f"{f.priority} | {f.discrepancy_type} | {f.reason[:70]}" for f in result.flags]
    idx = st.radio("Ordered by review priority", range(len(labels)), format_func=lambda i: labels[i])
    flag = result.flags[idx]

claim = claims.get(flag.claim_id)
source = claims.get(flag.source_claim_id)

# ---- note view ----
with center:
    st.subheader("Draft note")
    for section in note.sections:
        st.markdown(f"**{section.section_name.title()}**")
        if claim and claim.origin_ref == section.section_id:
            body = highlight(section.text, claim.start_char, claim.end_char)
        else:
            body = html.escape(section.text)
        st.markdown(f"<div style='white-space:pre-wrap'>{body}</div>", unsafe_allow_html=True)
    if not claim:
        st.caption("Omission: the fact is in the source and has no matching statement in the note.")

# ---- evidence view ----
with right:
    st.subheader("Flag")
    color = COLORS[flag.priority]
    st.markdown(f"<span style='color:{color};font-weight:700'>{flag.priority}</span> &nbsp; "
                f"{flag.discrepancy_type} &nbsp; ({flag.error_type} {ERROR_TYPES[flag.error_type][0]})",
                unsafe_allow_html=True)
    st.write(flag.reason)
    st.caption(f"Priority rule: {flag.priority_rule}. Method: {flag.method}.")

    st.subheader("Source evidence")
    if source is None:
        st.info("No source evidence was found for this statement.")
    elif source.origin == "transcript":
        turn_id = int(source.origin_ref.split(":")[1])
        for t in result.encounter.transcript.turns:
            if abs(t.turn_id - turn_id) <= 1:
                body = highlight(t.text, source.start_char, source.end_char) if t.turn_id == turn_id else html.escape(t.text)
                st.markdown(f"<div><b>Turn {t.turn_id}, {t.speaker}:</b> {body}</div>", unsafe_allow_html=True)
        st.caption(f"Evidence link: {flag.link_strength}")
    else:
        st.markdown(f"**Record entry {source.origin_ref.split(':')[1]}:** {source.text_span}")
        st.caption(f"Evidence link: {flag.link_strength}")

    if claim:
        others = [l for l in result.links if l.claim_id == claim.claim_id and l.source_claim_id
                  and l.source_claim_id != flag.source_claim_id]
        if others:
            with st.expander("Other candidate evidence"):
                for l in others:
                    c = claims[l.source_claim_id]
                    st.write(f"{c.origin_ref}: \"{c.text_span}\" (score {l.link_score}, {l.link_strength})")

    st.subheader("Your decision")
    comment = st.text_input("Comment (optional)", key=f"comment-{flag.flag_id}")
    cols = st.columns(3)
    for col, decision in zip(cols, ("confirm error", "dismiss", "unsure")):
        if col.button(decision.capitalize(), key=f"{decision}-{flag.flag_id}"):
            store.save_decision(conn, note.note_id, flag.flag_id, decision, comment)
            st.success(f"Recorded: {decision}")
