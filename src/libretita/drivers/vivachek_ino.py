"""VivaChek Ino (VGM01) over USB. Protocol: docs/vivachek-ino.md

Only sends read requests, so it never changes anything on the meter.
"""
import time
from datetime import datetime

from ..model import MeterError, Reading

ID = "vivachek-ino"
NAME = "VivaChek Ino (VGM01)"
STATUS = "verified"
KINDS = ["glucose"]
USB_IDS = {(0x8E14, 0x0A00)}
BAUDRATE = 9600
HELP = "Fijate que la pantalla del medidor diga PC."

HOST_HEADER = bytes.fromhex("01100120")
METER_HEADER = bytes.fromhex("01200110")
READ_SERIAL, READ_HISTORY = 0x77, 0xDD
END = b"\xd1\x66"
SAMPLE_KINDS = {0x11: "glucose", 0x22: "glucose_control"}


def crc_bytes(data):
    """CRC-16/Modbus, low byte first, one nibble per byte."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    low, high = crc & 0xFF, crc >> 8
    return bytes([low >> 4, low & 15, high >> 4, high & 15])


def build_frame(header, command, kind, data=b""):
    body = header + bytes([command, kind]) + len(data).to_bytes(2, "big") + data
    return b"\x7b" + body + crc_bytes(body) + b"\x7d"


def read_frame(port):
    """Return (command + type, data) of one validated frame."""
    def exact(size):
        data = port.read(size)
        if len(data) != size:
            raise MeterError("el medidor no responde")
        return data

    if exact(1) != b"\x7b":
        raise MeterError("inicio de trama inválido")
    head = exact(8)
    if head[:4] != METER_HEADER:
        raise MeterError("cabecera inesperada")
    data = exact(int.from_bytes(head[6:8], "big"))
    if exact(5) != crc_bytes(head + data) + b"\x7d":
        raise MeterError("CRC inválido")
    return head[4:6], data


def parse_record(data, serial):
    # Fail on anything not seen before: a wrong health value is worse than no value.
    # Errors never include the record, because it holds the date and the value.
    if len(data) != 9 or data[6] > 99 or data[7] != 0 or data[8] not in SAMPLE_KINDS:
        raise MeterError(f"medición con formato desconocido, largo {len(data)}")
    try:
        when = datetime(2000 + data[0], *data[1:5])
    except ValueError:
        raise MeterError("medición con fecha inválida") from None
    value = data[5] * 100 + data[6]  # base 100, not a 16-bit integer
    return Reading(when.isoformat(" ", "minutes"), SAMPLE_KINDS[data[8]], str(value), "mg/dL",
                   "", ID, serial, data[7:].hex())


def read(port):
    port.write(build_frame(HOST_HEADER, READ_SERIAL, 0x55))
    kind, data = read_frame(port)
    if kind != bytes([READ_SERIAL, 0xAA]):
        raise MeterError(f"respuesta inesperada: {kind.hex(' ')}")
    serial = data.decode("ascii", "replace").strip()
    time.sleep(0.2)  # the meter ignores a request sent right after its reply
    port.write(build_frame(HOST_HEADER, READ_HISTORY, 0x55))
    readings = []
    while True:
        kind, data = read_frame(port)
        if kind == END:
            return readings
        if kind != bytes([READ_HISTORY, 0xAA]):
            raise MeterError(f"respuesta inesperada: {kind.hex(' ')}")
        readings.append(parse_record(data, serial))
