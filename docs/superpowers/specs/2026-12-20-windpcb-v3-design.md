# WindPCB v3.0: design

Date: 2026-12-20. Status: approved by the owner on 2026-12-20.

## Intent and why

The owner designed v1.0 to v2.1 without PCB experience and wants to see the same job done with
good practice throughout. v3.0 is designed from the requirements (firmware, docs, sensor),
not from the earlier schematics. The reasoning matters as much as the board, so the design notes
are a deliverable.

## Goals

- Read a Raymarine ST50/ST60 masthead: 8 V supply, sin/cos at 2 to 6 V, speed pulses.
- Send and receive on NMEA 2000 (N2K), powered from it, full function from 9 to 16 V.
- Bluetooth to the NMEAWind2 app. USB-C for flashing and debugging.
- N2K and USB connected in any order or together: safe, no jumpers, no back-feed.
- Survive reversed 12 V, 12 V on the CAN wires, surges and static discharge.
- Assembled by JLCPCB, except the two cable connectors, which are soldered by hand.

## Non-goals

- Isolated CAN. The board is powered from the network and the masthead has no other ground.
- Wi-Fi use, battery power, other sensor brands, a trimpot (calibration is done in firmware).
- Powering the masthead from USB. Without N2K the sensor is off, as on v2.1.
- Formal NMEA 2000 or CE certification.
- Changing or removing the v1.0, v2.0 and v2.1 folders.

## Anti-goals

- A board that works but whose choices are not explained.
- Copying a value from v2.1 without deriving it again.

## Approaches

1. **Fully integrated board (picked by the owner).** ESP32-C3 module and USB-C on the board. One
   3.3 V supply, free antenna placement. Costs: needs machine assembly; processor faults mean rework.
2. XIAO carrier. Easier to hand-solder and swap, but keeps two competing 3.3 V supplies.

## Power

```
J1 12V ─ F1 PTC ─┬─ Q1 reverse FET ─ +12V ─┬─ U2 LDO ─ +8V ─ ferrite ─ masthead
                 D1 TVS                    └─ D2 ─┐
                                                  ├─ VIN_BUCK ─ U1 buck ─ +3V3 (everything else)
USB-C VBUS ─────────────────────────────── D3 ────┘
```

The sources join at the buck input, so there is one 3.3 V supply and no 5 V rail.

| Item | Part (LCSC) | Why |
|---|---|---|
| F1 | 0.5 A hold, 33 V PTC, 1812 (C70112) | Protects the drop cable; resets itself |
| D1 | SMBJ18CA (C78413) | 18 V stand-off, 29.2 V clamp, below every downstream limit |
| Q1 | SI2309CDS, 60 V P-FET (C10493), 12 V gate zener, 100 k | Reverse protection with almost no drop, which keeps 9 V usable |
| Bulk | 47 µF 50 V electrolytic + 10 µF 50 V ceramic | The electrolytic's resistance damps hot-plug ringing |
| D2, D3 | 40 V Schottky, low leakage; 5.1 k bleed on VBUS | Block back-feed both ways; bleed holds VBUS near 0 V when USB is absent |
| U1 | AP63200, 3.8 to 32 V in (C2071868), 6.8 µH, 2 × 22 µF, 196 k / 62 k | Runs from 12 V or USB. The fixed-3.3 V AP63203 is out of stock |
| U2 | TPS7A4901, 36 V abs. max (C16430), set to 8.0 V, 10 µF in and out | 0.26 V dropout at 100 mA: regulates from about 8.5 V. Built-in current limit. Diode from output to input protects it at power-down |

Sensor current budget: 50 mA. This is an assumption, to be measured.

## Sensor inputs

- Every masthead signal gets an SMF12A clamp and a 1 nF capacitor at the connector, because
  the cable runs beside the VHF antenna.
- **SIN, COS:** 15 k / 9.1 k divider (× 0.378) and 220 nF, about 130 Hz, into the ADC. 2 to 6 V
  becomes 0.76 to 2.27 V.
- **ADC:** MCP3204 (C2669887 / C32816). It has a separate reference pin; the MCP3202 does not.
- **Reference:** +8 V through 1.5 k / 910 Ω (same ratio) and 10 µF, about 3.02 V. The reading is
  then sensor voltage divided by sensor supply, so supply drift cancels. Expected codes: about
  1024 to 3072, inside the firmware's valid range (600 to 4095).
- **Assumption:** the sensor output follows its supply. If it doesn't, the reference must come from
  3.3 V. Two 0 Ω positions select the source (fit one only; default +8 V).
- **SPEED:** 4.7 k pull-up to +8 V, 10 k / 10 k divider, 10 nF, then a 74LVC1G17 Schmitt buffer
  (C19829593). High level is 3.2 V, and at most 4 V if the sensor drives 8 V; the input takes 5.5 V.
- **+8 V monitor:** 100 k / 33 k to GPIO0, so firmware can tell "sensor unpowered" from a real reading.

## CAN

TCAN3413 (C22433320): runs from 3.3 V, compatible with 5 V nodes, and its bus pins survive ±58 V,
which covers 12 V wired to CAN by mistake. NUP2105L (C14486) at the connector. 120 Ω termination
behind a solder jumper, open by default. STB tied low.

## Processor and USB

ESP32-C3-WROOM-02-N4 (C2934560). Its edge pads can be inspected and reworked.

| GPIO | Use | Note |
|---|---|---|
| 0 | +8 V monitor | ADC1 |
| 1 | SPEED | |
| 3 | CAN_RX | |
| 10 | CAN_TX | |
| 4 / 5 / 6 / 7 | SCK / MISO / MOSI / CS | Arduino defaults for this board type |
| 8 | Status LED, active low, 10 k pull-up | Boot pin, must be high for download |
| 9 | BOOT button, 10 k pull-up | Boot pin |
| 2 | 10 k pull-up only | Boot pin |
| 18 / 19 | USB D− / D+ | |
| 20 / 21 | UART test pads only | The chip prints boot messages on 21, which must never reach the CAN bus |

EN: 10 k / 1 µF and a RESET button. USB-C: C165948, two 5.1 k CC resistors, USBLC6-2SC6 (C7519).
A power LED on +3V3.

## Connectors

- **J1, N2K:** 5-way 5.08 mm pluggable, locking screws: 12 V, GND, CAN-H, CAN-L, shield. The shield
  position connects to nothing, because N2K grounds the shield at one point only.
- **J2, masthead:** 5-way 3.81 mm pluggable, locking screws: GND (the cable's bare wire), +8 V,
  SPEED, SIN, COS. The different pitch means the two plugs cannot be swapped.
- Signal names and wire colours printed beside each position.

## Board and layout

- Four layers: signal / solid GND / 3.3 V and slow signals / signal + GND. 1.6 mm, M3 holes in the corners.
- About 70 × 50 mm; final size follows placement. Parts on the top side only.
- Zones: N2K and power on one short side, masthead and ADC on the other, processor between them.
  Antenna at the top edge, clear of copper and parts as Espressif specifies. USB and buttons at the bottom edge.
- Protection parts first in the path from each connector. Tight buck loop, kept away from the ADC.
  USB and CAN routed as pairs. Ground vias beside every layer change and along the edges.
- Passives 0603 or larger. JLCPCB standard rules, nothing at the minimum.
- Test points: 12V, VIN_BUCK, 8V, 3V3, VREF, GND, SIN, COS, SPEED, CAN TX/RX, UART.

## Firmware impact

Small, but more than a new build target:
1. New environment `esp32-c3-wind_3_0` (board `esp32-c3-devkitc-02`, USB flags, pins above).
2. `WindDirectionMCP320x` must support the MCP3204 (the library already does).
3. Report "no signal" when the +8 V monitor is low.
4. Optional: make `LedDriver` drive the LED. Today it computes colours but never writes a pin.

Existing boards keep building unchanged. A new board needs a calibration run, as any board does.

## Deliverables

In `pcb/WindPCB_v3.0/`: KiCad 9 project with a readable schematic and routed board, local
libraries, JLCPCB Gerbers, BOM and placement files, and `DESIGN.md` (each decision, the reason,
the sums, a bring-up checklist). The firmware changes above, with native tests.

## Done when

- KiCad's electrical and design rule checks are clean, and schematic and board match.
- Every IC pinout and footprint is checked against its datasheet.
- Every ordered part is in stock at JLCPCB; placement rotations are listed for checking in the preview.
- Existing firmware tests pass and every environment builds.

Checks on a real board: 9 V and 16 V operation, reversed 12 V, USB/N2K in every order, sensor
current, and the ratio assumption.

## Test the owner can run now

On a v1.0 board, hold the vane still and measure SIN with JP3 at 8 V, then at 5 V. If the voltage
falls to about 5/8, the sensor follows its supply and the default reference is right.

## Left to the builder

Passive part numbers, exact placement, routing method, final outline, and substitutes of equal or
better rating when stock runs out.

## Changes made during the build

| Was | Is | Why |
|---|---|---|
| Buck feedback 196 k / 62 k, 3.33 V | 150 k / 47 k, 3.35 V | JLCPCB basic parts, two fewer setup fees |
| LDO feedback 57.6 k / 10 k | 27 k / 4.7 k, 7.99 V | Same |
| Input dividers 15 k / 9.1 k, reference 1.5 k / 910 | 20 k / 12 k and 2 k / 1.2 k, ratio 0.375, VREF 3.0 V | Same; codes stay 1024 to 3072, filter moves from 128 to 96 Hz |
| About 70 × 50 mm | 74 × 54 mm | The locking connectors are 36 and 30 mm wide |
| Layer 3: 3.3 V and slow signals | 3.3 V only | Two outer layers were enough for all signals |
| U7's supply pin on VBUS | Own 100 nF capacitor (C32), not joined to VBUS | Final review: the processor's D+ pull-up would put about 2 V on the unplugged USB socket |
| J1 and J2 pluggable, locking with screws | J1 JST XH 5-way; J4 to J8 five Keystone 1267 tabs | Owner's choice, same parts as their other boards |
| "No signal" while +8 V is low | Also for 0.5 s after it returns | Final review: the averaged angle still holds samples taken without supply |
