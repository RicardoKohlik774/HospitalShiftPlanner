import os
from datetime import datetime


def create_log_folder(logs_path):
    folder = logs_path / datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    folder.mkdir(parents=True)
    return folder


def write_log(path, text):
    now = datetime.now().isoformat(sep=" ", timespec="milliseconds")
    with open(path, "a", encoding="utf-8") as file:
        file.write(f"{now} {text}\n")
        file.flush()
        os.fsync(file.fileno())


def read_last_line(path):
    if not path.exists():
        return "starting"
    return path.read_text(encoding="utf-8").splitlines()[-1]
