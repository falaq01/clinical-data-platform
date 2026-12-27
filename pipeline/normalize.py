"""Step 2: one date format, generic drug names and one unit per lab test.

Rows we can fix are fixed and counted in `rule_log`.
Rows we can't trust are moved to `rejected_rows` with a reason.
"""
from pipeline.drugs import generic_name
from pipeline.ingest import count, reject

HBA1C = "4548-4"
GLOBULIN = "10834-0"
EGFR = "33914-3"


def as_date(column):
    """SQL that keeps the calendar date as written. Impossible dates become NULL."""
    return f"try_cast(left(trim({column}), 10) AS DATE)"


def log(db, file, rule, rows):
    db.execute("INSERT INTO rule_log VALUES (?, ?, ?)", [file, rule, rows])


def fix(db, name, change, condition, rule):
    """Correct the rows that match a condition and log how many there were."""
    rows = count(db, f"clean_{name} WHERE {condition}")
    db.execute(f"UPDATE clean_{name} SET {change} WHERE {condition}")
    log(db, name, rule, rows)


def drop(db, name, condition, reason):
    log(db, name, f"REJECTED: {reason}", reject(db, name, condition, reason, "clean"))


def clean_patients(db):
    # Only the columns research needs are carried forward.
    db.execute(
        f"""CREATE OR REPLACE TABLE clean_patients AS
            SELECT row_num, Id AS patient,
                   {as_date("BIRTHDATE")} AS birth_date,
                   {as_date("DEATHDATE")} AS death_date,
                   nullif(trim(GENDER), '') AS gender,
                   nullif(trim(RACE), '') AS race,
                   nullif(trim(ETHNICITY), '') AS ethnicity
            FROM raw_patients"""
    )
    # Saved now as a date of its own, so shifting can't change it. Working out ages
    # after the shift could be a day off, because of 29 February.
    db.execute("ALTER TABLE clean_patients ADD COLUMN adult_from DATE")
    db.execute("UPDATE clean_patients SET adult_from = birth_date + INTERVAL 18 YEAR")
    drop(db, "patients", "patient IS NULL OR trim(patient) = ''", "blank patient ID")
    drop(
        db,
        "patients",
        """row_num IN (SELECT row_num FROM clean_patients
           QUALIFY row_number() OVER (PARTITION BY patient ORDER BY row_num) > 1)""",
        "patient ID used twice with different details",
    )
    drop(
        db,
        "patients",
        "birth_date IS NULL OR birth_date > current_date",
        "missing or impossible birth date",
    )
    fix(db, "patients", "death_date = NULL", "death_date < birth_date",
        "death before birth: death date blanked")
    for column in ["gender", "race", "ethnicity"]:
        fix(db, "patients", f"{column} = 'unknown'", f"{column} IS NULL",
            f"blank {column} set to 'unknown'")


def check_events(db, name):
    """Checks shared by the three files that record things happening to a patient."""
    drop(db, name, "patient NOT IN (SELECT patient FROM clean_patients)",
         "patient was rejected")
    drop(db, name, "event_date IS NULL", "missing or impossible date")
    drop(db, name, "event_date > current_date", "date is in the future")
    drop(
        db,
        name,
        f"""row_num IN (SELECT e.row_num FROM clean_{name} e
            JOIN clean_patients p USING (patient) WHERE e.event_date < p.birth_date)""",
        "date is before the patient was born",
    )
    after_death = count(
        db,
        f"""clean_{name} e JOIN clean_patients p USING (patient)
            WHERE e.event_date > p.death_date""",
    )
    log(db, name, "dated after death: kept and flagged", after_death)


def clean_conditions(db):
    db.execute(
        f"""CREATE OR REPLACE TABLE clean_conditions AS
            SELECT row_num, PATIENT AS patient, {as_date("START")} AS event_date,
                   {as_date("STOP")} AS stop_date, trim(CODE) AS code,
                   trim(DESCRIPTION) AS description
            FROM raw_conditions"""
    )
    check_events(db, "conditions")
    fix(db, "conditions", "stop_date = NULL", "stop_date < event_date",
        "stops before it starts: stop date blanked")


def clean_medications(db):
    # Work out each distinct name once, then join it back to every row.
    db.execute("CREATE OR REPLACE TABLE drug_names (description VARCHAR, drug VARCHAR)")
    names = db.execute(
        "SELECT DISTINCT DESCRIPTION FROM raw_medications WHERE trim(DESCRIPTION) <> ''"
    ).fetchall()
    if names:
        db.executemany("INSERT INTO drug_names VALUES (?, ?)",
                       [(n, generic_name(n)) for (n,) in names])

    db.execute(
        f"""CREATE OR REPLACE TABLE clean_medications AS
            SELECT m.row_num, m.PATIENT AS patient, {as_date("m.START")} AS event_date,
                   {as_date("m.STOP")} AS stop_date, trim(m.CODE) AS code, d.drug
            FROM raw_medications m
            LEFT JOIN drug_names d ON d.description = m.DESCRIPTION"""
    )
    log(db, "medications", "timestamp cut to calendar date",
        count(db, "raw_medications WHERE length(trim(START)) > 10"))
    log(db, "medications", "drug description changed to generic name",
        count(db, "clean_medications WHERE drug IS NOT NULL"))
    drop(db, "medications", "drug IS NULL", "blank drug name")
    check_events(db, "medications")
    fix(db, "medications", "stop_date = NULL", "stop_date < event_date",
        "stops before it starts: stop date blanked")


def clean_observations(db):
    db.execute(
        f"""CREATE OR REPLACE TABLE clean_observations AS
            SELECT row_num, PATIENT AS patient, {as_date("DATE")} AS event_date,
                   trim(CODE) AS code, trim(DESCRIPTION) AS description,
                   trim(VALUE) AS text_value, try_cast(VALUE AS DOUBLE) AS value,
                   trim(UNITS) AS unit, TYPE AS type
            FROM raw_observations"""
    )
    log(db, "observations", "timestamp cut to calendar date",
        count(db, "raw_observations WHERE length(trim(DATE)) > 10"))
    check_events(db, "observations")

    drop(db, "observations", "type = 'numeric' AND (value IS NULL OR NOT isfinite(value))",
         "numeric result is not a number")

    # Two spellings of the same unit.
    fix(db, "observations", "unit = 'U/L'", "unit = '[iU]/L'", "[iU]/L written as U/L")

    # LOINC defines this test per 1.73 m2, so the shorter label is incomplete.
    fix(db, "observations", "unit = 'mL/min/{1.73_m2}'",
        f"code = '{EGFR}' AND unit = 'mL/min'", "eGFR label completed to per 1.73 m2")

    # Normal globulin is about 2 to 3.5 g/dL, which is 20 to 35 g/L. A value under 10
    # labelled g/L is therefore a wrong label. Larger values are truly g/L: convert.
    fix(db, "observations", "unit = 'g/dL'",
        f"code = '{GLOBULIN}' AND unit = 'g/L' AND value < 10",
        "globulin mislabelled g/L: label corrected to g/dL")
    fix(db, "observations", "value = value / 10, unit = 'g/dL'",
        f"code = '{GLOBULIN}' AND unit = 'g/L'", "globulin converted from g/L to g/dL")

    # HbA1c is also reported in mmol/mol in many countries (IFCC to NGSP formula).
    fix(db, "observations", "value = value * 0.09148 + 2.152, unit = '%'",
        f"code = '{HBA1C}' AND unit = 'mmol/mol'", "HbA1c converted from mmol/mol to %")
    drop(db, "observations", f"code = '{HBA1C}' AND unit IS DISTINCT FROM '%'",
         "HbA1c in a unit we can't convert")
    drop(db, "observations", f"code = '{HBA1C}' AND value NOT BETWEEN 2 AND 20",
         "HbA1c outside the possible range of 2 to 20%")

    # Anything else must match the unit that its test normally uses.
    drop(
        db,
        "observations",
        """row_num IN (
            SELECT o.row_num FROM clean_observations o
            JOIN (SELECT code, mode(unit) AS usual FROM clean_observations
                  WHERE type = 'numeric' GROUP BY code) u USING (code)
            WHERE o.type = 'numeric' AND o.unit IS DISTINCT FROM u.usual)""",
        "unit doesn't match the rest of this test",
    )
    log(db, "observations", "text result with no unit: kept as is",
        count(db, "clean_observations WHERE type = 'text' AND unit IS NULL"))


def normalize(db):
    db.execute("CREATE OR REPLACE TABLE rule_log (file VARCHAR, rule VARCHAR, rows BIGINT)")
    clean_patients(db)  # must run first: the other files are checked against it
    clean_conditions(db)
    clean_medications(db)
    clean_observations(db)

    for file, rule, rows in db.execute("SELECT * FROM rule_log").fetchall():
        if rows:
            print(f"{file:<13} {rows:>9,}  {rule}")
    print(f"{'':<13} (rules that matched no rows are saved in rule_log)")
