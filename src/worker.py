import time

from search import find_schedules

BATCH_SIZE = 1000
MAX_DELAY = 0.05


def run_worker(config, shifts, tasks, results, switch):
    batch_size = 1 if config["limit"] else BATCH_SIZE
    batch = []
    last_sent = 0

    while True:
        task = tasks.get()
        if task is None:
            break
        for schedule in find_schedules(config, shifts, task, switch):
            batch.append(schedule)
            if len(batch) == batch_size or time.time() - last_sent > MAX_DELAY:
                results.put(batch)
                batch = []
                last_sent = time.time()

    results.put(batch)
    results.put(None)


def check_days(config, shifts, bad_day, switch):
    rules = [rule for rule in config["rules"] if rule["type"] != "min_shifts"]
    day_config = {**config, "rules": rules}

    for day in range(config["number_of_days"]):
        day_shifts = [shift for shift in shifts if shift["day"] == day]
        schedules = find_schedules(day_config, day_shifts, [], switch)
        if next(schedules, None) is None:
            bad_day.value = day + 1
            return
