from multiprocessing import Process, Queue, Value
from queue import Empty

from pause import PauseSwitch
from search import create_shifts, create_tasks
from worker import check_days, run_process, run_worker

TASKS_PER_WORKER = 10
MAX_BATCHES = 100


class ParallelSearch:
    def __init__(self, config, worker_count, log_folder):
        self.shifts = create_shifts(config)
        self.tasks = Queue()
        self.results = Queue(MAX_BATCHES)
        self.switch = PauseSwitch()
        self.workers = []
        self.finished = 0

        for task in create_tasks(config, self.shifts, worker_count * TASKS_PER_WORKER):
            self.tasks.put(task)

        for number in range(1, worker_count + 1):
            self.tasks.put(None)
            log_path = log_folder / f"worker{number}.log"
            args = (run_worker, log_path, config, self.shifts, self.tasks, self.results, self.switch)
            self.workers.append(Process(target=run_process, args=args, daemon=True))

        self.bad_day = Value("i", 0, lock=False)
        log_path = log_folder / "check.log"
        args = (check_days, log_path, config, self.shifts, self.bad_day, self.switch)
        self.checker = Process(target=run_process, args=args, daemon=True)

    def start(self):
        for process in [*self.workers, self.checker]:
            process.start()

    def pause(self):
        self.switch.pause()

    def resume(self):
        self.switch.resume()

    def stop(self):
        self.tasks.cancel_join_thread()
        for process in [*self.workers, self.checker]:
            process.terminate()
            process.join()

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

    def has_crashed(self):
        return any(worker.exitcode for worker in self.workers)
