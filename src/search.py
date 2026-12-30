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


def fill_shift(config, shifts, schedule):
    shift = shifts[len(schedule)]
    new_schedules = []

    for group in combinations(config["doctors"], shift["doctors_needed"]):
        new_schedule = schedule + [group]
        if is_allowed(config, shifts, new_schedule):
            new_schedules.append(new_schedule)

    return new_schedules


def find_schedules(config, shifts, schedule, switch=None):
    if len(schedule) == len(shifts):
        yield schedule
        return

    if switch:
        switch.wait()

    for new_schedule in fill_shift(config, shifts, schedule):
        yield from find_schedules(config, shifts, new_schedule, switch)


def create_tasks(config, shifts, min_tasks):
    tasks = [[]]

    for shift in shifts:
        if len(tasks) >= min_tasks:
            break
        new_tasks = []
        for task in tasks:
            new_tasks += fill_shift(config, shifts, task)
        tasks = new_tasks

    return tasks
