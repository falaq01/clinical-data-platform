"""The research question:

How many patients aged 18 or over when they started metformin, with type 2
diabetes, had at least one HbA1c above 5.7% after their first metformin date?
"""

QUESTION = """
WITH first_metformin AS (            -- earliest start date for each patient
    SELECT patient, min(event_date) AS started
    FROM {prefix}medications
    WHERE contains(drug, 'metformin')
    GROUP BY patient
),
adults AS (                          -- 18th birthday on or before that date
    SELECT f.patient, f.started
    FROM first_metformin f
    JOIN {prefix}patients p USING (patient)
    WHERE p.adult_from <= f.started
)
SELECT count(DISTINCT a.patient)
FROM adults a
JOIN {prefix}conditions c
  ON c.patient = a.patient AND c.code = '44054006'       -- type 2 diabetes, any date
JOIN {prefix}observations o
  ON o.patient = a.patient AND o.code = '4548-4'         -- HbA1c
 AND o.value > 5.7                                       -- above, not equal to
 AND o.event_date > a.started                            -- a later day, not the same day
"""


def research_answer(db, prefix):
    """prefix is "clean_" for the data before privacy, or "private." for after."""
    return db.execute(QUESTION.format(prefix=prefix)).fetchall()[0][0]
