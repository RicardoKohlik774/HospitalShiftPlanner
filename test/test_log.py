import sys
import tempfile
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))

from log import create_log_folder, read_last_line, write_log


class TestLog(unittest.TestCase):
    def test_write_and_read(self):
        with tempfile.TemporaryDirectory() as temp:
            path = create_log_folder(Path(temp) / "logs") / "worker1.log"
            self.assertEqual(read_last_line(path), "starting")

            write_log(path, "first")
            write_log(path, "second")
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 2)
            self.assertTrue(read_last_line(path).endswith(" second"))


if __name__ == "__main__":
    unittest.main()
