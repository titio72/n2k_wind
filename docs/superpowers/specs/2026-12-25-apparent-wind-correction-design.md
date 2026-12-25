# Apparent-Wind Correction Table — Design

**Date:** 2026-12-25
**Status:** draft for review
**Replaces:** the true-wind indexing in `2026-11-12-wind-correction-table-design.md`. Everything there that this document doesn't mention still holds (BLE characteristic, status byte of PGN 130306, broadcast timing, table size).
**Repos touched:** `n2k_wind` (firmware, this repo), `rust_nmea_router` (router), `NMEAWind2` (Android app).

## Why

The correction table is indexed by true wind speed and angle, and applied to true wind. It moves to apparent wind speed and angle, applied directly to apparent wind:

- **No dependence on boat speed.** Today the correction stops 3 s after the last PGN 128259, and the output angle jumps by about 5–12°.
- **Raw wind can be recovered from the output and the table alone.** The router stores average SOG, not the STW the sensor used.
- **It matches the measured error.** The best model in `rust_nmea_router/docs/wind-calibration-investigation.md` is `ε = 5.0° + 1.9°·(10/AWS)²`, a function of apparent wind speed with no useful angle dependence.

Accuracy is not the reason: in simulation the two tables differ by about 1° or less, against about 8° of unexplained scatter per maneuver.

## Goals

1. The sensor corrects AWA and AWS from a table indexed by AWS and |AWA|, with no boat speed input.
2. A true-wind table can never be read as an apparent-wind one: not from EEPROM, on the bus, in the router's history or in the app.

## Non-goals

- Choosing between the two schemes at run time.
- Converting existing true-wind tables, or reading them anywhere. The boat has never sailed with the correction on, so no data depends on one.
- An app helper that turns a tack's TWD difference into dA. The calibration guide gives the rule instead.
- Recovering raw wind live in the router. That stays offline, as decided in the router's capture design.
- Changing the vane calibration, mounting offset or other settings.

## Approaches considered

- **Replace the true-wind table (chosen).** One meaning everywhere, less code.
- **Support both with a switch.** Allows comparison on the water, but all three projects carry both, and the difference is probably too small to see in the scatter.
- **Keep true wind.** No work and simpler tuning from tacks, but it keeps the boat-speed dependence, and the router would need to store STW.

## Correction

Inputs: the output angle `a` (smoothed angle + offset, signed) and the smoothed speed `s` in knots.

1. Pass through uncorrected if the table is disabled or empty, either input is NaN, or `s` < 0.1 kn.
2. Look up `dA`, `dS` at (`s`, `|a|`).
3. `AWA' = sign(a)·(|a| + dA)`, `AWS' = max(0, s + dS)`.

Positive `dA` still moves the wind away from the bow. With `dS = 0`, AWS is now left unchanged.

The table keeps its shape: up to 10 rows, each with an AWS and 3 anchors (angle, dA, dS). Interpolation, taper to 0 at 0° and 180°, end-row behaviour, resolution, limits and the 0.5 slope rules are unchanged, reading AWS for TWS and AWA for TWA.

**Known limit:** the slope rule caps |dA| at half the first anchor's angle, so 15° for an anchor at 30°.

## Formats

### PGN 130900 and the BLE `table` characteristic

Same layout and length, with two changes:

| Offset | Field | Before | Now |
|---|---|---|---|
| 3 | Payload format version | 1 | **2** |
| 8 | Flags | 0/1 enabled | bit 0 enabled, **bit 1 always 1 (apparent wind)**, others 0 |

- The version makes un-updated readers reject the message instead of misreading it.
- `table_id` is a CRC over bytes 8 to the end, so it doesn't cover the version. Bit 1 of byte 8 puts the scheme inside the CRC, so the same numbers get different ids in the two schemes.
- Decoders of version 2 reject a payload whose bit 1 is clear.

The `enabled` byte in the BLE data message stays 0/1.

### EEPROM

The table block's version goes from 2 to **3**. Versions 1 and 2 are no longer read: after the upgrade the table is empty and disabled, with a log line saying why. The configuration block isn't touched.

### BLE commands

`C`, `U`, `Z` and `Y` keep their letters and syntax. The first value of `U` and the value of `Z` are now AWS.

## Changes by project

### Firmware

- `WindCorrection`: rename `tws` to `aws`; `correct_wind()` and `compute_wind_output()` lose their boat speed parameters.
- Remove `BoatSpeed`, its test, the PGN 128259 handler and its subscription. The receive queue size stays as it is.
- `CorrectionProtocol` and `CorrectionPersistence`: the format changes above.
- New shared vectors, `test/vectors/wind_correction_v2.json`. They replace the v1 file, which is deleted.
- Site docs (`calibrate.md`, `how-it-works.md`, `reference.md`, and `app.md` where needed): new meaning, no boat speed requirement, and the tuning rule below. Mark the 2026-11-12 spec as superseded on indexing.

### Router

- Decode version 2 only. Version 1 is ignored, like any unknown version.
- `rows_json` uses the key **`aws_kn`** in place of `tws_kn`. No schema change is needed, and any row left from bench tests stays recognisable by its old key.
- Trip export and import pass the rows through unchanged. Update `DB_ANALYST.md`, `README.md` and the column comment.
- Update step 4 of the investigation document to point here.

### Android app

- Encode and decode version 2 only. With un-updated firmware the app treats the table as unreadable.
- Labels, messages and import errors say AWS and AWA.
- The import text format has no scheme marker, so an old true-wind file would load as apparent wind. The import dialog states that rows are apparent wind.

## Rollout

**Update the router first**, then the app, then the firmware. An old router ignores the new broadcast but still stamps corrected reports with the previous table's id, which would tie that data to the wrong table.

After the firmware update the correction is off until a table is loaded and enabled.

## Starting table

Taken directly from the fit. It passes the firmware's validation and follows the fit within 0.3° between 5 and 30 kn AWS, for 30–150° AWA:

```text
# aws, angle1, dA1, dS1, angle2, dA2, dS2, angle3, dA3, dS3
5,30,-12.6,0,90,-12.6,0,150,-12.6,0
6,30,-10.3,0,90,-10.3,0,150,-10.3,0
8,30,-8.0,0,90,-8.0,0,150,-8.0,0
10,30,-6.9,0,90,-6.9,0,150,-6.9,0
15,30,-5.8,0,90,-5.8,0,150,-5.8,0
20,30,-5.5,0,90,-5.5,0,150,-5.5,0
30,30,-5.2,0,90,-5.2,0,150,-5.2,0
```

This is a starting point, not a calibration. The fit used SOG-based data from the original ESP32-ADC hardware, so it must be measured again on the new board.

## Tuning from tacks

Take half the TWD difference between tacks and divide it by the factor for the point of sail:

| Point of sail | Factor |
|---|---|
| Close-hauled to 60° TWA | 1.2–1.4 (higher in light wind) |
| Beam reach | 1.0 |
| 120° TWA | 0.55–0.75 |
| 150° TWA | 0.4–0.6 |

Factors were computed from the Dufour 40 polars. If starboard TWD reads higher than port TWD, make dA more negative. Use the row nearest the **apparent** wind speed, then repeat the measurement.

## Testing

- **Firmware native tests:** lookup and taper on AWS and AWA; port/starboard mirroring; `dS = 0` leaves AWS unchanged; correct then invert returns the input within 0.05°; version 2 golden bytes; the same rows give different ids in the two schemes; EEPROM versions 1 and 2 load as empty and disabled with the configuration intact; starting table accepted.
- **Router:** golden version 2 payload; version 1 rejected; version 2 with bit 1 clear rejected; `rows_json` key; export and import.
- **App:** golden version 2 payload both ways; version 1 rejected; labels and import errors.
- **On the bus:** with no PGN 128259 present, 130306 still carries the corrected flag, and 130900 shows version 2.

## Left to the builder

- Internal names and code structure in each project.
