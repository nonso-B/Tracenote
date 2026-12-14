"""Builds the project website (site/index.html).

    python tools/build_site.py

The site does not have its own copy of the checks. This script
  1. runs the Tracenote pipeline (tracenote.web.check) on every visit in the
     test set, for the clean note and the note with planted errors, and stores
     the results in the page, so the demo works the moment it opens; and
  2. packs the pipeline's Python source into the page, so that when a visitor
     edits a note, the same code runs in their browser (through Pyodide) and
     checks their changes. Nothing they type leaves their computer.

Rerun it after changing a rule or adding visits.
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tracenote import __version__, web  # noqa: E402
from tracenote.evaluate import harness  # noqa: E402
from tracenote.models import ERROR_TYPES  # noqa: E402

TEST_SET = ROOT / "data" / "synthetic" / "v0.1"
TEMPLATE = ROOT / "site" / "template.html"
OUT = ROOT / "site" / "index.html"

# which rule modules must be running for an error type to count as checked
RULES_FOR = {"ET-01": ["allergy"], "ET-02": ["medication"], "ET-03": ["medication"], "ET-04": ["dosage"],
             "ET-05": ["medication", "allergy"], "ET-06": ["medication"], "ET-07": ["diagnosis"],
             "ET-08": ["negative finding"], "ET-09": ["measurement"], "ET-10": ["attribution"]}

# the parts of the package the browser needs: everything the pipeline imports, nothing else
BROWSER_SOURCES = ["tracenote/__init__.py", "tracenote/models.py", "tracenote/normalize.py", "tracenote/config.py",
                   "tracenote/ingest.py", "tracenote/link.py", "tracenote/prioritize.py", "tracenote/pipeline.py",
                   "tracenote/web.py", "config/settings.toml"]
BROWSER_SOURCES += sorted(str(p.relative_to(ROOT)) for d in ("extract", "detect")
                          for p in (ROOT / "tracenote" / d).glob("*.py"))


def load(path: Path):
    return json.loads(path.read_text())


def main():
    encounters, checked, not_checked = [], set(), set()
    for folder in sorted(p for p in TEST_SET.iterdir() if p.is_dir()):
        transcript, record = load(folder / "transcript.json"), load(folder / "record.json")
        notes = {"reference": web.check(transcript, record, load(folder / "note_reference.json")),
                 "seeded": web.check(transcript, record, load(folder / "note_seeded.json"),
                                     load(folder / "seeded_errors.json"))}
        checked |= set(notes["seeded"]["checked"])
        not_checked |= set(notes["seeded"]["not_checked"])
        encounters.append({"id": transcript["encounter_id"], "kind": transcript["encounter_type"],
                           "turns": transcript["turns"], "raw": {"transcript": transcript, "record": record},
                           "notes": notes})
    taxonomy = [{"code": code, "name": name, "type": dtype, "priority": prio,
                 "running": all(r in checked for r in RULES_FOR[code])}
                for code, (name, dtype, prio) in ERROR_TYPES.items()]
    data = {"version": __version__, "built": date.today().isoformat(), "code": harness._code_version(),
            "test_set": TEST_SET.name, "encounters": encounters, "taxonomy": taxonomy,
            "checked": sorted(checked), "not_checked": sorted(not_checked),
            "sources": {path: (ROOT / path).read_text() for path in BROWSER_SOURCES}}
    html = TEMPLATE.read_text()
    marker = "/*__TRACENOTE_DATA__*/"
    if html.count(marker) != 1:
        raise SystemExit("template must contain the data marker exactly once")
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    OUT.write_text(html.replace(marker, payload))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(encounters)} visits, "
          f"{sum(t['running'] for t in taxonomy)} of {len(taxonomy)} error types checked, "
          f"{len(BROWSER_SOURCES)} source files packed for the browser")


if __name__ == "__main__":
    main()
