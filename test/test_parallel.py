import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))

from parallel import ParallelSearch
from search import create_shifts, find_schedules


def read_all(search):
    schedules = []
    while not search.is_done():
        schedules += search.read(1)
    return schedules


class TestParallel(unittest.TestCase):
    def setUp(self):
        self.config = {
            "limit": None,
            "first_day": "Mon",
            "number_of_days": 3,
            "shifts": [
                {"name": "day", "doctors_needed": 1},
                {"name": "night", "doctors_needed": 1},
            ],
            "doctors": {"Adam": [], "Barbora": [], "Cyril": []},
            "rules": [{"type": "max_shifts_per_day", "max": 1}],
        }
        self.search = ParallelSearch(self.config, 3)

    def tearDown(self):
        self.search.stop()

    def test_same_result(self):
        single = list(find_schedules(self.config, create_shifts(self.config), []))
        self.search.start()
        parallel = read_all(self.search)

        self.assertEqual(len(single), 216)
        self.assertEqual(sorted(parallel), sorted(single))

    def test_pause(self):
        self.search.start()
        self.search.pause()
        self.assertEqual(self.search.read(1), [])

        self.search.resume()
        self.assertEqual(len(read_all(self.search)), 216)

    def test_stop(self):
        self.search.start()
        self.search.stop()
        for worker in self.search.workers:
            self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
