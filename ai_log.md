# AI log
AI tool used: Claude

## What I did myself
- Ran and checked every step on my own machine, and managed the Git repo
- Wrote the `count_by_drug` query, then debugged it from the error message
- Ran the subtraction attack (85 - 84 = 1 person) to prove the risk was real
- Wrote the bad lab rows used to test the pipeline
- Wrote three of the five automated tests

## What I used AI for
- Comparing the three problems and planning the build
- Writing the loading, cleaning, privacy and guard code, one step at a time
- Explaining the code and SQL so I could understand and change it

## What it got wrong, and what changed
| AI mistake | How it was caught | Fix |
|--|--|--|
| Used a Duckdb call that no longer exists | Test run failed | Replaced the call |
| Planned to trust each test's most common unit, but 12,773 of 12,783 globulin rows are mislabelled | Checked the actual values | Specific rule for that test |
| Worked out ages after shifting dates, which can be a day off | Review of leap years | 18th birthday saved before the shift |
| Left an unsafe file behind when the leak check failed | Planted a fake ID number | Failed runs now delete everything |
| Gave me a query hint that broke | Ran it and read the error | Used the real column name |