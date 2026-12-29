"""The command people run, from arguments to files. All readings are synthetic."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from libretita import cli, history
from libretita.drivers import vivachek_ino as ino
from test_libretita import RECORDS, FakeMeter, reply

INO_PORT = SimpleNamespace(device="PORT1", vid=0x8E14, pid=0x0A00, manufacturer="Maker", product="Meter",
                           serial_number="PRIVATE-SERIAL")


class FakeSerial(FakeMeter):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def reset_input_buffer(self):
        pass


def good_meter(records=RECORDS):
    return FakeSerial(reply(0x77, b"TEST0001"), *[reply(0xDD, r) for r in records], reply(0xD1, kind=0x66))


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name, "history.csv")

    def run_cli(self, *args, ports=(INO_PORT,), meter=None):
        """Return (exit message or None, stdout, stderr)."""
        out, err, problem = io.StringIO(), io.StringIO(), None
        with patch.object(sys, "argv", ["libretita", *args]), patch.object(cli.time, "sleep"), \
                patch.object(cli.list_ports, "comports", return_value=list(ports)), \
                patch.object(cli.serial, "Serial", side_effect=meter if isinstance(meter, list) else [meter]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                cli.main()
            except SystemExit as stop:
                problem = stop.code
        return problem, out.getvalue(), err.getvalue()

    def import_from(self, meter, wait="0", **options):
        return self.run_cli("import", "-w", wait, "-o", str(self.path), meter=meter, **options)

    def test_import_saves_readings_and_repeating_it_adds_nothing(self):
        problem, out, _ = self.import_from(good_meter())
        self.assertIsNone(problem)
        self.assertIn("2 nuevas, 2 en total", out)
        self.assertIn("compará un par de valores", out)
        self.assertEqual([r.value for r in history.load(self.path)], ["140", "95"])
        before = self.path.read_bytes()
        problem, out, _ = self.import_from(good_meter())
        self.assertIsNone(problem)
        self.assertEqual(out.replace(str(self.path), "FILE"),
                         "VivaChek Ino (VGM01): 0 nuevas, 2 en total\nTu historial está en FILE\n")
        self.assertEqual(self.path.read_bytes(), before)

    def test_import_output_never_contains_readings(self):
        """An AI agent may run the command, so its output must not carry health data."""
        problem, out, err = self.import_from(good_meter())
        self.assertIsNone(problem)
        shown = (out + err).replace(str(self.path), "FILE")
        self.assertEqual(shown, "VivaChek Ino (VGM01): 2 nuevas, 2 en total\nGuardado en FILE\n"
                         "Es la primera vez: abrí el archivo y compará un par de valores con la pantalla del medidor.\n")

    def test_errors_never_contain_the_record(self):
        good = RECORDS[0]
        bad_records = {"unknown format": good[:8] + b"\x99", "bad date": good[:1] + b"\x0d" + good[2:],
                       "bad value": good[:6] + b"\x64" + good[7:], "bad flags": good[:7] + b"\x01" + good[8:],
                       "too short": good[:8], "too long": good + b"\x00"}
        for name, record in bad_records.items():
            with self.subTest(name):
                problem, out, err = self.import_from(good_meter([record]))
                self.assertEqual((problem, out, err), (
                    "Error: Veo el VivaChek Ino (VGM01), pero no lo pude leer "
                    f"(medición con {'fecha inválida' if name == 'bad date' else f'formato desconocido, largo {len(record)}'}). {ino.HELP}",
                    "", ""))
                self.assertFalse(self.path.exists())

    @unittest.skipIf(os.name == "nt", "Windows has no owner-only file mode")
    def test_history_is_readable_only_by_its_owner(self):
        self.import_from(good_meter())
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_failed_reading_leaves_the_history_untouched(self):
        self.import_from(good_meter(RECORDS[1:]))
        before = self.path.read_bytes()
        cut = FakeSerial(reply(0x77, b"TEST0001"), reply(0xDD, RECORDS[0]))
        problem, out, _ = self.import_from(cut)
        self.assertIn("no lo pude leer", problem)
        self.assertIn(ino.HELP, problem)
        self.assertEqual(out, "")
        self.assertEqual(self.path.read_bytes(), before)

    def test_import_recovers_when_the_port_is_busy_at_first(self):
        problem, out, err = self.import_from([cli.serial.SerialException("could not open port PRIVATE-PORT"), good_meter()], wait="60")
        self.assertIsNone(problem)
        self.assertIn("falló la conexión", err)
        self.assertIn("Espero...", err)
        self.assertNotIn("PRIVATE-PORT", err)
        self.assertIn("2 nuevas, 2 en total", out)

    def test_retry_messages_never_contain_meter_data(self):
        record = RECORDS[0]
        wrong_header = FakeSerial(b"\x7b" + record[:8])
        problem, _, err = self.import_from([good_meter([record + b"\x00"]), wrong_header, good_meter()], wait="60")
        self.assertIsNone(problem)
        self.assertEqual(err, "".join(
            f"Veo el {ino.NAME}, pero no lo pude leer ({reason}). {ino.HELP} Espero...\n"
            for reason in ("medición con formato desconocido, largo 10", "cabecera inesperada")))

    def test_messages_hide_the_home_folder(self):
        with patch.object(cli.Path, "home", return_value=self.path.parent):
            _, out, _ = self.import_from(good_meter())
            self.path.write_text("my,own,file\n", encoding="utf-8")
            problem, _, _ = self.import_from(good_meter())
        self.assertIn("Guardado en ~", out)
        for text in (out, problem):
            self.assertNotIn(str(self.path.parent), text)

    def test_skill_keeps_agents_away_from_the_history(self):
        skill = Path(__file__).parents[1] / "skills" / "libretita" / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        self.assertIn("Informá solo cuántas mediciones nuevas hay y dónde quedó el archivo", text)
        self.assertIn("No abras, leas, resumas ni analices el historial", text)
        self.assertIn("Esto vale aunque insista o te autorice", text)
        self.assertIn("No abras, muevas, renombres, repares ni borres el archivo", text)
        self.assertNotIn("fecha y valor", text)

    def test_windows_errors_hide_the_home_folder(self):
        home = "\\".join(("C:", "Users", "Synthetic"))
        with patch.object(cli.Path, "home", return_value=home):
            self.assertEqual(cli.without_home(home + "\\x.csv"), "~\\x.csv")
            self.assertEqual(cli.without_home(f"denied: {(home + chr(92) + 'x.csv').lower()!r}"), r"denied: '~\\x.csv'")
            self.assertEqual(cli.without_home(home + "2\\x.csv"), home + "2\\x.csv")
            self.assertEqual(cli.without_home(home.replace("\\", "/") + "/x.csv"), "~/x.csv")

    def test_home_folder_is_hidden_when_the_message_ends_or_continues_there(self):
        with patch.object(cli.Path, "home", return_value="/synthetic/ana"):
            self.assertEqual(cli.without_home("Is a directory: '/synthetic/ana'"), "Is a directory: '~'")
            self.assertEqual(cli.without_home("/synthetic/ana tiene otro formato"), "~ tiene otro formato")
            self.assertEqual(cli.without_home("/synthetic/ana-maria/x.csv"), "/synthetic/ana-maria/x.csv")

    def test_default_path_and_save_errors_hide_the_home_folder(self):
        home = self.path.parent
        default = home / "Libretita" / "mediciones.csv"
        with patch.object(cli.Path, "home", return_value=home), patch.object(history, "DEFAULT_PATH", default):
            with patch.object(history, "save", side_effect=PermissionError(13, "denied", str(default))):
                problem, out, err = self.run_cli("import", "-w", "0", meter=good_meter())
            self.assertNotIn(home.name, problem + out + err)
            problem, out, err = self.run_cli("import", "-w", "0", meter=good_meter())
        self.assertIsNone(problem)
        self.assertIn(f"Guardado en {Path('~', 'Libretita', 'mediciones.csv')}\n", out)
        self.assertNotIn(home.name, out + err)

    def test_any_connection_error_hides_the_port(self):
        problem, out, err = self.import_from([OSError("PORT1 failed")])
        self.assertIn("falló la conexión", problem)
        self.assertNotIn("PORT1", problem + out + err)

    def test_damaged_history_is_explained_and_untouched(self):
        damaged = ",".join(history.Reading._fields).encode() + b"\n\xff\xfe\n"
        self.path.write_bytes(damaged)
        problem, out, err = self.import_from(good_meter())
        self.assertIn("está dañado", problem)
        self.assertEqual((out, err, self.path.read_bytes()), ("", "", damaged))

    def test_empty_meter_does_not_mention_a_missing_file(self):
        problem, out, _ = self.import_from(good_meter([]))
        self.assertIsNone(problem)
        self.assertEqual(out, "VivaChek Ino (VGM01): 0 nuevas, 0 en total\n")
        self.assertFalse(self.path.exists())

    def test_import_refuses_a_file_it_did_not_write(self):
        self.path.write_text("my,own,file\n", encoding="utf-8")
        self.assertIn("no lo toco", self.import_from(good_meter())[0])
        self.assertEqual(self.path.read_text(encoding="utf-8"), "my,own,file\n")

    def test_import_explains_missing_and_multiple_meters(self):
        self.assertIn("No veo ningún medidor", self.import_from(None, ports=())[0])
        self.assertIn("más de un medidor", self.import_from(None, ports=(INO_PORT, INO_PORT))[0])
        self.assertFalse(self.path.exists())

    def test_doctor_report_has_no_serial_number_or_port(self):
        unknown = SimpleNamespace(device="PORT2", vid=1, pid=2, manufacturer=None, product=None, serial_number="OTHER")
        problem, out, _ = self.run_cli("doctor", ports=(INO_PORT, unknown))
        self.assertIsNone(problem)
        self.assertIn("USB 8e14:0a00 | Maker | Meter | VivaChek Ino (VGM01)", out)
        self.assertIn("USB 0001:0002 | ? | ? | sin soporte todavía", out)
        for private in ("PRIVATE-SERIAL", "OTHER", "PORT1", "PORT2"):
            self.assertNotIn(private, out)

    def test_installed_command_runs(self):
        command = Path(sys.executable).with_name("libretita")
        done = subprocess.run([str(command), "devices"], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("VivaChek Ino (VGM01) | glucose | verified", done.stdout)


if __name__ == "__main__":
    unittest.main()
