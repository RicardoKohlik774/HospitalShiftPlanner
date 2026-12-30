from multiprocessing import Event, Value


class PauseSwitch:
    def __init__(self):
        self.paused = Value("b", 0, lock=False)
        self.running = Event()
        self.running.set()

    def pause(self):
        self.running.clear()
        self.paused.value = 1

    def resume(self):
        self.paused.value = 0
        self.running.set()

    def wait(self):
        if self.paused.value:
            self.running.wait()
