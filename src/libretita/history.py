import csv
from collections import Counter
from pathlib import Path

from .model import MeterError, Reading

DEFAULT_PATH = Path.home() / "Libretita" / "mediciones.csv"


def merge(history, incoming):
    """Return (all, added), newest first. Identical readings are kept as often as the meter has them."""
    old, new = Counter(history), Counter(incoming)
    return sorted((old | new).elements(), reverse=True), sorted((new - old).elements(), reverse=True)


def load(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        try:
            rows = csv.reader(file)
            if next(rows, None) != list(Reading._fields):
                raise MeterError(f"{path} tiene otro formato; no lo toco.")
            return [Reading(*row) for row in rows]
        except TypeError:
            raise MeterError(f"{path} tiene filas incompletas; no lo toco.") from None
        except (csv.Error, UnicodeDecodeError):
            raise MeterError(f"{path} está dañado o tiene otro formato; no lo toco.") from None


def save(path, readings):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(Reading._fields)
        writer.writerows(readings)
    temporary.chmod(0o600)
    temporary.replace(path)
