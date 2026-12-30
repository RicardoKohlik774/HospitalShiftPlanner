import json

REQUIRED_KEYS = [
    "workers", "limit", "timeout", "first_day", "number_of_days", "shifts", "doctors", "rules",
]
RULE_TYPES = ["max_shifts_per_day"]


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
        if rule["type"] not in RULE_TYPES:
            raise ValueError(f"unknown rule {rule['type']}")

    return config
