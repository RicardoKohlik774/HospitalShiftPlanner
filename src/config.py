import json

from rules import RULES
from search import WEEKDAYS

REQUIRED_KEYS = [
    "workers", "limit", "timeout", "first_day", "number_of_days", "shifts", "doctors", "rules",
]
RULE_KEYS = [
    "type", "doctor", "doctors", "others", "qualification",
    "days", "from", "to", "shifts", "max", "min", "per",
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

    for shift in config["shifts"]:
        check_names(shift.get("days", []), WEEKDAYS, "day")

    for doctor, shift_names in config.get("preferences", {}).items():
        check_names([doctor], config["doctors"], "doctor")
        check_names(shift_names, get_shift_names(config), "shift")

    for rule in config["rules"]:
        check_rule(rule, config)

    return config


def get_shift_names(config):
    return [shift["name"] for shift in config["shifts"]]


def check_names(names, known_names, kind):
    for name in names:
        if name not in known_names:
            raise ValueError(f"unknown {kind} {name}")


def check_rule(rule, config):
    if rule["type"] not in RULES:
        raise ValueError(f"unknown rule {rule['type']}")

    for key in rule:
        if key not in RULE_KEYS:
            raise ValueError(f"unknown key {key} in rule {rule['type']}")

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

    check_names(names, config["doctors"], "doctor")
    check_names(rule.get("days", []), WEEKDAYS, "day")
    check_names(rule.get("shifts", []), get_shift_names(config), "shift")
