# WindPCB v2.1 — Power Supply Specification

Scope: how the board is powered from NMEA 2000 and/or the XIAO's USB port,
what each rail feeds, and the required behaviour in each power mode.
Source of truth for the as-built wiring is `WindPCB.kicad_sch` / `.kicad_pcb`;
this document describes the intended behaviour of that design.
Reference designators below are the v2.1 ones (they differ from v2.0).

## 1. Requirements

| ID | Requirement |
|----|-------------|
| R1 | In normal operation the board is powered **only** from NMEA 2000 (12 V, J1 pin 2, through JP1). |
| R2 | In normal operation the XIAO's onboard 3.3 V regulator must stay idle (it heats up). The XIAO is fed through its 3V3 pin from the TSR converter. |
| R3 | USB must be usable on its own (flashing, serial console, bench work) with NMEA 2000 disconnected. |
| R4 | USB and NMEA 2000 may be connected **at the same time** (debugging on the boat or bench). This must be safe, with no manual switching. |
| R5 | Neither source may back-feed the other: no current into USB VBUS, into the 78L05 output, or into the TSR output. |
| R6 | Connecting or disconnecting either source while the other is live must not reset or damage the board. |
| R7 | The 12 V input survives a reversed connection and voltage surges on the NMEA 2000 supply. |

## 2. Power architecture

```
 NMEA 2000 NET-S (J1 pin 2)
   --JP1--> F2 (PTC, 0.75 A hold) --> 12V_FUSED --+--> D2 SMAJ18CA (TVS to GND)
                                                  |
                                                  +--> D3 SS14 (series Schottky) --> +12V   (C13 100 uF bulk, C2)

 +12V --> 78L05 (U2) --> 5V_REG --> U8 --+
                                         +--> +5V  --> MCP2562 VDD (U4), C11, C15
 XIAO 5V pin (U3.14) --> 5V_MCU --> U9 --+          (R11 100k pull-down on 5V_MCU)

 +12V --> TSR 1-2433 (U5) --> 3V3_TSR --> U10 --+
                                                +--> +3.3V --> XIAO 3V3 pin (U3.12), MCP3202 (U7),
 XIAO onboard LDO (from VBUS) ------------------+              74AHC1G14 (U1), MCP2562 VIO (U4), R7, R9

 +12V --> 78M08 (U6, C17 in / C5 out) --> F1 (250 mA) --> +8V --> wind sensor supply (J_VCC1), SPEED pull-up R5
```

U8, U9 and U10 are LM66100 ideal diodes. Each is wired VIN = source,
VOUT = rail, CE (pin 3) = VOUT, ST (pin 5) = GND.

- CE tied to VOUT is the connection the datasheet documents for reverse-current
  protection: when VOUT > VIN the device switches off and blocks.
- ST is open-drain and unused, so grounding it is the datasheet's stated option.
- When the device is disabled, the body diode still conducts VIN → VOUT. Start-up
  into a dead rail therefore works.

The XIAO's onboard LDO has no ideal diode of its own: its output is the XIAO 3V3
pin, which sits directly on `+3.3V`. U10 is what keeps it from back-feeding the TSR.

### 12 V input protection

| Part | Role |
|------|------|
| JP1 | Jumper in the NMEA 2000 12 V line. Open it to cut the network supply (bench / USB-only work). |
| F2 | Resettable PTC fuse, 0.75 A hold, 33 V. Protects the drop cable. |
| D2 | SMAJ18CA bidirectional TVS (18 V stand-off, about 29 V clamp). Clamps surges. |
| D3 | SS14 Schottky in series. Blocks a reversed 12 V / GND connection. Costs about 0.4 V. |
| C13 | 100 µF / 35 V bulk capacitor on `+12V`. |

The TVS clamp (about 29 V) is below every downstream rating: 78L05 (30 V),
78M08 (35 V), TSR 1-2433 (36 V), C13 (35 V), C2/C17 (50 V).

## 3. Rails

| Rail | Source(s) | Loads |
|------|-----------|-------|
| `+12V` | NMEA 2000 via JP1, F2, D3; bulk C13 | U2, U5, U6 |
| `+5V` | max(78L05 via U8, XIAO 5V pin via U9) | MCP2562 VDD (U4) only |
| `+3.3V` | max(TSR via U10, XIAO onboard LDO) | XIAO (3V3 pin), MCP3202 VDD/VREF (U7), 74AHC1G14 (U1), MCP2562 VIO (U4), TXD pull-up R7, CS pull-up R9 |
| `+8V` | 78M08 via fuse F1 (250 mA) | Wind sensor supply, SPEED pull-up R5 |

- The 78L05 (100 mA) is sized only for the MCP2562 (70 mA max). `+5V` is **not**
  for other loads.
- `+8V` exists only when NMEA 2000 12 V is present. In USB-only mode the wind
  sensor is unpowered.
- The 78M08 needs roughly 10 V at its input. After D3 and F2 that means a supply
  of about 10.5 V or more; below that, `+8V` sags. The SPEED high level sags with it
  (about 2.9 V at 8 V, set by R5/R12/R1).

## 4. Required behaviour per power mode

### 4.1 NMEA 2000 only (normal operation)
- `+5V` is supplied by the 78L05 through U8. U9 blocks, so the XIAO 5V pin is not driven by the board.
- `+3.3V` is supplied by the TSR through U10 and drives the XIAO 3V3 pin. The XIAO's onboard LDO has no input and stays idle (R2).
- All functions are available: CAN, ADC, 8 V sensor supply.

### 4.2 USB only (bench / flashing)
- VBUS feeds the XIAO LDO, which supplies `+3.3V`. U10 blocks, so nothing flows into the TSR output.
- VBUS also appears on the XIAO 5V pin and supplies `+5V` through U9. U8 blocks, so nothing flows into the 78L05 output.
- Available: XIAO, MCP3202, MCP2562 (no bus attached).
- **Not available: `+8V`.** Wind-sensor inputs are meaningless unless the sensor or a test source is supplied separately.

### 4.3 Both connected (debug)
- `+5V` is the higher of the 78L05 output (about 4.8–5.2 V) and the XIAO 5V pin (about 4.7–5.2 V). The lower source's LM66100 blocks. Either may win, and the winner can change with load and temperature. This is harmless.
- `+3.3V` is the higher of the TSR output and the XIAO LDO. U10 blocks the LDO from back-feeding the TSR.
- The XIAO LDO is **awake** because it is fed straight from VBUS. If it sits above the TSR it carries the whole 3.3 V load. The load is small, but it is the one case where the LDO is not idle and may run warm.
- No current flows into VBUS, the 78L05 output, or the TSR output (R5).
- Either source can be unplugged while the other keeps the board running (R6). Expect only a brief dip at the handover.
- `+3.3V` is also the MCP3202 reference. A change of source (TSR ↔ XIAO LDO) shifts the reference by a few tens of mV, so ADC readings taken in this mode can differ slightly from normal operation.

## 5. Debug-session cautions (both connected)

- **Ground loop:** USB ground and the NMEA 2000 ground are the same net. A mains-powered laptop adds a ground path between the boat's DC negative and the laptop/mains earth. Prefer a battery-powered laptop or a USB isolator, especially when watching ADC readings (SIN/COS/SPEED), which are noise-sensitive.
- **Self-heating:** if the XIAO is warm in this mode, the LDO is carrying the 3.3 V load. This does not happen in normal operation.
- **Power-up order:** any order is acceptable by design.

## 6. Open points to verify on the first board

| # | Item | How to verify |
|---|------|---------------|
| V1 | XIAO onboard LDO is not back-driven harmfully in NMEA-only mode (TSR drives its output while its input is dead). | Measure XIAO 5V-pin voltage and board current with NMEA only. R11 keeps `5V_MCU` from floating. |
| V2 | Whether the XIAO 5V pad has its own diode from VBUS. This only shifts VBUS-side voltages. | Check the XIAO schematic, or measure the 5V pin with USB only. |
| V3 | LM66100 reverse leakage in the blocking state (not confirmed from the datasheet text read so far). | Measure the 5V pin and the 78L05 output with USB only. Neither should rise. |
| V4 | Which source wins `+5V` and `+3.3V` in the "both" case. | Probe each source's side of U8, U9 and U10 with both connected. |
| V5 | 78L05 (U2, SOT-89) temperature with the CAN bus busy. | Touch / thermocouple on U2 at 14.4 V input with heavy bus traffic. |

## 7. Bring-up checklist

1. NMEA only: `+12V` ≈ supply − 0.4 V, `+5V` ≈ 5.0 V, `+3.3V` ≈ 3.3 V, `+8V` ≈ 8 V. XIAO 5V pin is near 0 V and the XIAO is cool.
2. USB only (or JP1 open): `+3.3V` ≈ 3.3 V, `+5V` ≈ VBUS, `+8V` = 0 V. The 78L05 output (`5V_REG`) and TSR output (`3V3_TSR`) stay at 0 V.
3. Both: all rails stable. Measure which source wins each rail, and check there is no current into VBUS.
4. Hot-plug USB while NMEA is running, then unplug it. Then hot-plug NMEA while USB is running. No resets in either direction.
5. Reverse-polarity check: with the XIAO removed, apply 12 V reversed through a current-limited supply. `+12V` must stay at 0 V and the current must be near zero.
6. Check the ADC readings (SIN/COS) with USB attached versus detached, to see how much noise the ground path adds.
