import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).parent.parent
sys.path.append(str(PROJECT / "src"))

from config import load_config
from rules import forbidden_next, is_allowed, max_days_in_row, max_shifts, min_qualified
from rules import min_shifts, not_together, only_shifts, only_with
from search import create_shifts, find_schedules


class TestRules(unittest.TestCase):
    def setUp(self):
        self.config = load_config(PROJECT / "examples" / "VT2.json")
        self.config["number_of_days"] = 2
        self.shifts = create_shifts(self.config)

    def test_days_off(self):
        config = {"rules": [{"type": "days_off", "doctor": "Adam", "days": ["Mon"]}]}
        self.assertFalse(is_allowed(config, self.shifts, [["Adam"]]))
        self.assertTrue(is_allowed(config, self.shifts, [["Eva"], ["Eva"], ["Adam"]]))

    def test_from_to(self):
        config = {"rules": [{"type": "days_off", "doctor": "Adam", "from": 2, "to": 2}]}
        self.assertTrue(is_allowed(config, self.shifts, [["Adam"]]))
        self.assertFalse(is_allowed(config, self.shifts, [["Eva"], ["Eva"], ["Adam"]]))

    def test_max_days_in_row(self):
        rule = {"doctor": "Adam", "max": 1}
        self.assertTrue(max_days_in_row(rule, self.shifts, [["Adam"], ["Eva"]]))
        self.assertFalse(max_days_in_row(rule, self.shifts, [["Adam"], ["Eva"], ["Adam"]]))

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

    def test_min_qualified(self):
        rule = {"doctors": ["Adam", "Barbora"], "min": 1}
        self.assertTrue(min_qualified(rule, self.shifts, [["Adam", "Eva"]]))
        self.assertFalse(min_qualified(rule, self.shifts, [["David", "Eva"]]))

    def test_only_with(self):
        rule = {"doctor": "David", "others": ["Adam", "Gabriela"]}
        self.assertTrue(only_with(rule, self.shifts, [["Adam", "David"]]))
        self.assertFalse(only_with(rule, self.shifts, [["David", "Eva"]]))

    def test_not_together(self):
        rule = {"doctors": ["Barbora", "Cyril"]}
        self.assertTrue(not_together(rule, self.shifts, [["Adam", "Cyril"]]))
        self.assertFalse(not_together(rule, self.shifts, [["Barbora", "Cyril"]]))

    def test_vt2(self):
        self.config["number_of_days"] = 3
        schedules = find_schedules(self.config, create_shifts(self.config), [])
        self.assertEqual(len(list(schedules)), 437)


if __name__ == "__main__":
    unittest.main()
