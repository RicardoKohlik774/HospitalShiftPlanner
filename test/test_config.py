import json
import sys
import tempfile
import unittest
from pathlib import Path


sys.path.append(str(Path(__file__).parent.parent / "src"))

from config import load_config


def save_and_load(config):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        return load_config(path)


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.config = {
            "workers": 2,
            "limit": None,
            "timeout": None,
            "first_day": "Mon",
            "number_of_days": 2,
            "shifts": [{"name": "day", "doctors_needed": 1}],
            "doctors": {"Adam": [], "Barbora": []},
            "rules": [{"type": "max_shifts_per_day", "max": 1}],
        }

    def test_valid_config(self):
        self.assertEqual(save_and_load(self.config), self.config)

    def test_missing_key(self):
        del self.config["doctors"]
        with self.assertRaisesRegex(ValueError, "doctors is missing"):
            save_and_load(self.config)

    def test_no_workers(self):
        self.config["workers"] = 0
        with self.assertRaisesRegex(ValueError, "at least 1"):
            save_and_load(self.config)

    def test_wrong_limit(self):
        self.config["limit"] = 0
        with self.assertRaisesRegex(ValueError, "limit must be above 0"):
            save_and_load(self.config)

    def test_unknown_rule(self):
        self.config["rules"] = [{"type": "nonsense"}]
        with self.assertRaisesRegex(ValueError, "unknown rule nonsense"):
            save_and_load(self.config)

    def test_unknown_key(self):
        self.config["rules"] = [{"type": "days_off", "doctor": "Adam", "form": 8}]
        with self.assertRaisesRegex(ValueError, "unknown key form"):
            save_and_load(self.config)

    def test_unknown_doctor(self):
        self.config["rules"] = [{"type": "days_off", "doctor": "Adm", "days": ["Mon"]}]
        with self.assertRaisesRegex(ValueError, "unknown doctor Adm"):
            save_and_load(self.config)


if __name__ == "__main__":
    unittest.main()
