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
    last_shift = shifts[len(schedule) - 1]
    return rule["doctor"] not in schedule[-1] or last_shift["weekday"] not in rule["days"]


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


def same_period(rule, first, second):
    return rule["per"] == "period" or first["day"] // 7 == second["day"] // 7


def max_shifts(rule, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]
    count = 0

    for shift, doctors in zip(shifts, schedule):
        if same_period(rule, shift, last_shift) and rule["doctor"] in doctors:
            count += 1

    return count <= rule["max"]


def min_shifts(rule, shifts, schedule):
    last_shift = shifts[len(schedule) - 1]
    possible = 0

    for i, shift in enumerate(shifts):
        if same_period(rule, shift, last_shift):
            if i >= len(schedule) or rule["doctor"] in schedule[i]:
                possible += 1

    return possible >= rule["min"]


def count_present(names, schedule):
    return len([name for name in names if name in schedule[-1]])


def min_qualified(rule, shifts, schedule):
    return count_present(rule["doctors"], schedule) >= rule["min"]


def only_with(rule, shifts, schedule):
    return rule["doctor"] not in schedule[-1] or count_present(rule["others"], schedule) >= 1


def not_together(rule, shifts, schedule):
    return count_present(rule["doctors"], schedule) <= 1


RULES = {
    "max_shifts_per_day": max_shifts_per_day,
    "days_off": days_off,
    "only_shifts": only_shifts,
    "forbidden_next": forbidden_next,
    "max_shifts": max_shifts,
    "min_shifts": min_shifts,
    "min_qualified": min_qualified,
    "only_with": only_with,
    "not_together": not_together,
}


def is_allowed(config, shifts, schedule):
    for rule in config["rules"]:
        check = RULES[rule["type"]]
        if not check(rule, shifts, schedule):
            return False

    return True
