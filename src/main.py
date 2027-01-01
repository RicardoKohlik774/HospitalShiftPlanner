import json
import sys
import time
import tkinter as tk
import webbrowser
from multiprocessing import freeze_support
from pathlib import Path
from tkinter import messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText

from config import load_config
from log import create_log_folder, read_last_line, write_log
from parallel import ParallelSearch
from replacement import Replacement
from results import save_results

if hasattr(sys, "frozen"):
    APP_PATH = Path(sys.executable).parent
else:
    APP_PATH = Path(__file__).parent.parent

CONFIG_PATH = APP_PATH / "config.json"
LOGS_PATH = APP_PATH / "logs"
RESULTS_PATH = APP_PATH / "results"
MAX_SHOWN = 100

ACTIVE_BUTTONS = {
    "ready": ["Start", "Exit"],
    "running": ["Status", "Results", "Pause", "Restart", "Exit"],
    "paused": ["Status", "Results", "Resume", "Restart", "Exit"],
    "finished": ["Start", "Status", "Results", "Replace", "Exit"],
}


class App:
    def __init__(self):
        self.search = None
        self.replacement = None
        self.state = "ready"
        self.found = 0
        self.schedules = []
        self.elapsed = 0
        self.last_update = 0
        self.reason = ""

        self.window = tk.Tk()
        self.window.title("Hospital Shift Planner")
        self.window.geometry("900x600")
        self.window.protocol("WM_DELETE_WINDOW", self.exit)

        button_bar = tk.Frame(self.window)
        button_bar.pack(pady=10)

        actions = {
            "Start": self.start,
            "Status": self.show_status,
            "Results": self.show_results,
            "Replace": self.replace,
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
        self.info["text"] = (
            f"State: {self.state} {self.reason}\n"
            f"Schedules found: {self.found}, time: {self.elapsed:.1f} s"
        )

    def clear(self):
        self.found = 0
        self.schedules = []
        self.elapsed = 0
        self.reason = ""
        self.output.delete("1.0", "end")
        self.workers_info["text"] = ""

    def start(self):
        self.replacement = None
        self.clear()
        try:
            self.run(load_config(CONFIG_PATH))
        except (OSError, ValueError, KeyError) as error:
            self.set_state("ready")
            messagebox.showerror("Wrong configuration", str(error))

    def run(self, config):
        self.config = config
        self.log_folder = create_log_folder(LOGS_PATH)
        self.search = ParallelSearch(config, config["workers"], self.log_folder)
        self.log(f"started with config {json.dumps(self.config, ensure_ascii=False)}")
        self.search.start()
        self.last_update = time.time()
        self.set_state("running")

    def log(self, text):
        write_log(self.log_folder / "main.log", f"{text}, schedules found: {self.found}")

    def pause(self):
        self.search.pause()
        self.log("paused")
        self.set_state("paused")

    def resume(self):
        self.search.resume()
        self.log("resumed")
        self.set_state("running")

    def restart(self):
        self.search.stop()
        self.log("restarted")
        self.start()

    def exit(self):
        if self.search:
            self.search.stop()
            self.log("exit")
        self.window.destroy()

    def show_status(self):
        lines = []
        for number, worker in enumerate(self.search.workers, 1):
            activity = self.state if worker.is_alive() else "finished"
            last_line = read_last_line(self.log_folder / f"worker{number}.log")
            lines.append(f"Worker {number} (PID {worker.pid}): {activity}, {last_line}")
        self.workers_info["text"] = "\n".join(lines)

    def show_results(self):
        path = RESULTS_PATH / f"{self.log_folder.name}.html"
        title = f"Schedules found: {self.found} {self.reason}"
        try:
            save_results(path, title, self.search.shifts, self.schedules)
        except OSError as error:
            messagebox.showerror("Results not saved", str(error))
            return
        webbrowser.open(path.as_uri())

    def replace(self):
        text = simpledialog.askstring(
            "Replace a doctor",
            "Schedule number, doctor, first day off, last day off\nExample: 1, Eva, 3, 5",
        )
        if not text:
            return
        try:
            self.replacement = Replacement(self.config, self.search.shifts, self.schedules, text)
        except ValueError as error:
            messagebox.showerror("Wrong replacement", str(error))
            return

        self.clear()
        self.run(self.replacement.create_config())

    def check_replacement(self):
        if self.found:
            self.finish(f"(replacement found, changes: {self.replacement.changes})")
            self.output.insert("1.0", self.replacement.describe(self.schedules[0]))
        elif self.replacement.changes < self.replacement.max_changes:
            self.search.stop()
            self.replacement.changes += 1
            self.run(self.replacement.create_config())
        else:
            self.finish(f"(no replacement with up to {self.replacement.changes} changes)")
            self.config = self.replacement.config
            self.show_schedules([self.replacement.schedule])

    def update(self):
        now = time.time()
        if self.state == "running":
            self.elapsed += now - self.last_update
        self.last_update = now

        if self.state in ("running", "paused"):
            while time.time() < now + 0.03 and not self.search.is_done():
                self.show_schedules(self.search.read(0.01))
            self.show_info()
            self.check_end()

        self.window.after(20, self.update)

    def check_end(self):
        if self.replacement and (self.found or self.search.is_done()):
            self.check_replacement()
        elif self.found == self.config["limit"]:
            self.finish("(limit reached)")
        elif self.search.bad_day.value and not self.replacement:
            self.finish(f"(no schedule exists, day {self.search.bad_day.value} cannot be covered)")
        elif self.search.is_done():
            self.finish("(all schedules found)" if self.found else "(no schedule exists)")
        elif self.search.has_crashed():
            self.finish("(a worker crashed, some schedules are missing)")
        elif self.config["timeout"] and self.elapsed >= self.config["timeout"]:
            self.finish("(time is up)")

    def finish(self, reason):
        self.search.stop()
        self.log(f"finished {reason}")
        self.reason = reason
        self.set_state("finished")

    def show_schedules(self, schedules):
        for schedule in schedules:
            if self.found == self.config["limit"]:
                return
            self.found += 1
            if self.found <= MAX_SHOWN:
                self.schedules.append(schedule)
                self.output.insert("end", f"Schedule {self.found}\n")
                for shift, doctors in zip(self.search.shifts, schedule):
                    names = ", ".join(doctors)
                    self.output.insert("end", f"  {shift['weekday']} {shift['name']}: {names}\n")


if __name__ == "__main__":
    freeze_support()
    App().window.mainloop()
