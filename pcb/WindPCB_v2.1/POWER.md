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
| R2 | In normal operation the XIAO's onboard 3.3 V regulator must stay idle (it heats up). The XIAO is fed through its 3V3 pin from the K7803 converter (U4). |
| R3 | USB must be usable on its own (flashing, serial console, bench work) with NMEA 2000 disconnected. |
| R4 | USB and NMEA 2000 may be connected **at the same time** (debugging on the boat or bench). This must be safe, with no manual switching. |
| R5 | Neither source may back-feed the other: no current into USB VBUS or into the K7803 output. |
| R6 | Connecting or disconnecting either source while the other is live must not reset or damage the board. |
| R7 | The 12 V input survives a reversed connection and voltage surges on the NMEA 2000 supply. |

## 2. Power architecture

```
 NMEA 2000 NET-S (J1 pin 2)
   --JP1--> F2 (PTC, 0.75 A hold) --> 12V_FUSED --+--> D2 SMAJ18CA (TVS to GND)
                                                  |
                                                  +--> D3 SS14 (series Schottky) --> +12V   (C10 100 uF bulk)

 +12V --> K7803-500R3 (U4) --> 3V3_TSR (C11) --> U7 -+
            (C14 in, C15 out)                         |
                                                      +--> +3.3V --> XIAO 3V3 pin (U3.12), MCP3202 (U6, through R12),
 XIAO onboard LDO (from VBUS) ------------------------+              74AHC1G14 (U1), TCAN3413 VCC + VIO (U2),
                                                                     R7, R9

 +12V --> 78M08 (U5, C13 in / C5 out) --> F1 (250 mA) --> +8V --> wind sensor supply (J_VCC1), SPEED pull-up R5
```

There is no 5 V rail. The CAN transceiver (U2, TCAN3413) runs from `+3.3V`, and
the board leaves the XIAO 5V pin (U3.14) unconnected.

U7 is an LM66100 ideal diode, wired VIN = `3V3_TSR`, VOUT = `+3.3V`,
CE (pin 3) = VOUT, ST (pin 5) = GND.

- CE tied to VOUT is the connection the datasheet documents for reverse-current
  protection: when VOUT > VIN the device switches off and blocks.
- ST is open-drain and unused, so grounding it is the datasheet's stated option.
- When the device is disabled, the body diode still conducts VIN → VOUT. Start-up
  into a dead rail therefore works.

The XIAO's onboard LDO has no ideal diode of its own: its output is the XIAO 3V3
pin, which sits directly on `+3.3V`. U7 is what keeps it from back-feeding the K7803.

### 12 V input protection

| Part | Role |
|------|------|
| JP1 | Jumper in the NMEA 2000 12 V line. Open it to cut the network supply (bench / USB-only work). |
| F2 | Resettable PTC fuse, 0.75 A hold, 33 V. Protects the drop cable. |
| D2 | SMAJ18CA bidirectional TVS (18 V stand-off, about 29 V clamp). Clamps surges. |
| D3 | SS14 Schottky in series. Blocks a reversed 12 V / GND connection. Costs about 0.4 V. |
| C10 | 100 µF / 35 V bulk capacitor on `+12V`. |

The TVS clamp (about 29 V) is below every downstream rating: 78M08 (35 V),
K7803-500R3 (36 V), C10 (35 V), C13/C14 (50 V).

## 3. Rails

| Rail | Source(s) | Loads |
|------|-----------|-------|
| `+12V` | NMEA 2000 via JP1, F2, D3; bulk C10 | U4, U5 |
| `+3.3V` | max(K7803 via U7, XIAO onboard LDO) | XIAO (3V3 pin), 74AHC1G14 (U1), TCAN3413 VCC and VIO (U2), TXD pull-up R7, CS pull-up R9, `3V3_ADC` via R12 |
| `3V3_ADC` | `+3.3V` through R12 (10 Ω) | MCP3202 VDD/VREF (U6), with C3 (100 nF) and C9 (10 µF) |
| `+8V` | 78M08 via fuse F1 (250 mA) | Wind sensor supply, SPEED pull-up R5 |

- U4 (K7803-500R3) gives 500 mA. The worst case is about 450 mA (estimate: 350 mA
  for the XIAO's radio peaks, 55 mA for U2, the rest small).
- U4 needs ceramic capacitors right at its pins: C14 (10 µF 50 V) on the input and
  C15 (22 µF) on the output.
- The net is still called `3V3_TSR`, after the TSR 1-2433 that U4 replaced.
- The TCAN3413 needs 3.0–3.6 V and draws up to 55 mA while it drives the bus
  (60 Ω load), in pulses while this board transmits. C16 (10 µF), next to C8, supplies
  those pulses locally.
- C17 (10 µF) sits under the XIAO, right at its 3V3 and GND pins (U3.12, U3.13), and
  supplies the fast part of the radio peaks. The XIAO must be fitted on header pins or a
  socket, not soldered flat to the board.
- The MCP3202 uses its supply pin as the reference, so R12 with C3 and C9 filters it
  above about 1.6 kHz (CAN pulses, converter ripple, fast radio peaks). R12 drops at most about
  5 mV, which calibration absorbs. Slow changes of `+3.3V` still reach the reference.
  Connect nothing else to `3V3_ADC` (see V5).
- `+8V` exists only when NMEA 2000 12 V is present. In USB-only mode the wind
  sensor is unpowered.
- The 78M08 (U5, MC78M08BDTRKG, DPAK) needs roughly 10 V at its input. After D3 and F2 that means a supply
  of about 10.5 V or more; below that, `+8V` sags. The SPEED high level sags with it
  (about 2.9 V at 8 V, set by R5/R11/R1).
- U5 heat is (`+12V` − 8 V) × load: at 14 V, about 0.3 W for a 50 mA sensor
  (assumed, not measured) and 1.5 W at F1's 250 mA rating.

## 4. Required behaviour per power mode

### 4.1 NMEA 2000 only (normal operation)
- `+3.3V` is supplied by the K7803 through U7 and drives the XIAO 3V3 pin. The XIAO's onboard LDO has no input and stays idle (R2).
- The board does not drive the XIAO 5V pin.
- All functions are available: CAN, ADC, 8 V sensor supply.

### 4.2 USB only (bench / flashing)
- VBUS feeds the XIAO LDO, which supplies `+3.3V`. U7 blocks, so nothing flows into the K7803 output.
- The XIAO LDO also powers the CAN transceiver. With no bus attached its load is small.
- Available: XIAO, MCP3202, TCAN3413 (no bus attached).
- **Not available: `+8V`.** Wind-sensor inputs are meaningless unless the sensor or a test source is supplied separately.

### 4.3 Both connected (debug)
- `+3.3V` is the higher of the K7803 output and the XIAO LDO. U7 blocks the LDO from back-feeding the K7803.
- The XIAO LDO is **awake** because it is fed straight from VBUS. If it sits above the K7803 it carries the whole 3.3 V load, including the CAN transceiver's pulses (up to 55 mA). This is the one case where the LDO is not idle and may run warm.
- No current flows into VBUS or the K7803 output (R5).
- Either source can be unplugged while the other keeps the board running (R6). Expect only a brief dip at the handover.
- `+3.3V` is also the MCP3202 reference (through R12). A change of source (K7803 ↔ XIAO LDO) shifts the reference by a few tens of mV, so ADC readings taken in this mode can differ slightly from normal operation.

## 5. Debug-session cautions (both connected)

- **Ground loop:** USB ground and the NMEA 2000 ground are the same net. A mains-powered laptop adds a ground path between the boat's DC negative and the laptop/mains earth. Prefer a battery-powered laptop or a USB isolator, especially when watching ADC readings (SIN/COS/SPEED), which are noise-sensitive.
- **Self-heating:** if the XIAO is warm in this mode, the LDO is carrying the 3.3 V load. This does not happen in normal operation.
- **Power-up order:** any order is acceptable by design.

## 6. Open points to verify on the first board

| # | Item | How to verify |
|---|------|---------------|
| V1 | XIAO onboard LDO is not back-driven harmfully in NMEA-only mode (K7803 drives its output while its input is dead). | Measure the XIAO 5V-pin voltage and board current with NMEA only. The board leaves this pin floating, so any voltage on it comes through the XIAO. |
| V2 | LM66100 (U7) reverse leakage in the blocking state (not confirmed from the datasheet text read so far). | Measure `3V3_TSR` with USB only. It should not rise. |
| V3 | Which source wins `+3.3V` in the "both" case. | Probe each side of U7 with both connected. |
| V4 | Wind sensor current, and U5 temperature. | Measure the current in the `+8V` wire, then touch / thermocouple on U5 at 14.4 V input. |
| V5 | Whether CAN traffic disturbs the ADC reference, since U2 and the MCP3202 share `+3.3V` (through R12). | Compare SIN/COS noise with the CAN bus idle and busy; look at `+3.3V` and at U6 pin 8 (`3V3_ADC`) with a scope. |

## 7. Bring-up checklist

1. NMEA only: `+12V` ≈ supply − 0.4 V, `+3.3V` ≈ 3.3 V, `+8V` ≈ 8 V. The XIAO is cool.
2. USB only (or JP1 open): `+3.3V` ≈ 3.3 V, `+8V` = 0 V. The K7803 output (`3V3_TSR`) stays near 0 V.
3. Both: all rails stable. Measure which source wins `+3.3V`, and check there is no current into VBUS.
4. Hot-plug USB while NMEA is running, then unplug it. Then hot-plug NMEA while USB is running. No resets in either direction.
5. Reverse-polarity check: with the XIAO removed, apply 12 V reversed through a current-limited supply. `+12V` must stay at 0 V and the current must be near zero.
6. Check the ADC readings (SIN/COS) with USB attached versus detached, to see how much noise the ground path adds.
