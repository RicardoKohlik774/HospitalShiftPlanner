import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))

from replacement import Replacement
from search import create_shifts, find_schedules


class TestReplacement(unittest.TestCase):
    def setUp(self):
        self.config = {
            "first_day": "Mon",
            "number_of_days": 3,
            "shifts": [
                {"name": "day", "doctors_needed": 1},
                {"name": "night", "doctors_needed": 1},
            ],
            "doctors": {"Adam": [], "Barbora": [], "Cyril": []},
            "rules": [{"type": "max_shifts_per_day", "max": 1}],
        }
        self.shifts = create_shifts(self.config)
        self.schedule = [("Adam",), ("Barbora",)] * 3

    def create(self, text):
        return Replacement(self.config, self.shifts, [self.schedule], text)

    def test_one_change(self):
        replacement = self.create("1, Adam, 2, 2")
        config = replacement.create_config()
        found = list(find_schedules(config, self.shifts, []))
        expected = [("Adam",), ("Barbora",), ("Cyril",), ("Barbora",), ("Adam",), ("Barbora",)]
        self.assertEqual(found, [expected])
        self.assertIn("day 2 Tue day: Adam -> Cyril", replacement.describe(expected))

    def test_wrong_text(self):
        for text in ("Adam", "2, Adam, 1, 1", "1, Adm, 1, 1", "1, Adam, 3, 2", "1, Adam, 1, 4"):
            with self.assertRaises(ValueError):
                self.create(text)


if __name__ == "__main__":
    unittest.main()
