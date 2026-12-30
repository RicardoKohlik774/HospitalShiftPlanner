import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from config import load_config
from parallel import ParallelSearch

CONFIG_PATH = Path(__file__).parent.parent / "config.json"
MAX_SHOWN = 100

ACTIVE_BUTTONS = {
    "ready": ["Start", "Exit"],
    "running": ["Status", "Pause", "Restart", "Exit"],
    "paused": ["Status", "Resume", "Restart", "Exit"],
    "finished": ["Start", "Status", "Exit"],
}


class App:
    def __init__(self):
        self.search = None
        self.state = "ready"
        self.found = 0

        self.window = tk.Tk()
        self.window.title("Hospital Shift Planner")
        self.window.geometry("900x600")
        self.window.protocol("WM_DELETE_WINDOW", self.exit)

        button_bar = tk.Frame(self.window)
        button_bar.pack(pady=10)

        actions = {
            "Start": self.start,
            "Status": self.show_status,
            "Pause": self.pause,
            "Resume": self.resume,
            "Restart": self.restart,
            "Exit": self.exit,
        }
        self.buttons = {}
        for name, action in actions.items():
            button = tk.Button(button_bar, text=name, width=10, command=action)
            button.pack(side="left", padx=5)
            self.buttons[name] = button

        self.info = tk.Label(self.window)
        self.info.pack()
        self.workers_info = tk.Label(self.window, justify="left")
        self.workers_info.pack()
        self.output = ScrolledText(self.window)
        self.output.pack(fill="both", expand=True, padx=10, pady=10)

        self.set_state("ready")
        self.update()

    def set_state(self, state):
        self.state = state
        for name, button in self.buttons.items():
            button["state"] = "normal" if name in ACTIVE_BUTTONS[state] else "disabled"
        self.show_info()

    def show_info(self):
        self.info["text"] = f"State: {self.state}, schedules found: {self.found}"

    def start(self):
        self.found = 0
        self.output.delete("1.0", "end")
        self.workers_info["text"] = ""
        try:
            config = load_config(CONFIG_PATH)
            self.search = ParallelSearch(config, config["workers"])
        except (OSError, ValueError, KeyError) as error:
            self.set_state("ready")
            messagebox.showerror("Wrong configuration", str(error))
            return

        self.search.start()
        self.set_state("running")

    def pause(self):
        self.search.pause()
        self.set_state("paused")

    def resume(self):
        self.search.resume()
        self.set_state("running")

    def restart(self):
        self.search.stop()
        self.start()

    def exit(self):
        if self.search:
            self.search.stop()
        self.window.destroy()

    def show_status(self):
        lines = []
        for number, worker in enumerate(self.search.workers, 1):
            activity = self.state if worker.is_alive() else "finished"
            lines.append(f"Worker {number} (PID {worker.pid}): {activity}")
        self.workers_info["text"] = "\n".join(lines)

    def update(self):
        if self.state in ("running", "paused"):
            end = time.time() + 0.03
            while time.time() < end and not self.search.is_done():
                self.show_schedules(self.search.read(0.01))
            self.show_info()
            if self.search.is_done():
                self.set_state("finished")

        self.window.after(20, self.update)

    def show_schedules(self, schedules):
        for schedule in schedules:
            self.found += 1
            if self.found <= MAX_SHOWN:
                self.output.insert("end", f"Schedule {self.found}\n")
                for shift, doctors in zip(self.search.shifts, schedule):
                    names = ", ".join(doctors)
                    self.output.insert("end", f"  {shift['weekday']} {shift['name']}: {names}\n")


if __name__ == "__main__":
    App().window.mainloop()
