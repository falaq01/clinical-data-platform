"""Feed the pipeline bad data on purpose and show how it responds.

Run it:  python bad_inputs.py
"""
import tempfile
from pathlib import Path

import duckdb

from pipeline.ingest import ingest
from pipeline.normalize import normalize

# One made-up patient with normal records. Nothing here is a real person.
PATIENTS = """Id,BIRTHDATE,DEATHDATE,GENDER,RACE,ETHNICITY
test-1,1970-05-01,,F,asian,nonhispanic
"""
CONDITIONS = """START,STOP,PATIENT,CODE,DESCRIPTION
2010-01-01,,test-1,44054006,Diabetes
"""
MEDICATIONS = """START,STOP,PATIENT,CODE,DESCRIPTION
2011-01-01T09:00:00Z,,test-1,860975,Metformin hydrochloride 500 MG Oral Tablet
"""

#Row 1: good                      
#Row 2: result is a word          
#Row 3: 30 February               
#Row 4: patient we don't know
#Row 5: different unit, should be converted
#Row 6: wrong unit label, 53% is impossible
OBSERVATIONS = """DATE,PATIENT,CODE,DESCRIPTION,VALUE,UNITS,TYPE
2012-01-01T09:00:00Z,test-1,4548-4,HbA1c,6.1,%,numeric
2012-02-01T09:00:00Z,test-1,4548-4,HbA1c,abc,%,numeric
2012-02-30T09:00:00Z,test-1,4548-4,HbA1c,6.2,%,numeric
2012-02-01T09:00:00Z,ghost,4548-4,HbA1c,6.3,%,numeric
2012-01-01T09:00:00Z,test-1,4548-4,HbA1c,53,mmol/mol,numeric
2012-01-01T09:00:00Z,test-1,4548-4,HbA1c,53,%,numeric
"""

def main():
    with tempfile.TemporaryDirectory() as folder:
        for name, text in [
            ("patients", PATIENTS),
            ("conditions", CONDITIONS),
            ("medications", MEDICATIONS),
            ("observations", OBSERVATIONS),
        ]:
            (Path(folder) / f"{name}.csv").write_text(text)

        db = duckdb.connect()  # in memory, so your real output isn't touched
        ingest(db, folder)
        print()
        normalize(db)

        print("\nRejected lab rows:")
        for row, reason in db.execute(
            "SELECT row_num, reason FROM rejected_rows ORDER BY row_num"
        ).fetchall():
            print(f"  row {row}: {reason}")

        print("\nLab rows that survived:")
        for row, value, unit in db.execute(
            "SELECT row_num, round(value, 1), unit FROM clean_observations ORDER BY row_num"
        ).fetchall():
            print(f"  row {row}: {value} {unit}")
        db.close()


if __name__ == "__main__":
    main()