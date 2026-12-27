"""Attack our own query API and measure how well the guard protects patients.
The attacker asks "how many patients had an HbA1c above X?" again and again,
moving X by 0.1 each time, then subtracts neighbouring answers

Run it:  python attack.py   (run the pipeline first)
"""
import duckdb

from pipeline.guard import MIN_COUNT, QueryGuard
from pipeline.query import count_by_lab

HBA1C = "4548-4"
LEVELS = [level / 10 for level in range(40, 101)]  # 4.0, 4.1...10.0


def attack(db, use_guard):
    guard = QueryGuard()
    answers = []
    for level in LEVELS:
        if not use_guard:
            guard = QueryGuard()  # a fresh guard forgets every earlier question
        answer = count_by_lab(db, guard, HBA1C, level)
        if isinstance(answer, int):
            answers.append(answer)

    # Each small gap between two answers is a small group the attacker has found.
    gaps = [before - after for before, after in zip(answers, answers[1:])]
    exposed = [gap for gap in gaps if 0 < gap < MIN_COUNT]
    return len(answers), len(exposed), sum(exposed)


if __name__ == "__main__":
    db = duckdb.connect("output/private.duckdb", read_only=True)
    for name, use_guard in [("Small-count rule only", False), ("With the guard", True)]:
        answered, groups, people = attack(db, use_guard)
        print(f"{name}: {answered} of {len(LEVELS)} questions answered, "
              f"{groups} small groups exposed, {people} patients in them")
        