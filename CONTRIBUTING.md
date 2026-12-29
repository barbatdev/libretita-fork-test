# Adding a meter

You don't need to code to help: run `libretita doctor` with your meter connected and [open an issue](https://github.com/refactor-ia/libretita/issues/new/choose).

**Never publish real readings or serial numbers**, yours or anyone else's. Tests use made-up data.

## Writing a driver

A USB serial meter is one file in `src/libretita/drivers/`; it is picked up automatically. Use [`vivachek_ino.py`](src/libretita/drivers/vivachek_ino.py) as the example.

| Name | What it is |
|---|---|
| `ID`, `NAME` | Stable id stored in the history, and the name people see |
| `STATUS` | `"verified"` if checked against a real meter's screen, otherwise `"experimental"` |
| `KINDS` | What it measures: `glucose`, `ketone`, `blood_pressure`, `spo2`... |
| `USB_IDS` | Set of `(vendor, product)` |
| `BAUDRATE` | Serial speed |
| `HELP` | What to do when the meter doesn't answer |
| `read(port)` | Returns a list of [`Reading`](src/libretita/model.py), or raises `MeterError` |

Bluetooth and non-serial USB aren't supported yet. Open an issue first so we can design that together.

## Rules

- **Only read.** Never send a command that could erase or change the meter, and don't try random ones.
- **Don't guess.** On an unknown unit, type or checksum, raise `MeterError`. A wrong health value is worse than none.
- **Respect licenses.** Say where the protocol came from, and only copy code whose license allows it.
- Add a test with synthetic frames, and document the protocol in `docs/`.

```bash
uv run python -m unittest discover -s tests
```
