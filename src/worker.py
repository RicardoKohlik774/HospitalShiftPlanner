import os
import time

from log import write_log
from search import find_schedules

BATCH_SIZE = 1000
MAX_DELAY = 0.05
LOG_DELAY = 1


def run_worker(config, shifts, tasks, results, switch, log_path):
    write_log(log_path, f"started, PID {os.getpid()}")
    batch_size = 1 if config["limit"] else BATCH_SIZE
    batch = []
    last_sent = 0

    while True:
        task = tasks.get()
        if task is None:
            break

        name = " | ".join(", ".join(group) for group in task)
        write_log(log_path, f"searching task: {name}")
        found = 0
        last_log = time.time()
        for schedule in find_schedules(config, shifts, task, switch):
            found += 1
            batch.append(schedule)
            if len(batch) == batch_size or time.time() - last_sent > MAX_DELAY:
                results.put(batch)
                batch = []
                last_sent = time.time()
                if last_sent - last_log > LOG_DELAY:
                    write_log(log_path, f"found {found} so far in task: {name}")
                    last_log = last_sent
        write_log(log_path, f"task done, found {found}: {name}")

    results.put(batch)
    results.put(None)
    write_log(log_path, "finished, no tasks left")


def check_days(config, shifts, bad_day, switch, log_path):
    write_log(log_path, f"checking days, PID {os.getpid()}")
    rules = [rule for rule in config["rules"] if rule["type"] != "min_shifts"]
    day_config = {**config, "rules": rules}

    for day in range(config["number_of_days"]):
        day_shifts = [shift for shift in shifts if shift["day"] == day]
        schedules = find_schedules(day_config, day_shifts, [], switch)
        if next(schedules, None) is None:
            bad_day.value = day + 1
            write_log(log_path, f"day {day + 1} cannot be covered")
            return

    write_log(log_path, "every day can be covered")
