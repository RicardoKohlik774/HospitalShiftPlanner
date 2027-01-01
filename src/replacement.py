EXTRA_CHANGES = 3


class Replacement:
    def __init__(self, config, shifts, schedules, text):
        parts = [part.strip() for part in text.split(",")]
        if len(parts) != 4:
            raise ValueError("write four values separated by commas")

        number, self.first, self.last = int(parts[0]), int(parts[2]), int(parts[3])
        self.doctor = parts[1]
        if not 1 <= number <= len(schedules):
            raise ValueError(f"schedule {number} is not shown")
        if self.doctor not in config["doctors"]:
            raise ValueError(f"unknown doctor {self.doctor}")
        if not 1 <= self.first <= self.last <= config["number_of_days"]:
            raise ValueError("wrong days")

        self.config = config
        self.shifts = shifts
        self.schedule = schedules[number - 1]
        self.changes = self.count_missing()
        self.max_changes = self.changes + EXTRA_CHANGES

    def count_missing(self):
        count = 0
        for shift, doctors in zip(self.shifts, self.schedule):
            if self.first <= shift["day"] + 1 <= self.last and self.doctor in doctors:
                count += 1
        return count

    def create_config(self):
        rules = [
            {"type": "max_changes", "schedule": self.schedule, "max": 0, "to": self.first - 1},
            {"type": "max_changes", "schedule": self.schedule, "max": self.changes, "from": self.first},
            {"type": "days_off", "doctor": self.doctor, "from": self.first, "to": self.last},
        ]
        for rule in self.config["rules"]:
            if rule["type"] != "max_changes":
                rules.append(rule)

        return {**self.config, "limit": 1, "rules": rules}

    def describe(self, new_schedule):
        lines = [f"Replacement for {self.doctor}, days {self.first} to {self.last}"]
        for shift, old, new in zip(self.shifts, self.schedule, new_schedule):
            if set(old) != set(new):
                name = f"day {shift['day'] + 1} {shift['weekday']} {shift['name']}"
                lines.append(f"  {name}: {', '.join(old)} -> {', '.join(new)}")
        return "\n".join(lines) + "\n\n"
