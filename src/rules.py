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


RULES = {"max_shifts_per_day": max_shifts_per_day}


def is_allowed(config, shifts, schedule):
    for rule in config["rules"]:
        check = RULES[rule["type"]]
        if not check(rule, shifts, schedule):
            return False

    return True
