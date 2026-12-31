import sys
import tempfile
import time
import unittest
from multiprocessing import Process
from pathlib import Path

PROJECT = Path(__file__).parent.parent
sys.path.append(str(PROJECT / "src"))

from config import load_config
from parallel import ParallelSearch
from search import create_shifts, find_schedules
from worker import run_process, run_worker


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
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.logs = Path(temp.name)
        self.search = ParallelSearch(self.config, 3, self.logs)

    def tearDown(self):
        self.search.stop()

    def test_same_result(self):
        single = list(find_schedules(self.config, create_shifts(self.config), []))
        self.search.start()
        parallel = read_all(self.search)

        self.assertEqual(len(single), 216)
        self.assertEqual(sorted(parallel), sorted(single))

    def test_log_all_tasks(self):
        self.search.start()
        read_all(self.search)
        for worker in self.search.workers:
            worker.join()

        text = "".join(path.read_text(encoding="utf-8") for path in self.logs.glob("worker*.log"))
        tasks = [line.split("task: ")[1] for line in text.splitlines() if "searching task" in line]
        self.assertEqual(len(tasks), 36)
        self.assertEqual(len(set(tasks)), 36)
        self.assertEqual(text.count("task done"), 36)

    def test_pause(self):
        self.search.start()
        self.search.pause()
        self.assertEqual(self.search.read(1), [])

        self.search.resume()
        self.assertEqual(len(read_all(self.search)), 216)

    def test_bad_day(self):
        self.search = ParallelSearch(load_config(PROJECT / "examples" / "R5X.json"), 1, self.logs)
        self.search.start()
        end = time.time() + 10
        while not self.search.bad_day.value and time.time() < end:
            time.sleep(0.01)
        self.assertEqual(self.search.bad_day.value, 5)

    def test_crash(self):
        self.search.start()
        self.assertFalse(self.search.has_crashed())
        self.search.pause()
        self.search.workers[0].kill()
        self.search.workers[0].join()
        self.assertTrue(self.search.has_crashed())

    def test_error_in_log(self):
        self.search.start()
        path = self.logs / "broken.log"
        process = Process(target=run_process, args=(run_worker, path))
        process.start()
        process.join()
        self.assertEqual(process.exitcode, 1)
        self.assertIn("TypeError", path.read_text(encoding="utf-8"))

    def test_stop(self):
        self.search.start()
        self.search.stop()
        for worker in self.search.workers:
            self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
