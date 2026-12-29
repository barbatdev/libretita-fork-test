"""All frames here are synthetic: never commit someone's real readings or serial number."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from libretita import history
from libretita.drivers import load_drivers, vivachek_ino as ino
from libretita.model import MeterError, Reading

RECORDS = [bytes([26, 1, 2, 8, 30, 1, 40, 0, 0x11]), bytes([26, 1, 1, 7, 5, 0, 95, 0, 0x11])]


def reply(command, data=b"", kind=0xAA):
    return ino.build_frame(ino.METER_HEADER, command, kind, data)


class FakeMeter:
    def __init__(self, *frames):
        self.replies = io.BytesIO(b"".join(frames))
        self.sent = []

    def write(self, data):
        self.sent.append(data)

    def read(self, size):
        return self.replies.read(size)


class InoTest(unittest.TestCase):
    def test_reads_whole_history_with_read_requests_only(self):
        meter = FakeMeter(reply(0x77, b"TEST0001"), *[reply(0xDD, r) for r in RECORDS], reply(0xD1, kind=0x66))
        with patch.object(ino.time, "sleep"):
            readings = ino.read(meter)
        self.assertEqual([(r.time, r.kind, r.value, r.unit, r.serial) for r in readings], [
            ("2026-01-02 08:30", "glucose", "140", "mg/dL", "TEST0001"),
            ("2026-01-01 07:05", "glucose", "95", "mg/dL", "TEST0001")])
        # Exact bytes the real meter answers to.
        self.assertEqual([s.hex() for s in meter.sent],
                         ["7b011001207755000001" + "0b0b047d", "7b01100120dd550000030a060c7d"])

    def test_corrupt_or_truncated_frame_is_rejected(self):
        frame = bytearray(reply(0xDD, RECORDS[0]))
        with self.assertRaisesRegex(MeterError, "no responde"):
            ino.read_frame(io.BytesIO(frame[:-1]))
        frame[15] ^= 1
        with self.assertRaisesRegex(MeterError, "CRC"):
            ino.read_frame(io.BytesIO(frame))

    def test_unknown_record_is_rejected_instead_of_guessed(self):
        for position, byte in ((1, 13), (6, 100), (7, 0x0A), (8, 0x55)):
            data = bytearray(RECORDS[0])
            data[position] = byte
            with self.subTest(position=position), self.assertRaises(MeterError):
                ino.parse_record(bytes(data), "TEST0001")


class HistoryTest(unittest.TestCase):
    def test_merge_keeps_old_readings_and_adds_only_new(self):
        a, b, c = (ino.parse_record(bytes([26, 1, day, 8, 0, 1, 0, 0, 0x11]), "T") for day in (1, 2, 3))
        self.assertEqual(history.merge([b, a], [c, b]), ([c, b, a], [c]))
        self.assertEqual(history.merge([a], [a, a]), ([a, a], [a]))

    def test_round_trip_and_foreign_file_is_left_alone(self):
        pressure = Reading("2026-01-01 08:00", "blood_pressure", "120/80", "mmHg", "70", "x", "T", "")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new" / "history.csv"
            history.save(path, [pressure])
            self.assertEqual(history.load(path), [pressure])
            path.write_text("other,format\n")
            with self.assertRaises(MeterError):
                history.load(path)


class DriversTest(unittest.TestCase):
    def test_every_driver_follows_the_contract(self):
        drivers = load_drivers()
        self.assertEqual(len({d.ID for d in drivers}), len(drivers))
        usb_ids = [i for d in drivers for i in d.USB_IDS]
        self.assertEqual(len(set(usb_ids)), len(usb_ids))
        for d in drivers:
            with self.subTest(d.__name__):
                self.assertIn(d.STATUS, ("verified", "experimental"))
                self.assertTrue(d.NAME and d.KINDS and d.HELP and d.BAUDRATE and callable(d.read))


if __name__ == "__main__":
    unittest.main()
