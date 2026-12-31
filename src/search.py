from itertools import combinations

from rules import is_allowed

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def sort_doctors(config, shift_name):
    preferences = config.get("preferences", {})

    def get_order(doctor):
        if doctor not in preferences:
            return 1
        return 0 if shift_name in preferences[doctor] else 2

    return sorted(config["doctors"], key=get_order)


def create_shifts(config):
    first_weekday = WEEKDAYS.index(config["first_day"])
    shifts = []

    for day in range(config["number_of_days"]):
        weekday = WEEKDAYS[(first_weekday + day) % 7]
        for shift in config["shifts"]:
            if weekday in shift.get("days", WEEKDAYS):
                shifts.append({
                    "day": day,
                    "weekday": weekday,
                    "name": shift["name"],
                    "doctors_needed": shift["doctors_needed"],
                    "doctors": sort_doctors(config, shift["name"]),
                })

    return shifts


def fill_shift(config, shifts, schedule):
    shift = shifts[len(schedule)]
    new_schedules = []

    for group in combinations(shift["doctors"], shift["doctors_needed"]):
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
