"""Automated checks for the guard and the drug names.

Run them:  python -m unittest
"""
import unittest

from pipeline.drugs import generic_name
from pipeline.guard import QueryGuard


class TestGuard(unittest.TestCase):
    def test_small_group_is_refused(self):
        guard = QueryGuard()
        answer = guard.check(set(range(9)))  # 9 pretend patients
        self.assertIn("Refused", str(answer))

    def test_subtraction_attack_is_refused(self):
        guard = QueryGuard()
        guard.check(set(range(85)))
        answer = guard.check(set(range(84)))  # one person apart
        self.assertIn("Refused", str(answer))

    def test_group_of_ten_is_allowed(self):
        guard = QueryGuard()
        answer = guard.check(set(range(10)))
        self.assertEqual(answer, 10)

    def test_metformin_name(self):
        self.assertEqual(generic_name("Metformin hydrochloride 500 MG Oral Tablet"), "metformin")


class TestDrugNames(unittest.TestCase):
    def test_brand_becomes_generic(self):
        self.assertEqual(generic_name("Yaz 28 Day Pack"), "drospirenone / ethinyl estradiol")


if __name__ == "__main__":
    unittest.main()