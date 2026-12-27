"""Run the whole pipeline with one command:

    python run.py --data PATH_TO_CSV_FOLDER
"""
import argparse
from pathlib import Path

import duckdb

from pipeline.ingest import ingest
from pipeline.normalize import normalize
from pipeline.privacy import protect
from pipeline.research import research_answer

WORK_FILE = Path("output/work.duckdb")        # holds original details, always deleted
PRIVATE_FILE = Path("output/private.duckdb")  # the safe result


def run_pipeline(db, folder):
    print("Step 1: ingestion")
    ingest(db, folder)

    print("\nStep 2: normalization")
    normalize(db)
    before = research_answer(db, "clean_")

    print("\nStep 3: privacy")
    protect(db, PRIVATE_FILE)
    after = research_answer(db, "private.")

    print(f"\nResearch answer before privacy: {before}")
    print(f"Research answer after privacy:  {after}")
    if before != after:
        raise SystemExit("STOPPED: hiding identities changed the answer")


def main():
    parser = argparse.ArgumentParser(description="Mini Clinical Data Platform")
    parser.add_argument("--data", required=True, help="folder holding the four CSV files")
    args = parser.parse_args()

    PRIVATE_FILE.parent.mkdir(exist_ok=True)
    WORK_FILE.unlink(missing_ok=True)
    PRIVATE_FILE.unlink(missing_ok=True)

    db = duckdb.connect(str(WORK_FILE))
    finished = False
    try:
        run_pipeline(db, args.data)
        finished = True
    finally:
        # Runs even after an error, so nothing unsafe is left behind.
        db.close()
        WORK_FILE.unlink(missing_ok=True)
        if not finished:
            PRIVATE_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
