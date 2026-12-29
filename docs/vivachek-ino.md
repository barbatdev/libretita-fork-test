# VivaChek Ino (VGM01) USB protocol

Unofficial. Worked out from captures [posted on the Arduino forum](https://forum.arduino.cc/t/884929) and checked against one real mg/dL meter.

## Connection

USB `8e14:0a00` ("Ernie", IndieSemi), CDC-ACM, 9600 8N1. The meter shows `PC` when ready and stays silent until it gets a valid request. Wait before sending another request: one sent immediately after a reply is ignored (20 ms was enough; the driver waits 200 ms).

## Frame

| Field | Size | Notes |
|---|---|---|
| Start | 1 | `7B` |
| Header | 4 | `01 10 01 20` to the meter, `01 20 01 10` from it |
| Command | 1 | |
| Type | 1 | `55` request, `AA` reply |
| Length | 2 | Of the data, big-endian |
| Data | n | |
| CRC | 4 | CRC-16/Modbus from header to data; low byte first, one nibble per byte |
| End | 1 | `7D` |

## Read commands

| Command | Reply |
|---|---|
| `77` | Serial number, ASCII |
| `DD` | One frame per stored reading, then command `D1` type `66` |

## Reading (9 bytes)

| Byte | Meaning |
|---|---|
| 0–4 | Year − 2000, month, day, hour, minute |
| 5–6 | Value: `byte5 × 100 + byte6`. `01 28` is 140, **not** 296 |
| 7 | High nibble: meal mark. Low nibble: unit |
| 8 | `11` glucose, `22` control solution |

Bytes 7 and 8 come from [Tidepool's Keto-Mojo driver](https://github.com/tidepool-org/uploader/blob/master/lib/drivers/vivachek/ketomojo.js), a closely related meter. We have only seen `00 11`.

**Open question:** in that driver a low nibble of `0` means mmol/L, but our mg/dL meter also sends `0`. A mmol/L Ino may therefore look the same, so its values could be imported wrongly. If you have one, please open an issue.
