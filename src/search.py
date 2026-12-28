from itertools import combinations

from rules import is_allowed

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def create_shifts(config):
    first_weekday = WEEKDAYS.index(config["first_day"])
    shifts = []

    for day in range(config["number_of_days"]):
        for shift in config["shifts"]:
            shifts.append({
                "day": day,
                "weekday": WEEKDAYS[(first_weekday + day) % 7],
                "name": shift["name"],
                "doctors_needed": shift["doctors_needed"],
            })

    return shifts


def find_schedules(config, shifts, schedule):
    if len(schedule) == len(shifts):
        yield schedule
        return

    shift = shifts[len(schedule)]
    for group in combinations(config["doctors"], shift["doctors_needed"]):
        new_schedule = schedule + [group]
        if is_allowed(config, shifts, new_schedule):
            yield from find_schedules(config, shifts, new_schedule)
