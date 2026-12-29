from search import find_schedules


def run_worker(config, shifts, tasks, results):
    while True:
        task = tasks.get()
        if task is None:
            break
        for schedule in find_schedules(config, shifts, task):
            results.put(schedule)

    results.put(None)
