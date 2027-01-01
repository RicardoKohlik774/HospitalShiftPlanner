import os
import sys
import time
import traceback
from multiprocessing import parent_process
from threading import Thread

from log import write_log
from search import find_schedules

BATCH_SIZE = 1000
MAX_DELAY = 0.05
LOG_DELAY = 1


def exit_with_parent(log_path):
    parent_process().join()
    write_log(log_path, "main process is gone, exiting")
    os._exit(1)


def run_process(work, log_path, *args):
    write_log(log_path, f"started, PID {os.getpid()}")
    Thread(target=exit_with_parent, args=(log_path,), daemon=True).start()
    try:
        work(log_path, *args)
    except Exception:
        write_log(log_path, f"crashed\n{traceback.format_exc()}")
        sys.exit(1)


def run_worker(log_path, config, shifts, tasks, results, switch):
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


def check_days(log_path, config, shifts, bad_day, switch):
    rules = [rule for rule in config["rules"] if rule["type"] not in ("min_shifts", "max_changes")]
    day_config = {**config, "rules": rules}

    for day in range(config["number_of_days"]):
        day_shifts = [shift for shift in shifts if shift["day"] == day]
        schedules = find_schedules(day_config, day_shifts, [], switch)
        if next(schedules, None) is None:
            bad_day.value = day + 1
            write_log(log_path, f"day {day + 1} cannot be covered")
            return

    write_log(log_path, "every day can be covered")
