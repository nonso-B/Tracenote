# Tracenote

A vendor-neutral verification layer for AI-generated clinical notes.

Tracenote compares a draft AI note with its source encounter transcript and structured record excerpt, and flags contradictions, omissions, unsupported claims, and altered values for clinician review. Every flag carries the source evidence. Tracenote never changes the note.

**Status: research prototype, version 0.1, in progress.** It runs on synthetic encounters only. It is not a medical device, is not in clinical use, and makes no claim of clinical performance.

## Setup

Requires Python 3.11 or later.

```
pip install -r requirements.txt
python -m pytest
```

## Use

```
python -m tracenote run data/synthetic/v0.1/ENC-0001 --note note_seeded.json
python -m tracenote evaluate data/synthetic/v0.1
streamlit run tracenote/review/app.py
```

`run` checks one encounter and prints its flags. `evaluate` runs the whole test set against the seeded errors and the baseline. The Streamlit command opens the review screen.

## What is built and what is not

| Part | State |
|---|---|
| Intake and validation, synthetic-only rule (S1) | Built |
| Normalization: drug names, units, frequencies (S2) | Built, with a starter drug table |
| Claim extraction in six categories (S3) | Built. Diagnosis extraction is rule-only |
| Evidence linking (S4) | Built: subject match and word overlap. Sentence embeddings not yet added |
| Measurement check, ET-09 | Built |
| Negative finding check, ET-08 | Built |
| Dosage check, ET-04 | Built |
| Allergy checks, ET-01 and ET-05 | Built |
| Medication checks, ET-02, ET-03, ET-05, ET-06 | Built |
| Diagnosis check, ET-07 | Built, rules only: record match and word match with a small synonym table. Language-model judgment not yet added |
| Attribution check, ET-10 | Built for diagnoses only |
| Review priority rules (S6) | Built |
| Review screen (S7) | Built |
| Storage, evaluation harness, baseline | Built |
| Test set | 5 authored starter encounters of the 50-encounter development set |

All ten error types have a check. The rules were written against the five starter encounters, so catching every planted error in them shows the rules work as designed. It is not a measure of accuracy. The evaluation harness labels any run on fewer than 50 notes a development run, and those figures are not results. Reported results come from a held-out set the rules were not written against (T3 Section 7.1).

## Project website

`site/index.html` is the project website, with a demo that visitors can use. It is one self-contained file, so it can be hosted on any static host, such as GitHub Pages.

```
python tools/build_site.py
```

rebuilds it from `site/template.html`. The demo is not a second implementation. The script runs the pipeline on every encounter in the test set and stores the results in the page, and it packs the pipeline's Python source into the page as well. When a visitor edits a note and presses "Check my changes", that same code runs in their browser through Pyodide. Rerun the script after changing a rule or adding encounters.

Visitors can edit the note of a built-in synthetic visit. They cannot upload anything or change the conversation, and nothing they type leaves their browser. Set the project's contact address in the `SITE` line near the end of `site/template.html`.

`DEPLOY.md` has the steps for GitHub, Netlify (the website), and Streamlit Community Cloud (the review screen).

## Writing a rule

Each file in `tracenote/detect/` opens with the specification of its rule, taken from T3, and exposes `check(ctx)`, which returns a list of flags built with `make_flag`. To change a rule or add one, edit its file and add a case to `tests/test_rules.py`. Each test also requires that the rule raises nothing on the clean reference notes.

## Adding encounters

An encounter is a folder with `transcript.json`, `record.json`, `note_reference.json`, and `seed_edits.json`. `seed_edits.json` lists scripted edits that place known errors in the note. Then:

```
python -m tracenote seed data/synthetic/v0.1
```

writes `note_seeded.json` and `seeded_errors.json` with positions filled in. About one note in five should have no edits, so false flags on clean notes can be measured. Field definitions are in T2.

## Data rules

- Synthetic or properly licensed public data only. Intake rejects anything not marked synthetic.
- Every dataset and vocabulary is entered in `data/synthetic/LICENSE_LOG.md` before it is used.
- No real patient information and no employer data, anywhere in this repository.

## Layout

```
tracenote/ingest.py, normalize.py     S1, S2
tracenote/extract/                    S3, one module per category
tracenote/link.py                     S4
tracenote/detect/                     S5, one module per check
tracenote/prioritize.py               S6
tracenote/review/app.py               S7
tracenote/adapters/lm.py              the single language-model interface
tracenote/evaluate/                   harness, baseline, seeding tool
tracenote/store.py                    SQLite storage
tracenote/web.py                      one entry point shared by the site build and the in-browser checker
site/                                 the project website (template and built page)
config/settings.toml                  thresholds, versioned
data/synthetic/                       test set versions and the license log
tests/                                unit tests
docs/                                 design documents P1, P2, T1, T2, T3
```
