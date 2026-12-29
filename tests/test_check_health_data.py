"""Every sample here is synthetic and built from pieces, so this file passes its own check."""
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from libretita.model import Reading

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
        for text in (HEADER, EMAIL, " ".join(REPLY), "/Users" + "/maria/file"):
            with self.subTest(utf16=text):
                self.assertTrue(check.problems("a.txt", text.encode("utf-16")))
        self.assertTrue(check.problems("h.dat", bytes.fromhex("".join(REPLY))))

    def test_allows_marked_fixtures_and_normal_files(self):
        self.assertEqual(check.problems("reply.hex", b"# Synthetic\n" + " ".join(REPLY).encode()), [])
        for text in ("someone@example.com", "a@users.noreply.github.com", "git@" + "github.com:org/repo",
                     "/home/runner/x", "https://example.com/home/page", "src/home/page", "/users/list", "/Users/you/x", "C:\\Users\\runneradmin\\x"):
            with self.subTest(text):
                self.assertEqual(check.problems("a.md", text.encode()), [])

    def test_recognizes_the_header_the_app_writes(self):
        self.assertTrue(check.HISTORY_HEADER.search(",".join(Reading._fields)))

    def test_marker_must_say_the_data_is_synthetic(self):
        for text in ("not synthetic", "non-synthetic", "unsynthetic", "fixtures/synthetic/a", "synthetic-vendor"):
            with self.subTest(text):
                self.assertTrue(check.problems("a.hex", text.encode()))

    def test_checks_file_names(self):
        self.assertTrue(check.problems(EMAIL + ".md", b"ok"))

    def test_marker_does_not_excuse_exports_or_late_mentions(self):
        self.assertTrue(check.problems("a.csv", b"# synthetic"))
        self.assertTrue(check.problems("a.hex", b"\n" * 9 + b"synthetic"))


class HistoryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.folder = Path(folder.name, "repo")
        self.folder.mkdir()
        os.chdir(self.folder)
        self.git("init", "-b", "main")
        self.commit("ok.txt", "ok")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                        "-c", "core.excludesFile=", *args], check=True, capture_output=True)

    def commit(self, name, text):
        Path(name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-m", "change")

    def run_check(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = check.main(list(args))
        return code, output.getvalue()

    def test_rejects_extra_arguments_instead_of_ignoring_them(self):
        self.assertEqual(self.run_check("HEAD~1", "HEAD")[0], 2)

    def test_each_problem_fails_without_printing_the_content(self):
        samples = {"usb.log": "secret-bytes", "readings.csv": "secret-value", "history.txt": HEADER,
                   "reply.md": " ".join(REPLY), "path.md": "/Users" + "/maria/file", "mail.md": EMAIL}
        for name, text in samples.items():
            with self.subTest(name):
                self.commit(name, text)
                code, output = self.run_check("HEAD~1..HEAD")
                self.assertEqual(code, 1)
                self.assertIn(name, output)
                self.assertNotIn(text, output)

    def test_does_not_print_a_name_with_personal_data(self):
        self.commit(EMAIL + ".md", "ok")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertNotIn(EMAIL, output)

    def test_finds_a_file_deleted_in_a_later_commit(self):
        self.commit("notes.txt", EMAIL)
        Path("notes.txt").unlink()
        self.git("add", "-A")
        self.git("commit", "-m", "remove")
        self.assertEqual(self.run_check()[0], 1)
        self.assertEqual(self.run_check("HEAD~1..HEAD")[0], 0)
        self.assertEqual(self.run_check("HEAD..HEAD")[0], 1)

    def test_finds_data_added_in_a_merge(self):
        self.git("checkout", "-b", "side")
        self.commit("side.txt", "ok")
        self.git("checkout", "main")
        self.commit("main.txt", "ok")
        self.git("merge", "--no-commit", "--no-ff", "side")
        self.commit("merge.txt", EMAIL)
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("merge.txt", output)

    def test_refuses_an_incomplete_clone(self):
        self.commit("second.txt", "ok")
        self.git("clone", "--depth=1", self.folder.as_uri(), "../shallow")
        os.chdir("../shallow")
        self.assertEqual(self.run_check()[0], 2)


if __name__ == "__main__":
    unittest.main()
