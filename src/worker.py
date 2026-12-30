import time

from search import find_schedules

BATCH_SIZE = 1000
MAX_DELAY = 0.5


def run_worker(config, shifts, tasks, results, switch):
    batch = []
    last_sent = time.time()

    while True:
        task = tasks.get()
        if task is None:
            break
        for schedule in find_schedules(config, shifts, task, switch):
            batch.append(schedule)
            if len(batch) == BATCH_SIZE or time.time() - last_sent > MAX_DELAY:
                results.put(batch)
                batch = []
                last_sent = time.time()

    results.put(batch)
    results.put(None)
