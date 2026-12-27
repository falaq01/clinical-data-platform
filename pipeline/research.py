"""The research question:

How many patients aged 18 or over when they started metformin, with type 2
diabetes, had at least one HbA1c above 5.7% after their first metformin date?
"""

QUESTION = """
WITH first_metformin AS (            -- earliest start date for each patient
    SELECT patient, min(event_date) AS started
    FROM {stage}_medications
    WHERE contains(drug, 'metformin')
    GROUP BY patient
),
adults AS (                          -- 18th birthday on or before that date
    SELECT f.patient, f.started
    FROM first_metformin f
    JOIN {stage}_patients p USING (patient)
    WHERE p.birth_date + INTERVAL 18 YEAR <= f.started
)
SELECT count(DISTINCT a.patient)
FROM adults a
JOIN {stage}_conditions c
  ON c.patient = a.patient AND c.code = '44054006'       -- type 2 diabetes, any date
JOIN {stage}_observations o
  ON o.patient = a.patient AND o.code = '4548-4'         -- HbA1c
 AND o.value > 5.7                                       -- above, not equal to
 AND o.event_date > a.started                            -- a later day, not the same day
"""


def research_answer(db, stage="clean"):
    return db.execute(QUESTION.format(stage=stage)).fetchall()[0][0]
