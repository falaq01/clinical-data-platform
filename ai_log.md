# AI log

| What I used AI for | What it got wrong | What I changed or rejected |
|---|---|---|
| Used Claude to compare the three problems and plan the project | - | - |
| Used Claude to write a first script to look at the files | It used a DuckDB call that no longer exists in version 2 | Testing caught it and the call was replaced |
| Used Claude to profile the data and work out the expected answer in two separate ways (SQL and plain Python) | - | - |
| Used Claude to write the ingestion step | - | - |
| Used Claude to write the drug name, date and unit cleaning rules | Its plan to keep the most common unit for each test would have kept the wrong globulin label, because 12,773 of 12,783 rows are mislabelled g/L | Looked at the actual values and wrote a specific rule for that test |
| Used Claude to write the privacy step | Its first version worked out ages from the birth date, which can be a day off after shifting because of 29 February | The 18th birthday is now saved before the shift and moved with the other dates |
| Used Claude to write the leak check | It stopped when it found a planted ID number, but left the unsafe file on disk | A failed run now deletes both database files |
