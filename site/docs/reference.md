# Reference

## NMEA 2000 messages

| PGN | Direction | What | Notes |
|---|---|---|---|
| 130306 | Sent | Wind data: apparent wind angle and speed | Standard message. The two reserved bytes carry the vane ellipse and correction status for tools that know about them. |
| 128259 | Received | Boat speed (speed through water) | Used only by the upwash correction table. |
| 130900 | Sent | Correction table in use (proprietary) | Sent 5 s after start-up and every 60 s, so a logger can recover the raw wind. |

## Bluetooth commands

The app sends these one-letter commands to the board. You only need them if you write your
own tools. Each command is the letter followed by its value, e.g. `O-5` sets a −5° offset.

| Letter | Command | Value |
|---|---|---|
| `O` | Direction offset | −360 … 360 degrees |
| `K` | Speed adjustment | 0 … 255, in hundredths (100 = ×1.00) |
| `Q` | Direction smoothing | 0 … 100 |
| `W` | Speed smoothing | 0 … 100 |
| `V` | Vane type | 0 = ST50, 1 = ST60 |
| `P` | Toggle auto calibration | none |
| `T` | Auto calibration score threshold | 50 … 100 |
| `R` | Commit the auto calibration | none |
| `A` | Abort the auto calibration | none |
| `S` | Set calibration by hand | `sinLow|sinHigh|cosLow|cosHigh`, 0 … 4095 |
| `X` | Reset **all** settings to defaults (calibration, offset, smoothing, speed adjustment, vane type back to ST50, name back to `Wind`, USB log on) and clear the correction table (not available in the app). | none |
| `N` | Bluetooth device name | text |
| `D` | USB debug log | 0 = off, 1 = on |
| `H` | Heartbeat (keeps the connection alive) | none |
| `C` | Correction table on/off | 0 or 1 |
| `U` | Add or replace a correction row | `tws,a1,dA1,dS1,a2,dA2,dS2,a3,dA3,dS3` |
| `Z` | Delete the correction row for a TWS | TWS in knots |
| `Y` | Clear the correction table | none |

## Troubleshooting

??? question "No wind on the chartplotter"
    - Check the board has power: 12 V between J6 pins 3 and 4.
    - Check JP4 is fitted and JP1 is open.
    - Open the serial monitor ([Flash the firmware](flash.md#check-it-runs)) and look
      at the error counters.
    - Some plotters need the new device selected as the wind source.

??? question "The wind angle turns the wrong way"
    Swap the green and blue masthead wires, then calibrate again. See
    [Install and wire](wiring.md#check-the-direction-swap-if-needed).

??? question "Wind speed is too high or too low"
    Check the vane type (ST50/ST60) on the Settings page, then fine-tune with **Speed
    adjustment**.

??? question "The angle is off by the same amount on both tacks"
    Set the **Offset** on the Adjust page (see [Calibrate](calibrate.md#3-direction-offset-adjust)).

??? question "The app can't find the board"
    Make sure Bluetooth is on and the app has its Bluetooth permission, that the board is
    powered, and that no other phone is connected to it.

## Source code

- Firmware and board designs: [github.com/titio72/n2k_wind](https://github.com/titio72/n2k_wind)
- Android app: [github.com/titio72/WindXAndroid](https://github.com/titio72/WindXAndroid)

## Licence

N2K Wind (firmware, board designs and this guide) is open source under the
**Apache License 2.0**. See the
[LICENSE](https://github.com/titio72/n2k_wind/blob/main/LICENSE) file.
You may use, change and share it, including commercially, as long as you keep the licence
notice.
