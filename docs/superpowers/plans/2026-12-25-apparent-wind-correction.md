# Apparent-Wind Correction Table Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Index and apply the masthead correction table by apparent wind (AWS, |AWA|) instead of true wind, with no boat speed input, in the firmware, the router and the Android app.

**Architecture:** The table keeps its shape and validation. The firmware applies the lookup directly to apparent wind, and publishes the table in payload version 2, whose flags byte marks the scheme inside the CRC. The router and the app read version 2 only.

**Tech Stack:** C++ on PlatformIO with Unity native tests; Rust with MariaDB; Kotlin with Jetpack Compose and JUnit 4.

**Spec:** `docs/superpowers/specs/2026-12-25-apparent-wind-correction-design.md`

## Global Constraints

- Payload, little-endian: bytes 0–1 `FE 9F`, byte 2 message type `1`, byte 3 version **`2`**, bytes 4–7 CRC-32 of bytes 8..end, byte 8 flags, byte 9 row count, then 17 bytes per row. Same length as version 1.
- Flags in version 2: bit 0 enabled, bit 1 always 1, others 0. Valid values are therefore exactly `2` (disabled) and `3` (enabled); decoders reject anything else.
- `enabled` in the BLE data message and in `correction_table` stays 0/1.
- Limits unchanged: 10 rows, 3 anchors, wind speed 0–100.0 kn, |dA| ≤ 30.0°, |dS| ≤ 10.0 kn, slopes ≤ 0.5.
- Positive dA moves the wind away from the bow.
- The EEPROM configuration block and `CONF_SERIAL` don't change.
- Commit messages end with the attribution line in force in the session.
- Never stage unrelated changes. The main checkouts of `n2k_wind` and `NMEAWind2` hold uncommitted user work.

**Golden table "T1"**, used in all three projects (0.1 units):
row 60: (45, −60, 0) (95, −40, 0) (150, −20, 0); row 100: (40, −35, 0) (95, −10, 0) (150, 20, 5).

| Version 2 content | `table_id` | Payload |
|---|---|---|
| T1 enabled | `A2A00EB5` | `FE9F0102B50EA0A203023C002DC4FF00005FD8FF000096ECFF0000640028DDFF00005FF6FF00009614000500` |
| T1 disabled | `37D0DA20` | `FE9F010220DAD03702023C002DC4FF00005FD8FF000096ECFF0000640028DDFF00005FF6FF00009614000500` |
| Empty, disabled | `73EF707D` | `FE9F01027D70EF730200` |

**T1 samples** (status byte is `0x58` = 88 for all):

| awa | aws | out_awa | out_aws |
|---|---|---|---|
| 40 | 15 | 36.5 | 15.0 |
| 320 | 15 | 323.5 | 15.0 |
| 95 | 12 | 94.0 | 12.0 |
| 150 | 20 | 152.0 | 20.5 |
| 150 | 8 | 150.0 | 8.25 |
| 40 | 4 | 34.6667 | 4.0 |
| 20 | 8 | 17.7917 | 8.0 |
| 170 | 8 | 170.0 | 8.0833 |
| 0 | 10 | 0.0 | 10.0 |
| 180 | 10 | 180.0 | 10.0 |

## Review Focus

1. **Input angle outside [0, 360)** (−40, 400, 360): the old trigonometry hid this; the output must still be right and in [0, 360). Task 1.
2. **Very light air with a negative dS**, below the first row: AWS stops at 0, never negative, and the angle is still corrected. Task 1.
3. **A sensor upgraded with a true-wind table enabled in EEPROM**: correction off, vane calibration and offset intact. Task 2.
4. **Correction switched on while the table is empty**, the likely state right after the upgrade: wind passes through, and the app doesn't blame boat speed. Tasks 1 and 5.
5. **A sensor still sending the old format** to an updated router or app: the table is ignored, never read as apparent wind. Tasks 4 and 5.

## Workspaces

Use a new branch named `apparent-wind-correction` in a separate worktree for each repo (see superpowers:using-git-worktrees):

| Repo | Base branch | Notes |
|---|---|---|
| `~/Documents/PlatformIO/Projects/n2k_wind` | `windpcb-v3` | Copy in this plan and the spec, which are untracked, and commit them first |
| `~/dev/rust_nmea_router` | `feature/wind-correction-capture` | Copy `test_config.json` if present, for the DB tests |
| `~/AndroidStudioProjects/NMEAWind2` | `correction-table-ui` | Copy `local.properties` |

Tasks 4 and 5 depend only on Global Constraints, not on Tasks 1–3. Don't flash a build made between Tasks 1 and 2: it would publish apparent-wind rows as version 1.

---

### Task 1: Firmware: correct apparent wind directly

**Files:**
- Modify: `src/WindCorrection.h`, `src/WindCorrection.cpp`, `src/WindOutput.h`, `src/WindOutput.cpp`, `src/CorrectionProtocol.cpp` (field rename), `src/CommandHandler.cpp:286-306,342`, `src/main.cpp`, `src/N2kWind.hpp:29`, `src/Constants.h:39-41`
- Delete: `src/BoatSpeed.h`, `src/BoatSpeed.cpp`, `test/test_boatspeed/`
- Test: `test/test_windcorrection/test_windcorrection.cpp`, `test/test_windoutput/test_windoutput.cpp`, and the field rename in `test/test_commandhandler`, `test/test_correctionpersistence`

**Interfaces:**
- Produces:
  - `correction_row::aws` (was `tws`), `CORRECTION_MAX_AWS` (was `CORRECTION_MAX_TWS`)
  - `bool correction_delete(correction_table &t, uint16_t aws)`
  - `void correction_lookup(const correction_table &t, double aws_kn, double abs_awa_deg, double &d_angle_deg, double &d_speed_kn)`
  - `bool correct_wind(const correction_table &t, double awa_deg, double aws_kn, double &out_awa_deg, double &out_aws_kn)`
  - `wind_output compute_wind_output(const correction_table &t, uint32_t table_id, double awa_deg, double aws_kn)`

- [ ] **Step 1: Rewrite the correction tests**

In `test_windcorrection.cpp`, drop the `stw` argument everywhere. Replace the `check_correct` cases (lines 65–72, including `test_correct_stw_zero`) with one test per row of the T1 samples table, tolerance `1e-3`. Keep the bow and stern continuity, passthrough and monotonic sweep tests, without STW. In `test_roundtrip_inversion`, invert by fixed point on (AWA, AWS) and assert the raw input within 0.05° and 0.05 kn, over the T1 samples.

Add, and register with `RUN_TEST`:

```cpp
void test_zero_ds_leaves_speed_unchanged(void)
{
    correction_table t = make_t1();
    t.rows[1].anchors[2].d_speed = 0;
    double a, s;
    for (double awa = 0; awa < 360; awa += 7.5)
    {
        TEST_ASSERT_TRUE(correct_wind(t, awa, 12.3, a, s));
        TEST_ASSERT_EQUAL_DOUBLE(12.3, s);
    }
}

void test_input_angle_is_normalized(void)
{
    correction_table t = make_t1();
    double a, s;
    TEST_ASSERT_TRUE(correct_wind(t, -40, 15, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 323.5, a);
    TEST_ASSERT_TRUE(correct_wind(t, 400, 15, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 36.5, a);
    TEST_ASSERT_TRUE(correct_wind(t, 360, 15, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 0.0, a);
}

void test_light_air_negative_ds_stops_at_zero(void)
{
    correction_table t;
    correction_clear(t);
    correction_row r;
    TEST_ASSERT_TRUE(parse_correction_row("6,45,-6,-3,95,-4,-3,150,-2,-3", r));
    TEST_ASSERT_TRUE(correction_upsert(t, r));
    t.enabled = 1;
    double a, s;
    TEST_ASSERT_TRUE(correct_wind(t, 45, 1.0, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 39.0, a);
    TEST_ASSERT_EQUAL_DOUBLE(0.0, s);
}

void test_starting_table_is_accepted(void)
{
    const char *rows[] = {
        "5,30,-12.6,0,90,-12.6,0,150,-12.6,0", "6,30,-10.3,0,90,-10.3,0,150,-10.3,0",
        "8,30,-8.0,0,90,-8.0,0,150,-8.0,0",    "10,30,-6.9,0,90,-6.9,0,150,-6.9,0",
        "15,30,-5.8,0,90,-5.8,0,150,-5.8,0",   "20,30,-5.5,0,90,-5.5,0,150,-5.5,0",
        "30,30,-5.2,0,90,-5.2,0,150,-5.2,0"};
    correction_table t;
    correction_clear(t);
    for (const char *s : rows)
    {
        correction_row r;
        TEST_ASSERT_TRUE(parse_correction_row(s, r));
        TEST_ASSERT_TRUE(correction_upsert(t, r));
    }
    for (double aws = 5; aws <= 30; aws += 0.5)
    {
        double da, ds;
        correction_lookup(t, aws, 40, da, ds);
        TEST_ASSERT_DOUBLE_WITHIN(0.3, -(5.0 + 1.9 * (10 / aws) * (10 / aws)), da);
        TEST_ASSERT_EQUAL_DOUBLE(0.0, ds);
    }
}
```

In `test_windoutput.cpp`, delete `test_no_stw`, use the four-argument `compute_wind_output`, set `T1_ID` to `0xA2A00EB5UL`, and expect `36.5`, `15.0` and status `0x58` in `test_corrected_sample`.

- [ ] **Step 2: Run the tests and see them fail**

Run: `pio test -e test -f test_windcorrection -f test_windoutput` (`pio` is `~/.platformio/penv/bin/pio`)
Expected: compile errors on the new signatures.

- [ ] **Step 3: Implement the new signatures**

- `correct_wind`: keep the existing passthrough checks, minus STW. Bring the angle to (−180, 180], look up at (`aws_kn`, |angle|), add dA to the magnitude, restore the sign, and return AWA in [0, 360) and `max(0, aws + dS)`. No trigonometry.
- `compute_wind_output`: `corrected` is the return value of `correct_wind`.
- Rename `tws` to `aws` in names, comments and the header's description of the table. Validation logic doesn't change.

- [ ] **Step 4: Remove boat speed from the firmware**

- Delete `BoatSpeed` and its test, `boat_speed` and the STW lines in `main.cpp`, and the `add_rx_pgn(128259L)` line.
- Leave `on_n2k_message` in place with an empty body, because `N2KWind` takes a handler.
- Keep `N2K_RX_QUEUE_SIZE 128` and the per-pass `n2k_wind.loop()` call. Reword both comments: they keep the CAN driver from dropping frames on a busy bus, such as address claims and requests.

- [ ] **Step 5: Run all native tests and build the boards**

Run: `pio test -e test && pio run -e esp32-c3-wind_3_0 -e esp32-c3-seeed_1_0`
Expected: all suites pass (no `test_boatspeed`), and both builds succeed.
Run: `grep -rniE 'boat_?speed|128259|\btws\b|\bstw\b' src test --include=*.cpp --include=*.h --include=*.hpp`
Expected: no output.

- [ ] **Step 6: Commit** — `Correct apparent wind directly, without boat speed`

---

### Task 2: Firmware: payload version 2 and EEPROM version 3

**Files:**
- Modify: `src/CorrectionProtocol.h`, `src/CorrectionProtocol.cpp`, `src/CorrectionPersistence.h`, `src/CorrectionPersistence.cpp`
- Create: `test/vectors/wind_correction_v2.json`
- Delete: `test/vectors/wind_correction_v1.json`
- Test: `test/test_correctionprotocol/test_correctionprotocol.cpp`, `test/test_correctionpersistence/test_correctionpersistence.cpp`, `test/test_bleserializer/test_bleserializer.cpp:566,592`

**Interfaces:**
- Consumes: `correction_row::aws` from Task 1.
- Produces: `CORRECTION_PAYLOAD_VERSION 2`, `CORRECTION_FLAG_ENABLED 0x01`, `CORRECTION_FLAG_APPARENT 0x02`, `CORRECTION_EEPROM_VERSION 3`. `encode_correction_table`, `correction_table_id` and `correction_payload_table_id` keep their signatures.

- [ ] **Step 1: Update the format tests**

- `test_correctionprotocol.cpp`: `T1_PAYLOAD` becomes the "T1 enabled" payload, and `test_table_ids` and `test_payload_table_id_matches_table_id` use the ids from Global Constraints.
- `test_bleserializer.cpp`: the same payload at line 566, and `0x73EF707D` at line 592.
- Add to `test_correctionprotocol.cpp`:

```cpp
// The same rows published by the true-wind firmware (payload version 1) had this id.
void test_id_differs_from_true_wind_scheme(void)
{
    TEST_ASSERT_TRUE(correction_table_id(make_t1()) != 0x5330A1DEUL);
}
```

- [ ] **Step 2: Update the persistence tests**

Expect version `3` in `test_write_uses_current_version`. Replace the two `test_previous_version_*` tests with:

```cpp
void test_true_wind_tables_are_discarded(void)
{
    for (uint8_t version = 1; version <= 2; version++)
    {
        ConfPersistence cp;
        configuration conf;
        conf.offset = 45;
        conf.sin_range.set(Range(300, 3100));
        TEST_ASSERT_TRUE(cp.write(conf));
        store_raw(version, make_t1()); // valid and enabled

        CorrectionPersistence p;
        correction_table t = filled();
        TEST_ASSERT_FALSE(p.read(t));
        TEST_ASSERT_EQUAL_UINT8(0, t.enabled);
        TEST_ASSERT_EQUAL_UINT8(0, t.n_rows);

        configuration back;
        TEST_ASSERT_TRUE(cp.read(back));
        TEST_ASSERT_EQUAL_INT16(45, back.offset);
        TEST_ASSERT_EQUAL_INT(300, back.sin_range.low());
        TEST_ASSERT_EQUAL_INT(3100, back.sin_range.high());
    }
}
```

- [ ] **Step 3: Run and see them fail**

Run: `pio test -e test -f test_correctionprotocol -f test_correctionpersistence -f test_bleserializer`
Expected: FAIL on payload bytes, ids and the EEPROM version.

- [ ] **Step 4: Implement the formats**

- Encoder: byte 3 = `2`; byte 8 = `CORRECTION_FLAG_APPARENT`, plus `CORRECTION_FLAG_ENABLED` when enabled. Update the layout comment in the header.
- Persistence: version `3`, remove `CORRECTION_EEPROM_VERSION_PREVIOUS`. For versions 1 and 2, log `rejected: true-wind table from older firmware`.

- [ ] **Step 5: Create the shared vectors**

`wind_correction_v2.json` has the structure of the v1 file, with `"version": 2`, `"scheme": "apparent"`, `aws` in place of `tws` in the rows, no `stw` in the samples, the "T1 enabled" payload and id, and the ten T1 samples with `"status": 88`. Delete the v1 file.

- [ ] **Step 6: Run everything**

Run: `pio test -e test && pio run -e esp32-c3-wind_3_0 -e esp32-c3-seeed_1_0 && python3 -m json.tool test/vectors/wind_correction_v2.json > /dev/null`
Expected: all pass.

- [ ] **Step 7: Commit** — `Publish and store the correction table as apparent wind`

---

### Task 3: Firmware documentation

**Files:**
- Modify: `site/docs/index.md:19`, `site/docs/calibrate.md` (section 6), `site/docs/how-it-works.md`, `site/docs/reference.md`, `site/check.sh`, `docs/superpowers/specs/2026-11-12-wind-correction-table-design.md` (header only)

- [ ] **Step 1: Change the site checks first**

In `site/check.sh`, replace the PGN check that requires 128259 with one requiring `130306` and `130900`, and add:

```bash
! grep -rqE '128259|boat speed|TWS' site/docs/*.md || fail "correction table still described as true wind"
grep -q 'half the difference' site/docs/calibrate.md || fail "calibrate: tack tuning rule missing"
```

Run: `site/check.sh`
Expected: `CHECK FAILED: correction table still described as true wind`

- [ ] **Step 2: Update the pages**

- `calibrate.md` section 6: rows are by apparent wind speed (AWS) with anchors at apparent wind angles (AWA). The correction needs no other instrument. Remove the boat speed sentences. The import header becomes `# aws, angle1, …`; keep the `10.0, 40, -6.0` example row and the sentence containing "positive dA moves the angle away from the bow", which are checked.
- Add a "Tune it from your tacks" subsection with the spec's factor table, this rule and this warning:
  - Take **half the difference** in true wind direction between tacks and divide it by the factor. If starboard tack (wind from starboard) reads higher, make dA more negative. Use the row nearest your apparent wind speed, then measure again.
  - Tables made before this change were based on true wind and must not be imported.
- `index.md`: drop "using boat speed read from the network".
- `how-it-works.md`: remove the PGN 128259 arrow and the boat speed paragraph.
- `reference.md`: remove the 128259 row; `U` starts with `aws`; `Z` deletes the row for an AWS, in knots.

- [ ] **Step 3: Mark the old spec**

Under its status line: `**Superseded in part (2026-12-25):** the table is now indexed by apparent wind and needs no boat speed; see 2026-12-25-apparent-wind-correction-design.md.`

- [ ] **Step 4: Run the checks**

Run: `site/check.sh`
Expected: `ALL CHECKS PASSED`

- [ ] **Step 5: Commit** — `Docs: correction table by apparent wind`

---

### Task 4: Router: decode and store the apparent-wind table

**Files:**
- Modify: `nmea2k/src/pgns/pgn130900.rs`, `src/db/operations/wind_correction.rs`
- Modify (comments and docs): `src/db/connection.rs:109`, `schema.sql`, `schema_migration_wind_correction.sql`, `AGENTS.md:174`, `README.md:1225`, `DB_ANALYST.md:59-72`, `docs/wind-calibration-investigation.md:187`
- Test: the same two Rust files, `nmea2k/src/stream_reader.rs` (golden payload near line 285) and `src/db/operations/import_export.rs` (test JSON near line 763)

**Interfaces:**
- Produces: `CorrectionRow::aws_kn: f64` (was `tws_kn`), and the `rows_json` key `aws_kn`. `WindCorrectionTable` keeps its fields.

- [ ] **Step 1: Update the decoder tests**

In `pgn130900.rs`, `GOLDEN_HEX` becomes the "T1 enabled" payload with id `0xA2A00EB5`, and rows are read through `aws_kn`. In `rejects_wrong_type_or_version`, use `9` as the bad value, since `2` is now valid. In `rejects_too_many_rows`, use flags `3`, so that the row count is what fails. `decodes_empty_disabled_table` uses the body `[2, 0]` and expects id `0x73EF707D`. Add:

```rust
#[test]
fn rejects_true_wind_table() {
    let v1 = "FE9F0101DEA1305301023C002DC4FF00005FD8FF000096ECFF0000640028DDFF00005FF6FF00009614000500";
    let b: Vec<u8> = (0..v1.len()).step_by(2).map(|i| u8::from_str_radix(&v1[i..i + 2], 16).unwrap()).collect();
    assert!(WindCorrectionTable::from_bytes(&b).is_none());
}

#[test]
fn flags_must_mark_apparent_wind() {
    for flags in [0u8, 1, 4, 7] {
        assert!(WindCorrectionTable::from_bytes(&with_body(&[flags, 0])).is_none());
    }
}
```

- [ ] **Step 2: Update the storage and stream tests**

- `wind_correction.rs`: the same `GOLDEN_HEX`; in `rows_json_shape` expect `v[0]["aws_kn"] == 6.0` and `v[0].get("tws_kn").is_none()`.
- `stream_reader.rs`: the new golden payload and id.
- `import_export.rs`: the test JSON uses `aws_kn`. Add an `#[ignore]` DB test, `apparent_wind_rows_survive_import_and_export`: import `corrected_trip_json()`, export it with `export_trip_to_string`, and expect `wct[0].rows[0].aws_kn == 6.0`.

- [ ] **Step 3: Run and see them fail**

Run: `cargo test -p nmea2k pgn130900`
Expected: compile error, no field `aws_kn`.

- [ ] **Step 4: Implement**

- `PAYLOAD_FORMAT_VERSION` is `2`. Byte 8 must be exactly 2 or 3; `enabled` is bit 0.
- Rename `tws_kn` to `aws_kn` in the row type and in `correction_rows_json`. Update the layout comments: anchors are at apparent wind angles and correct AWA and AWS.
- Leave `calculate_true_wind`, polars and SignalK code alone: their `tws_kn` is unrelated.

- [ ] **Step 5: Run the tests**

Run: `cargo test --workspace -- --test-threads=1 && cargo clippy --workspace`
Expected: all pass, no new warnings.
If the test database is available: `cargo test --package nmea_router --bin nmea_router db:: -- --test-threads=1 --ignored`
Expected: all pass. If it isn't available, report these tests as not run.

- [ ] **Step 6: Update the documents**

- Column comments and docs: `rows_json` rows hold `aws_kn`, with anchors at AWA. Don't change the column definition or run a migration.
- `DB_ANALYST.md`: raw wind is recovered without boat speed, by solving `raw + correction(raw) = stored` on AWA and AWS. Rows with the older `tws_kn` key come from bench tests of the true-wind format and never corrected sailing data.
- `AGENTS.md`: version 2 is accepted, and rows are AWS + 3 anchors.
- Investigation, step 4: the correction is applied in the firmware, on apparent wind, starting from this fit; name the firmware spec.

- [ ] **Step 7: Commit** — `Decode and store apparent-wind correction tables`

---

### Task 5: Android app: apparent-wind table

**Files:**
- Modify in `app/src/main/java/com/aboni/n2kRouter/`: `CorrectionTable.kt`, `CorrectionEdit.kt`, `CorrectionController.kt`, `CorrectionFormat.kt`, `CorrectionImport.kt`, `WindLink.kt`, `ui/CorrectionCard.kt`, `ui/CorrectionImportDialog.kt`
- Test in `app/src/test/java/com/aboni/n2kRouter/`: `CorrectionTableTest.kt`, `CorrectionEditTest.kt`, `CorrectionControllerTest.kt`, `CorrectionFormatTest.kt`, `CorrectionImportTest.kt`, and any golden payloads in `WindProtocolTest.kt` and `DataTest.kt`

**Interfaces:**
- Produces: `CorrectionRow.aws`, `Field.Aws`, `Selection.rowAws`, `CorrectionUi.pendingAws`, `MAX_AWS`. `CorrectionTable.encode()`, `id` and `decode()` keep their signatures.

This change follows the existing screen, so it needs no new design. Read the marine-ui skill before touching the two `ui/` files.

- [ ] **Step 1: Update the codec tests**

In `CorrectionTableTest.kt`, use the three payloads and ids from Global Constraints. In `rejectsAnotherMessageTypeOrVersion`, use `9` as the bad version. In `rejectsMoreThanTenRows`, set version `2` and flags `3`, so that the row count is what fails. Add:

```kotlin
@Test fun rejectsATrueWindTable() = assertNull(CorrectionTable.decode(bytes(
    "FE 9F 01 01 DE A1 30 53 01 02 3C 00 2D C4 FF 00 00 5F D8 FF 00 00 96 EC FF 00 00 " +
        "64 00 28 DD FF 00 00 5F F6 FF 00 00 96 14 00 05 00")))

@Test fun rejectsFlagsWithoutTheApparentWindBit() {
    for (flags in listOf(0, 1, 4, 7)) {
        val p = CorrectionTable(false, emptyList()).encode().also { it[8] = flags.toByte() }
        val crc = crc32(p, 8)
        for (i in 0..3) p[4 + i] = (crc shr (8 * i)).toByte()
        assertNull(CorrectionTable.decode(p))
    }
}
```

- [ ] **Step 2: Update the text tests**

- `"TWS"` becomes `"AWS"` in the expected messages and labels, e.g. `"Row 10.0 kn · AWS (kn)"`.
- The not-correcting text no longer names boat speed:

```kotlin
assertEquals("Enabled, not correcting (no wind, or the table is empty)", correctingText(data(1, 0, 0xFFFF, 0xFFFF)))
```

- [ ] **Step 3: Run and see them fail**

Run: `./gradlew testDebugUnitTest --tests '*Correction*'`
Expected: FAIL.

- [ ] **Step 4: Implement**

- Codec: version `2`; flags `2`, plus `1` when enabled; `decode` accepts only flags 2 and 3.
- Rename every `tws`/`Tws`/`TWS` to `aws`/`Aws`/`AWS`, including the card's header cell and accessibility text. Leave `Data.correctedAws` alone.
- Under the import dialog's text field, add this caption: `Rows are by apparent wind (AWS, AWA). Tables made for true wind must not be imported.`

- [ ] **Step 5: Run everything and check for leftovers**

Run: `./gradlew testDebugUnitTest assembleDebug && ! grep -rnE '[tT]ws|TWS|boat speed' app/src/main app/src/test --include=*.kt`
Expected: `BUILD SUCCESSFUL` and no grep output.

- [ ] **Step 6: Commit** — `Correction table by apparent wind (payload version 2)`

---

## Rollout (done by the owner, in this order)

1. **Router:** deploy it first. An old router would stamp corrected reports with the previous table's id.
2. **App:** install it. It can't read the table of a sensor that hasn't been updated.
3. **Firmware:** flash the sensor. Check that wind is sent, the calibration and offset are unchanged, and the correction is off with an empty table.
4. **Load the starting table** from the spec with Import, then switch the correction on.
5. **Check the bus:** 130900 has `02` in byte 3 and `03` in byte 8, and 130306 carries the corrected flag with the boat speed instrument switched off.
6. **Check the router:** the newest `wind_correction_table` row uses `aws_kn`, and new reports carry its id.
7. **Replace the site screenshot** `site/docs/img/app/correction.png`, which still shows TWS.
8. **Measure again** with `scripts/wind_split.py --compare-from <date>` after about ten tacks.
