import argparse
import platform
import re
import sys
import time
from importlib.metadata import version
from pathlib import Path

import serial
from serial.tools import list_ports

from . import history
from .drivers import load_drivers
from .model import MeterError


def without_home(text):
    """Hide the home folder, which usually contains the person's name."""
    home = str(Path.home())
    # Windows errors double the backslashes, and Windows also accepts forward slashes.
    for form in (home, home.replace("\\", "\\\\"), home.replace("\\", "/")):
        text = re.sub(re.escape(form) + r"(?![\w-])", "~", str(text), flags=re.IGNORECASE)
    return text


def find_meters(drivers):
    return [(driver, port.device) for port in list_ports.comports() for driver in drivers
            if (port.vid, port.pid) in driver.USB_IDS]


def read_meter(drivers, wait):
    """Wait up to `wait` seconds for a meter and return (driver, readings)."""
    deadline = time.monotonic() + wait
    shown = None
    while True:
        meters = find_meters(drivers)
        if len(meters) > 1:
            raise MeterError("Hay más de un medidor conectado. Dejá uno solo.")
        problem = "No veo ningún medidor. Conectalo con un cable USB de datos (algunos solo cargan)."
        if meters:
            driver, device = meters[0]
            try:
                with serial.Serial(device, driver.BAUDRATE, timeout=2) as port:
                    time.sleep(0.5)
                    port.reset_input_buffer()
                    return driver, driver.read(port)
            except OSError:  # includes SerialException; its text includes the port name, which may identify the meter
                problem = (f"Veo el {driver.NAME}, pero falló la conexión. Desenchufalo, volvé a "
                           "conectarlo y cerrá otros programas que lo usen.")
            except MeterError as error:
                problem = f"Veo el {driver.NAME}, pero no lo pude leer ({error}). {driver.HELP}"
        if time.monotonic() >= deadline:
            raise MeterError(problem)
        if problem != shown:
            print(without_home(problem), "Espero...", file=sys.stderr, flush=True)
            shown = problem
        time.sleep(1)


def import_readings(args):
    """Save new readings and print only counts: whoever runs this, even an AI agent, sees its output."""
    saved = history.load(args.output)
    driver, incoming = read_meter(load_drivers(), args.wait)
    merged, added = history.merge(saved, incoming)
    if added:
        history.save(args.output, merged)
    print(f"{driver.NAME}: {len(added)} nuevas, {len(merged)} en total")
    if merged:
        print(f"{'Guardado' if added else 'Tu historial está'} en {without_home(args.output)}")
    if added and not saved:
        print("Es la primera vez: abrí el archivo y compará un par de valores con la pantalla del medidor.")


def doctor(args):
    """Print a report that is safe to publish: no readings, serial numbers or paths."""
    drivers = load_drivers()
    print(f"libretita {version('libretita')} | {platform.system()} {platform.release()} | "
          f"Python {platform.python_version()}")
    ports = [p for p in list_ports.comports() if p.vid is not None]
    for p in ports:
        names = [d.NAME for d in drivers if (p.vid, p.pid) in d.USB_IDS]
        print(f"USB {p.vid:04x}:{p.pid:04x} | {p.manufacturer or '?'} | {p.product or '?'} | "
              f"{', '.join(names) or 'sin soporte todavía'}")
    if not ports:
        print("No veo ningún dispositivo USB serie. Probá con otro cable: algunos solo cargan.")
        print("Los medidores Bluetooth o que no usan USB serie todavía no se detectan.")


def devices(args):
    for d in load_drivers():
        print(f"{d.NAME} | {', '.join(d.KINDS)} | {d.STATUS}")


def main():
    parser = argparse.ArgumentParser(prog="libretita", description="Conectá tu medidor y se anota solo.")
    commands = parser.add_subparsers(required=True, metavar="comando")
    command = commands.add_parser("import", help="guarda las mediciones del medidor conectado")
    command.add_argument("-o", "--output", type=Path, default=history.DEFAULT_PATH, help="archivo CSV")
    command.add_argument("-w", "--wait", type=float, default=120, help="segundos a esperar el medidor")
    command.set_defaults(run=import_readings)
    commands.add_parser("doctor", help="reporte para pedir soporte, sin datos personales").set_defaults(run=doctor)
    commands.add_parser("devices", help="medidores compatibles").set_defaults(run=devices)
    args = parser.parse_args()
    try:
        args.run(args)
    except (MeterError, OSError) as error:
        sys.exit(f"Error: {without_home(error)}")
    except KeyboardInterrupt:
        sys.exit("Cancelado.")
