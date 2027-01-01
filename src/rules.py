def is_active(rule, shift):
    day = shift["day"] + 1
    if day < rule.get("from", day) or day > rule.get("to", day):
        return False
    return "days" not in rule or shift["weekday"] in rule["days"]


def max_shifts_per_day(rule, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]

    for doctor in schedule[-1]:
        count = 0
        for shift, doctors in zip(shifts, schedule):
            if shift["day"] == last_shift["day"] and doctor in doctors:
                count += 1
        if count > rule["max"]:
            return False

    return True


def days_off(rule, shifts, schedule):
    return rule["doctor"] not in schedule[-1]


def only_shifts(rule, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]
    return rule["doctor"] not in schedule[-1] or last_shift["name"] in rule["shifts"]


def forbidden_next(rule, shifts, schedule):
    first, second = rule["shifts"]
    last_shift = shifts[len(schedule) - 1]
    if last_shift["name"] != second:
        return True

    for shift, doctors in zip(shifts, schedule):
        if shift["day"] == last_shift["day"] - 1 and shift["name"] == first:
            for doctor in schedule[-1]:
                if doctor in doctors and rule.get("doctor", doctor) == doctor:
                    return False

    return True


def is_counted(rule, shift, last_shift):
    if rule["per"] == "week" and shift["day"] // 7 != last_shift["day"] // 7:
        return False
    if "shifts" in rule and shift["name"] not in rule["shifts"]:
        return False
    return is_active(rule, shift)


def max_shifts(rule, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]
    count = 0

    for shift, doctors in zip(shifts, schedule):
        if is_counted(rule, shift, last_shift) and rule["doctor"] in doctors:
            count += 1

    return count <= rule["max"]


def min_shifts(rule, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]
    possible = 0

    for i, shift in enumerate(shifts):
        if is_counted(rule, shift, last_shift):
            if i >= len(schedule) or rule["doctor"] in schedule[i]:
                possible += 1

    return possible >= rule["min"]


def max_days_in_row(rule, shifts, schedule):
    last_day = shifts[len(schedule) - 1]["day"]
    worked_days = []

    for shift, doctors in zip(shifts, schedule):
        if rule["doctor"] in doctors:
            worked_days.append(shift["day"])

    for day in range(last_day - rule["max"], last_day + 1):
        if day not in worked_days:
            return True

    return False


def count_present(names, schedule):
    return len([name for name in names if name in schedule[-1]])


def min_qualified(rule, shifts, schedule):
    return count_present(rule["doctors"], schedule) >= rule["min"]


def only_with(rule, shifts, schedule):
    return rule["doctor"] not in schedule[-1] or count_present(rule["others"], schedule) >= 1


def not_together(rule, shifts, schedule):
    return count_present(rule["doctors"], schedule) <= 1


def max_changes(rule, shifts, schedule):
    changes = 0
    for shift, old, new in zip(shifts, rule["schedule"], schedule):
        if is_active(rule, shift):
            changes += len(set(new) - set(old))
    return changes <= rule["max"]


RULES = {
    "max_shifts_per_day": max_shifts_per_day,
    "days_off": days_off,
    "only_shifts": only_shifts,
    "forbidden_next": forbidden_next,
    "max_shifts": max_shifts,
    "min_shifts": min_shifts,
    "max_days_in_row": max_days_in_row,
    "min_qualified": min_qualified,
    "only_with": only_with,
    "not_together": not_together,
    "max_changes": max_changes,
}


def is_allowed(config, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]

    for rule in config["rules"]:
        check = RULES[rule["type"]]
        if is_active(rule, last_shift) and not check(rule, shifts, schedule):
            return False

    return True
