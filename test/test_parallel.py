import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))

from parallel import find_parallel
from search import create_shifts, find_schedules


class TestParallel(unittest.TestCase):
    def test_same_result(self):
        config = {
            "first_day": "Mon",
            "number_of_days": 3,
            "shifts": [
                {"name": "day", "doctors_needed": 1},
                {"name": "night", "doctors_needed": 1},
            ],
            "doctors": {"Adam": [], "Barbora": [], "Cyril": []},
            "rules": [{"type": "max_shifts_per_day", "max": 1}],
        }
        single = list(find_schedules(config, create_shifts(config), []))
        parallel = list(find_parallel(config, 3))

        self.assertEqual(len(single), 216)
        self.assertEqual(sorted(parallel), sorted(single))


if __name__ == "__main__":
    unittest.main()
