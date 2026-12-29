from multiprocessing import Process, Queue

from search import create_shifts, create_tasks
from worker import run_worker

TASKS_PER_WORKER = 10


def find_parallel(config, worker_count):
    shifts = create_shifts(config)
    tasks = Queue()
    results = Queue()

    for task in create_tasks(config, shifts, worker_count * TASKS_PER_WORKER):
        tasks.put(task)
    for _ in range(worker_count):
        tasks.put(None)

    workers = []
    for _ in range(worker_count):
        worker = Process(target=run_worker, args=(config, shifts, tasks, results))
        worker.start()
        workers.append(worker)

    finished = 0
    while finished < worker_count:
        schedule = results.get()
        if schedule is None:
            finished += 1
        else:
            yield schedule

    for worker in workers:
        worker.join()
