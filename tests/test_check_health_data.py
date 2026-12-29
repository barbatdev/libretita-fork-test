"""Every sample here is synthetic and built from pieces, so this file passes its own check."""
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / ".github/scripts/check_health_data.py"
spec = importlib.util.spec_from_file_location("check_health_data", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

HEADER = ",".join(reversed("raw serial device pulse unit value kind time".split()))
REPLY = ["7b", "01", "20", "01", "10", "dd", "aa"]
EMAIL = "someone" + "@" + "mail.test"


class ProblemsTest(unittest.TestCase):
    def test_blocks_personal_data(self):
        samples = {
            "readings.csv": "a,b", "readings.CSV.tmp": "a,b", "notes.txt": HEADER,
            "usb.log": "bytes", "a.md": " ".join(REPLY), "b.py": "".join(REPLY),
            "c.py": "".join("\\x" + b for b in REPLY), "d.py": ", ".join("0x" + b for b in REPLY),
            "e.md": "/Users" + "/maria/file", "f.md": "C:\\" + "Users\\maria", "g.md": EMAIL,
            "h.md": "someone" + "@" + "myexample.com",
        }
        for path, text in samples.items():
            with self.subTest(path):
                self.assertTrue(check.problems(path, text.encode()))
        self.assertTrue(check.problems("h.dat", bytes.fromhex("".join(REPLY))))

    def test_allows_marked_fixtures_and_normal_files(self):
        self.assertEqual(check.problems("reply.hex", b"# Synthetic\n" + " ".join(REPLY).encode()), [])
        self.assertEqual(check.problems("a.md", b"Write to someone@example.com"), [])

    def test_marker_does_not_excuse_exports_or_late_mentions(self):
        self.assertTrue(check.problems("a.csv", b"# synthetic"))
        self.assertTrue(check.problems("a.hex", b"\n" * 9 + b"synthetic"))


class HistoryTest(unittest.TestCase):
    def test_rejects_extra_arguments_instead_of_ignoring_them(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check.main(["HEAD~1", "HEAD"]), 2)

    def test_finds_deleted_file_without_printing_its_content(self):
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
                                "-c", "commit.gpgsign=false", *args], cwd=folder, check=True, capture_output=True)
            git("init")
            secret = Path(folder, "notes.txt")
            secret.write_text(EMAIL)
            git("add", "."), git("commit", "-m", "add")
            secret.unlink()
            Path(folder, "ok.txt").write_text("ok")
            git("add", "-A"), git("commit", "-m", "remove")
            before, output = os.getcwd(), io.StringIO()
            os.chdir(folder)
            try:
                with contextlib.redirect_stdout(output):
                    self.assertEqual(check.main([]), 1)
                    self.assertEqual(check.main(["HEAD~1..HEAD"]), 0)
            finally:
                os.chdir(before)
            self.assertIn("notes.txt", output.getvalue())
            self.assertNotIn(EMAIL, output.getvalue())


if __name__ == "__main__":
    unittest.main()
