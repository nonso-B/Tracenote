"""Command line.

    python -m tracenote run data/synthetic/v0.1/ENC-0001 --note note_seeded.json
    python -m tracenote seed data/synthetic/v0.1
    python -m tracenote evaluate data/synthetic/v0.1
"""
from __future__ import annotations

import argparse
import sys

from . import pipeline, store
from .ingest import IntakeError


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="tracenote", description="Tracenote research prototype (synthetic data only)")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="check one encounter")
    run.add_argument("folder")
    run.add_argument("--note", default="note_reference.json")
    run.add_argument("--db", default=None, help="SQLite file to store the run in")

    seed = sub.add_parser("seed", help="build seeded notes from seed_edits.json in each encounter folder")
    seed.add_argument("test_set")

    ev = sub.add_parser("evaluate", help="run the evaluation harness over a test set")
    ev.add_argument("test_set")
    ev.add_argument("--db", default="tracenote.db")

    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            result = pipeline.run_encounter(args.folder, args.note)
            print(pipeline.describe(result))
            if args.db:
                store.save_result(store.connect(args.db), result)
        elif args.command == "seed":
            from .evaluate import seed as seeder
            for line in seeder.build_test_set(args.test_set):
                print(line)
        elif args.command == "evaluate":
            from .evaluate import harness
            print(harness.report(harness.evaluate(args.test_set, db_path=args.db)))
    except IntakeError as exc:
        print(f"Encounter rejected: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
