import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).parent.parent
sys.path.append(str(PROJECT / "src"))

from config import load_config
from rules import days_off, forbidden_next, max_shifts, min_shifts, only_shifts
from search import create_shifts, find_schedules


class TestRules(unittest.TestCase):
    def setUp(self):
        self.config = load_config(PROJECT / "examples" / "VT2.json")
        self.config["number_of_days"] = 2
        self.shifts = create_shifts(self.config)

    def test_days_off(self):
        rule = {"doctor": "Adam", "days": ["Mon"]}
        self.assertFalse(days_off(rule, self.shifts, [["Adam"]]))
        self.assertTrue(days_off(rule, self.shifts, [["Eva"], ["Eva"], ["Adam"]]))

    def test_only_shifts(self):
        rule = {"doctor": "Cyril", "shifts": ["night"]}
        self.assertFalse(only_shifts(rule, self.shifts, [["Cyril"]]))
        self.assertTrue(only_shifts(rule, self.shifts, [["Eva"], ["Cyril"]]))

    def test_forbidden_next(self):
        rule = {"shifts": ["night", "day"]}
        self.assertFalse(forbidden_next(rule, self.shifts, [["Eva"], ["Adam"], ["Adam"]]))
        self.assertTrue(forbidden_next(rule, self.shifts, [["Adam"], ["Eva"], ["Adam"]]))

    def test_max_shifts(self):
        rule = {"doctor": "Eva", "max": 1, "per": "week"}
        self.assertTrue(max_shifts(rule, self.shifts, [["Eva"], ["Adam"]]))
        self.assertFalse(max_shifts(rule, self.shifts, [["Eva"], ["Adam"], ["Eva"]]))

    def test_min_shifts(self):
        rule = {"doctor": "David", "min": 2, "per": "week"}
        self.assertTrue(min_shifts(rule, self.shifts, [["Eva"], ["Eva"]]))
        self.assertFalse(min_shifts(rule, self.shifts, [["Eva"], ["Eva"], ["Eva"]]))

    def test_vt2(self):
        self.config["number_of_days"] = 3
        schedules = find_schedules(self.config, create_shifts(self.config), [])
        self.assertEqual(len(list(schedules)), 437)


if __name__ == "__main__":
    unittest.main()
