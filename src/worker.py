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
