import sys
import tempfile
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))

from results import create_table, save_results

SHIFTS = [
    {"day": 0, "weekday": "Mon", "name": "day"},
    {"day": 0, "weekday": "Mon", "name": "night"},
    {"day": 1, "weekday": "Tue", "name": "night"},
]
SCHEDULE = [("Adam", "Jiří"), ("Eva",), ("<b>",)]


class TestResults(unittest.TestCase):
    def test_table(self):
        table = create_table(SHIFTS, SCHEDULE)
        self.assertIn("<tr><th>1 Mon</th><td>Adam, Jiří</td><td>Eva</td></tr>", table)
        self.assertIn("<tr><th>2 Tue</th><td></td><td>&lt;b&gt;</td></tr>", table)

    def test_save(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "results" / "test.html"
            save_results(path, "Schedules found: 2", SHIFTS, [SCHEDULE, SCHEDULE])
            page = path.read_text(encoding="utf-8")
        self.assertEqual(page.count("<table>"), 2)
        self.assertIn("Schedules found: 2", page)


if __name__ == "__main__":
    unittest.main()
