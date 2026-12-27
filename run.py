"""Run the whole pipeline with one command:

    python run.py --data PATH_TO_CSV_FOLDER
"""
import argparse
from pathlib import Path

import duckdb

from pipeline.ingest import ingest
from pipeline.normalize import normalize
from pipeline.research import research_answer


def main():
    parser = argparse.ArgumentParser(description="Mini Clinical Data Platform")
    parser.add_argument("--data", required=True, help="folder holding the four CSV files")
    args = parser.parse_args()

    Path("output").mkdir(exist_ok=True)
    # Raw patient data only ever lives in this working file, which git ignores.
    db = duckdb.connect("output/work.duckdb")

    print("Step 1: ingestion")
    ingest(db, args.data)

    print("\nStep 2: normalization")
    normalize(db)
    print("\nResearch answer from the clean data:", research_answer(db))

    db.close()


if __name__ == "__main__":
    main()
