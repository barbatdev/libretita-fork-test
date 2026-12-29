from typing import NamedTuple


class MeterError(Exception):
    """The meter could not be read; the message is shown to the user."""


class Reading(NamedTuple):
    """One measurement. Every field is text, exactly as stored in the CSV."""

    time: str  # meter's local time, "YYYY-MM-DD HH:MM"
    kind: str  # glucose, glucose_control, ketone, blood_pressure, spo2...
    value: str  # "120", or "120/80" for blood pressure
    unit: str  # mg/dL, mmol/L, mmHg, %
    pulse: str  # beats per minute, or empty
    device: str  # driver id
    serial: str  # tells apart two meters of the same model
    raw: str  # undecoded or extra bytes, in hex
