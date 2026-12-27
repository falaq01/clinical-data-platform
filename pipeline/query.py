"""The query API: researchers get counts, never patient records.

Try it:  python -m pipeline.query
"""
import duckdb

from pipeline.guard import QueryGuard


def find_patients(db, sql, values):
    """Run a query and return the matching patients as a set."""
    return {row[0] for row in db.execute(sql, values).fetchall()}


def count_by_diagnosis(db, guard, code):
    sql = "SELECT DISTINCT patient FROM conditions WHERE code = ?"
    return guard.check(find_patients(db, sql, [code]))


def count_by_drug(db, guard, drug):
    sql = "SELECT DISTINCT patient FROM medications WHERE drug = ?"
    return guard.check(find_patients(db, sql, [drug]))


def count_by_lab(db, guard, code, above):
    sql = "SELECT DISTINCT patient FROM observations WHERE code = ? AND value > ?"
    return guard.check(find_patients(db, sql, [code, above]))


if __name__ == "__main__":
    db = duckdb.connect("output/private.duckdb", read_only=True)
    guard = QueryGuard()

    # Normal questions
    print(count_by_diagnosis(db, guard, "44054006"))  # type 2 diabetes
    print(count_by_drug(db, guard, "metformin"))
    print(count_by_drug(db, guard, "canagliflozin"))  # too few, refused

    # The attack: two "safe" questions
    print(count_by_lab(db, guard, "4548-4", 6.4))
    print(count_by_lab(db, guard, "4548-4", 6.5))     # one person apart, refused