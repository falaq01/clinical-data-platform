"""Step 1: load the four CSV files into one database.

Nothing is dropped silently. Every removed row is written to `rejected_rows`
with its file, its row number and the reason. Patient details are never copied there.
"""
from pathlib import Path

# The columns we rely on. If one is missing we stop with a clear message.
REQUIRED_COLUMNS = {
    "patients": ["Id", "BIRTHDATE"],
    "conditions": ["START", "PATIENT", "CODE", "DESCRIPTION"],
    "medications": ["START", "PATIENT", "CODE", "DESCRIPTION"],
    "observations": ["DATE", "PATIENT", "CODE", "VALUE", "UNITS"],
}


def count(db, table):
    return db.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]


def load_file(db, folder, name):
    """Load one CSV as plain text and number its rows."""
    path = Path(folder) / f"{name}.csv"
    if not path.exists():
        raise SystemExit(f"Missing file: {path}")

    # Everything stays text for now, so a bad date can't crash the load.
    db.execute(
        f"""CREATE OR REPLACE TABLE raw_{name} AS
            SELECT row_number() OVER () AS row_num, *
            FROM read_csv(?, header = true, all_varchar = true)""",
        [str(path)],
    )

    columns = [row[0] for row in db.execute(f"DESCRIBE raw_{name}").fetchall()]
    missing = [c for c in REQUIRED_COLUMNS[name] if c not in columns]
    if missing:
        raise SystemExit(f"{name}.csv is missing columns: {missing}")
    return [c for c in columns if c != "row_num"]


def reject(db, name, condition, reason, stage="raw"):
    """Log the rows that match a condition, then remove them. Returns how many.

    `stage` is "raw" during loading and "clean" during normalization.
    """
    table = f"{stage}_{name}"
    db.execute(
        f"""INSERT INTO rejected_rows
            SELECT '{name}', row_num, ? FROM {table} WHERE {condition}""",
        [reason],
    )
    before = count(db, table)
    db.execute(f"DELETE FROM {table} WHERE {condition}")
    return before - count(db, table)


def ingest(db, folder):
    db.execute(
        """CREATE OR REPLACE TABLE rejected_rows
           (file VARCHAR, row_num BIGINT, reason VARCHAR)"""
    )

    for name in REQUIRED_COLUMNS:
        columns = load_file(db, folder, name)
        loaded = count(db, f"raw_{name}")

        # An exact repeat has the same value in every column. Keep the first one.
        all_columns = ", ".join(f'"{c}"' for c in columns)
        repeats = reject(
            db,
            name,
            f"""row_num IN (
                SELECT row_num FROM raw_{name}
                QUALIFY row_number() OVER (
                    PARTITION BY {all_columns} ORDER BY row_num) > 1)""",
            "exact repeat of an earlier row",
        )

        # Every record must belong to a patient we know about.
        unknown = 0
        if name != "patients":
            unknown = reject(
                db,
                name,
                "PATIENT IS NULL OR PATIENT NOT IN (SELECT Id FROM raw_patients WHERE Id IS NOT NULL)",
                "unknown patient",
            )

        kept = count(db, f"raw_{name}")
        print(f"{name:<13} loaded {loaded:>9,} | repeats {repeats:>5,} | "
              f"unknown patient {unknown:>3,} | kept {kept:>9,}")
