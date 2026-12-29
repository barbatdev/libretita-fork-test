"""Meter drivers: every module in this package is one. See CONTRIBUTING.md."""
import importlib
import pkgutil


def load_drivers():
    return [importlib.import_module(f"{__name__}.{m.name}") for m in pkgutil.iter_modules(__path__)]
