import json

from rules import RULES
from search import WEEKDAYS

REQUIRED_KEYS = [
    "workers", "limit", "timeout", "first_day", "number_of_days", "shifts", "doctors", "rules",
]


def load_config(path):
    with open(path, encoding="utf-8") as file:
        config = json.load(file)

    for key in REQUIRED_KEYS:
        if key not in config:
            raise ValueError(f"{key} is missing")

    if config["workers"] < 1:
        raise ValueError("workers must be at least 1")

    for key in ("limit", "timeout"):
        if config[key] is not None and config[key] <= 0:
            raise ValueError(f"{key} must be above 0 or null")

    for rule in config["rules"]:
        check_rule(rule, config)

    return config


def check_rule(rule, config):
    if rule["type"] not in RULES:
        raise ValueError(f"unknown rule {rule['type']}")

    if rule["type"] == "min_qualified":
        rule["doctors"] = []
        for name, qualifications in config["doctors"].items():
            if rule["qualification"] in qualifications:
                rule["doctors"].append(name)
        if not rule["doctors"]:
            raise ValueError(f"nobody has qualification {rule['qualification']}")

    names = rule.get("doctors", []) + rule.get("others", [])
    if "doctor" in rule:
        names.append(rule["doctor"])
    for name in names:
        if name not in config["doctors"]:
            raise ValueError(f"unknown doctor {name}")

    for day in rule.get("days", []):
        if day not in WEEKDAYS:
            raise ValueError(f"unknown day {day}")

    shift_names = [shift["name"] for shift in config["shifts"]]
    for name in rule.get("shifts", []):
        if name not in shift_names:
            raise ValueError(f"unknown shift {name}")
