import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))

from search import create_shifts, find_schedules


def find_all(doctors, doctors_needed):
    config = {
        "first_day": "Mon",
        "number_of_days": 2,
        "shifts": [
            {"name": "day", "doctors_needed": doctors_needed},
            {"name": "night", "doctors_needed": doctors_needed},
        ],
        "doctors": doctors,
        "rules": [{"type": "max_shifts_per_day", "max": 1}],
    }
    return list(find_schedules(config, create_shifts(config), []))


class TestSearch(unittest.TestCase):
    def test_two_doctors(self):
        expected = [
            [("Adam",), ("Barbora",), ("Adam",), ("Barbora",)],
            [("Adam",), ("Barbora",), ("Barbora",), ("Adam",)],
            [("Barbora",), ("Adam",), ("Adam",), ("Barbora",)],
            [("Barbora",), ("Adam",), ("Barbora",), ("Adam",)],
        ]
        self.assertEqual(find_all({"Adam": [], "Barbora": []}, 1), expected)

    def test_no_duplicates(self):
        schedules = find_all({"Adam": [], "Barbora": [], "Cyril": [], "David": []}, 2)
        self.assertEqual(len(schedules), 36)
        for schedule in schedules:
            self.assertEqual(schedules.count(schedule), 1)

    def test_weekend_and_preferences(self):
        config = {
            "first_day": "Fri",
            "number_of_days": 2,
            "shifts": [
                {"name": "day", "doctors_needed": 2, "days": ["Fri"]},
                {"name": "day", "doctors_needed": 1, "days": ["Sat"]},
            ],
            "doctors": {"Adam": [], "Ivan": [], "Jana": []},
            "preferences": {"Ivan": ["night"], "Jana": ["day"]},
            "rules": [],
        }
        first = next(find_schedules(config, create_shifts(config), []))
        self.assertEqual(first, [("Jana", "Adam"), ("Jana",)])

    def test_few_doctors(self):
        self.assertEqual(find_all({"Adam": []}, 1), [])


if __name__ == "__main__":
    unittest.main()
