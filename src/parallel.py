from multiprocessing import Process, Queue
from queue import Empty

from pause import PauseSwitch
from search import create_shifts, create_tasks
from worker import run_worker

TASKS_PER_WORKER = 10
MAX_BATCHES = 100


class ParallelSearch:
    def __init__(self, config, worker_count):
        self.shifts = create_shifts(config)
        self.tasks = Queue()
        self.results = Queue(MAX_BATCHES)
        self.switch = PauseSwitch()
        self.workers = []
        self.finished = 0

        for task in create_tasks(config, self.shifts, worker_count * TASKS_PER_WORKER):
            self.tasks.put(task)

        args = (config, self.shifts, self.tasks, self.results, self.switch)
        for _ in range(worker_count):
            self.tasks.put(None)
            self.workers.append(Process(target=run_worker, args=args, daemon=True))

    def start(self):
        for worker in self.workers:
            worker.start()

    def pause(self):
        self.switch.pause()

    def resume(self):
        self.switch.resume()

    def stop(self):
        self.tasks.cancel_join_thread()
        for worker in self.workers:
            worker.terminate()
            worker.join()

    def read(self, timeout):
        try:
            batch = self.results.get(timeout=timeout)
        except Empty:
            return []

        if batch is None:
            self.finished += 1
            return []
        return batch

    def is_done(self):
        return self.finished == len(self.workers)
