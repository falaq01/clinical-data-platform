# Mini Clinical Data Platform
- Turns four raw patient files into one clean, private dataset that researchers can query without seeing any individual patient
- Built for the Dumroo Hackathon 2026, Problem 3

## Setup
Needs Python 3.10 or newer

```
git clone https://github.com/falaq01/clinical-data-platform.git
cd clinical-data-platform
python -m pip install -r requirements.txt
```
The data is not in this repo. Use any folder holding `patients.csv`,
`conditions.csv`, `medications.csv` and `observations.csv`.

## Run

| Command | What it does |
|---|---|
| `python run.py --data PATH_TO_FOLDER` | Runs the whole pipeline and answers the research question |
| `python -m pipeline.query` | Shows safe counts, a refusal and a blocked attack (run the pipeline first) |
| `python bad_inputs.py` | Shows how the pipeline handles bad data |
| `python attack.py` | Attacks the query API and measures how well the guard holds (run the pipeline first) |
| `python -m unittest` | Runs the automated tests |

## How it works
1. **Load** (`ingest.py`): reads all four files and logs every rejected row with a reason
2. **Clean** (`normalize.py`, `drugs.py`): one date format, generic drug names, one unit per test
3. **Protect** (`privacy.py`): made-up IDs, shifted dates, and a check for leaked details
4. **Query** (`query.py`, `guard.py`): gives counts only, and refuses unsafe ones

## Research answer
**66 patients**, the same before and after privacy. The pipeline calculates it each run and stops if the two don't match.

## My own feature: the subtraction guard
Two safe-looking answers can expose one person. 85 patients had an HbA1c above 6.4 and 84 had one above 6.5, so subtracting reveals a single patient. The guard remembers earlier answers and refuses any question that is too close to one.

Measured with `attack.py`: with only the "refuse under 10" rule, 61 questions exposed 40 patients in 13 small groups. With the guard, the same attack exposed none.

## Data
Coherent Data Set, MITRE, CC BY 4.0. All patients are synthetic.