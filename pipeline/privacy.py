"""Step 3: hide who the patients are.

- Patient IDs become made-up IDs. The same patient always gets the same one.
- Names, addresses, SSNs and other ID numbers are never copied across at all.
- All of a patient's dates move back by the same number of days.

The result is a separate database, output/private.duckdb. The working file that
holds the original details is deleted at the end of the run.
"""
import hashlib
import hmac
import secrets
from pathlib import Path

KEY_FILE = Path(".secret_key")
MAX_SHIFT_DAYS = 365

# Columns in patients.csv that could identify someone. Used to check for leaks.
IDENTIFIERS = [
    "Id", "SSN", "DRIVERS", "PASSPORT", "FIRST", "LAST", "MAIDEN",
    "ADDRESS", "BIRTHPLACE", "ZIP", "LAT", "LON",
]


def load_key():
    """The key makes the IDs repeatable for us but impossible to rebuild without it."""
    if not KEY_FILE.exists():
        KEY_FILE.write_text(secrets.token_hex(32))
    return KEY_FILE.read_text().strip().encode()


def scramble(key, purpose, patient):
    """A one-way code: easy to calculate with the key, not possible to reverse."""
    return hmac.new(key, f"{purpose}:{patient}".encode(), hashlib.sha256).hexdigest()


def made_up_id(key, patient):
    return "P-" + scramble(key, "id", patient)[:16]


def shift_days(key, patient):
    """Between 1 and 365 days, always the same for this patient."""
    return int(scramble(key, "shift", patient), 16) % MAX_SHIFT_DAYS + 1


def build_private_tables(db):
    key = load_key()
    db.execute("CREATE OR REPLACE TABLE id_map (patient VARCHAR, new_id VARCHAR, days INTEGER)")
    patients = [p for (p,) in db.execute("SELECT patient FROM clean_patients").fetchall()]
    if patients:
        db.executemany(
            "INSERT INTO id_map VALUES (?, ?, ?)",
            [(p, made_up_id(key, p), shift_days(key, p)) for p in patients],
        )

    # Sorting by the made-up ID matters: the original file order would be a clue.
    db.execute(
        """CREATE TABLE private.patients AS
           SELECT m.new_id AS patient,
                  p.birth_date - m.days AS birth_date,
                  p.adult_from - m.days AS adult_from,
                  p.death_date - m.days AS death_date,
                  p.gender, p.race, p.ethnicity
           FROM clean_patients p JOIN id_map m USING (patient)
           ORDER BY m.new_id"""
    )
    db.execute(
        """CREATE TABLE private.conditions AS
           SELECT m.new_id AS patient, c.event_date - m.days AS event_date,
                  c.stop_date - m.days AS stop_date, c.code, c.description
           FROM clean_conditions c JOIN id_map m USING (patient)
           ORDER BY m.new_id, event_date, c.code"""
    )
    db.execute(
        """CREATE TABLE private.medications AS
           SELECT m.new_id AS patient, c.event_date - m.days AS event_date,
                  c.stop_date - m.days AS stop_date, c.code, c.drug
           FROM clean_medications c JOIN id_map m USING (patient)
           ORDER BY m.new_id, event_date, c.code"""
    )
    db.execute(
        """CREATE TABLE private.observations AS
           SELECT m.new_id AS patient, c.event_date - m.days AS event_date,
                  c.code, c.description, c.value, c.text_value, c.unit, c.type
           FROM clean_observations c JOIN id_map m USING (patient)
           ORDER BY m.new_id, event_date, c.code"""
    )
    # Safe to keep: these hold counts, row numbers and reasons, never patient details.
    db.execute("CREATE TABLE private.rule_log AS SELECT * FROM rule_log")
    db.execute("CREATE TABLE private.rejected_rows AS SELECT * FROM rejected_rows")


def find_leaks(db):
    """Look for any original identifier inside any text column of the private data."""
    available = [r[0] for r in db.execute("DESCRIBE raw_patients").fetchall()]
    secrets_found = set()
    for column in IDENTIFIERS:
        if column in available:
            rows = db.execute(f'SELECT DISTINCT trim("{column}") FROM raw_patients').fetchall()
            secrets_found.update(v.lower() for (v,) in rows if v and len(v) >= 4)

    leaks = []
    columns = db.execute(
        """SELECT table_name, column_name FROM duckdb_columns()
           WHERE database_name = 'private' AND data_type = 'VARCHAR'"""
    ).fetchall()
    for table, column in columns:
        values = db.execute(f'SELECT DISTINCT "{column}" FROM private.{table}').fetchall()
        for (value,) in values:
            if value and value.lower() in secrets_found:
                leaks.append(f"{table}.{column}")
                break
    return len(columns), leaks


def protect(db, private_path):
    db.execute(f"ATTACH '{private_path}' AS private")
    build_private_tables(db)

    patients = db.execute("SELECT count(*) FROM private.patients").fetchall()[0][0]
    print(f"{patients:,} patients given made-up IDs and shifted dates")

    checked, leaks = find_leaks(db)
    if leaks:
        raise SystemExit(f"STOPPED: original identifiers found in {leaks}")
    print(f"Leak check: {checked} text columns searched, no original identifiers found")
