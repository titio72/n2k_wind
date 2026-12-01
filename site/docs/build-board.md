# 1. Build the board

The v1.0 board is almost entirely **through-hole**: big parts with legs that go through the
board, easy to solder with a normal iron. Only two tiny parts (D2 and U1) are surface-mount,
and both use packages that are fine to hand-solder.

!!! note "Photo coming"
    A picture of an assembled v1.0 board will go here.

## Order the bare PCB

The board design lives in the repository under
[`pcb/WindPCB_v1.0`](https://github.com/titio72/n2k_wind/tree/main/pcb/WindPCB_v1.0).
Any PCB maker works. These steps use JLCPCB.

1. Install [KiCad](https://www.kicad.org/) (version 8 or newer) and open
   `pcb/WindPCB_v1.0/WindPCB.kicad_pro`.
2. Open the PCB editor, then **File → Fabrication Outputs → Gerbers**. Choose an empty
   output folder and click **Plot**.
3. In the same window click **Generate Drill Files**, then **Generate**.
4. Zip the output folder.
5. On [jlcpcb.com](https://jlcpcb.com/), upload the zip. The defaults (2 layers, 1.6 mm,
   HASL) are fine. You don't need their assembly service: you'll solder the parts yourself.

## Parts list

Read from the v1.0 design files. Reference names (R1, C6…) are printed on the board.

| Ref | Part | Value / type | Package | What it does |
|---|---|---|---|---|
| U3 | Seeed Studio XIAO ESP32-C3 | | Module, 2 × 7 pins | The computer: reads the sensor, runs the firmware, Bluetooth |
| U4 | MCP2562-E/P | CAN transceiver | DIP-8 | Talks to the NMEA 2000 bus |
| U2 | 7808 | 8 V regulator | TO-220 | Supply for the masthead unit |
| U7 | 7805 | 5 V regulator | TO-220 | Supply for the CAN transceiver |
| U5 | Traco TSR 1-2433E | 3.3 V switching regulator | TSR-1 (3 pins) | Supply for the XIAO and logic |
| U1 | 74AHC1G14 | Schmitt-trigger inverter | SOT-23-5 (SMD) | Cleans up the wind speed pulses |
| D2 | NUP2105L | CAN bus ESD protection | SOT-23 (SMD) | Protects the bus lines |
| D1 | LED, 3 mm | any colour | THT | Status LED (optional, see note below) |
| RV1, RV2 | Bourns 3296W | 5 kΩ multi-turn trimpot | THT | Scale the SIN (RV1) and COS (RV2) signals |
| R1 | Resistor | 4.7 kΩ (see [R1 note](#r1-and-the-masthead-supply)) | Axial | Speed signal divider |
| R2, R3 | Resistor | 3.3 kΩ | Axial | Bottom of the SIN/COS dividers |
| R4 | Resistor | 100 Ω | Axial | LED current limit |
| R5 | Resistor | 4.7 kΩ | Axial | Pull-up for the speed sensor |
| R7 | Resistor | 120 Ω | Axial | Bus termination (used only with JP1) |
| R12 | Resistor | 2.2 kΩ | Axial | Speed signal divider |
| C1, C2, C3, C5 | Ceramic capacitor | 100 nF | Disc, 5 mm pitch | Supply decoupling |
| C4, C7 | Ceramic capacitor | 22 nF | Disc, 5 mm pitch | SIN/COS filtering |
| C8 | Ceramic capacitor | 47 nF | Disc, 5 mm pitch | Speed signal filtering |
| C6 | Electrolytic capacitor | 330 µF, 25 V or more | Radial, 6.3 mm | 12 V input reservoir |
| J6 | JST EH, 4 pins, vertical | B4B-EH-A | 2.5 mm pitch | NMEA 2000 connection |
| AUX1 | JST EH, 4 pins, vertical | B4B-EH-A | 2.5 mm pitch | Spare: GND, 3.3 V, XIAO D3 and D4 (not used by the firmware) |
| J_VCC1, J_GND1, J_SPEED1, J_SIN1, J_COS1 | Keystone 1267 | Screw/quick terminal | THT | Masthead cable terminals |
| JP1, JP2, JP4 | Pin header 1 × 2 + jumper cap | 2.54 mm | THT | See [Jumpers](#jumpers) |
| JP3 | Pin header 1 × 3 + jumper cap | 2.54 mm | THT | See [Jumpers](#jumpers) |

!!! tip "Use sockets"
    A DIP-8 socket for U4 and two 1 × 7 female headers for the XIAO make it easy to
    swap parts later.

## Solder it

Work from the lowest parts to the tallest, so the board sits flat on the bench while you
solder:

1. **The two SMD parts first**, D2 and U1, while nothing else is in the way. Tack one pin,
   check alignment, then do the rest. **Read the U1 warning below first.**
2. Resistors R1–R12.
3. Ceramic capacitors C1–C5, C7, C8.
4. The U4 socket (or U4), the LED D1 (long leg is +).
5. Trimpots RV1 and RV2, pin headers JP1–JP4, the JST connectors J6 and AUX1.
6. Regulators U2, U7 and U5, and the electrolytic C6 (mind the polarity: the stripe is −).
7. The masthead terminals.
8. The XIAO headers, and the XIAO last.

Before inserting the XIAO and U4, power the board from 12 V and check with a multimeter
that you read **8 V, 5 V and 3.3 V** on the C5, C2 and C1/C3 pads.

!!! danger "TODO (owner): U1 is wired backwards on the v1.0 PCB"
    In the v1.0 design files, U1's power pins are swapped: pad 3 (the chip's GND pin) is
    on 3.3 V and pad 5 (the chip's VCC pin) is on ground. A U1 soldered as the footprint
    shows is powered in reverse: the wind speed won't work and the chip can drag down
    the 3.3 V supply. The v2.x boards fix this. Document the fix used on the working v1.0
    board (a bodge, or a corrected PCB) before publishing this page.

!!! note "The LED"
    The v1.0 firmware build doesn't drive the LED, and the LED footprint on v1.0 is also
    reversed. Leave D1 and R4 off.

## Jumpers

| Jumper | What it connects | Setting |
|---|---|---|
| **JP1** | The 120 Ω terminator R7 across CAN-H and CAN-L | **Open** on a normal install (see below) |
| **JP2** | The XIAO's 5 V pin to the board's 5 V rail | See the to-do below |
| **JP3** | Supply for the masthead and the speed pull-up: pins 1–2 = 8 V, pins 2–3 = 5 V | **1–2 (8 V)** for a Raymarine masthead |
| **JP4** | NMEA 2000 12 V into the three regulators | **Fitted** |

!!! danger "Termination (JP1): leave it open"
    An NMEA 2000 backbone must have exactly **two** terminators, one at each end. This board
    plugs into a T-piece through a drop cable, so it is **never** at an end of the backbone:
    leave JP1 open. An extra terminator makes the whole network unreliable, and that affects
    every instrument on the boat, not only the wind. Fit JP1 only on a bench setup where this
    board and one other device are the only two nodes.

!!! warning "TODO (owner): JP2, JP4 and USB"
    Say when JP2 should be fitted, whether USB can be plugged in while the board is
    powered from NMEA 2000 with JP2 fitted, and whether removing JP4 is a safe way to run
    the board from USB alone (with JP4 out, the 8 V masthead supply is off).

## Set the trimpots

RV1 (SIN) and RV2 (COS) each form a voltage divider with a 3.3 kΩ resistor (R2, R3). They
bring the masthead's sine and cosine signals down to a range the XIAO can read. The
masthead's signals can reach about 6 V, and the XIAO's pins must never see more than
3.3 V, so set the trimpots safely before the XIAO goes in.

**First, without the XIAO** (masthead wired, board powered from NMEA 2000):

1. Measure with a multimeter between GND and the XIAO header pin **D2** (SIN, from RV1),
   then **D1** (COS, from RV2).
2. Turn the vane slowly through a full circle and note the highest voltage on each pin.
3. Turn RV1 and RV2 until the highest voltage stays below **3.0 V**.

**Then, with the XIAO fitted**, the firmware loaded and the app connected, fine-tune:

1. Open the **Calibration** page in the app. It shows the raw SIN and COS readings.
2. Turn the vane slowly through a full circle by hand.
3. Adjust RV1 until the highest SIN reading sits just below the top of the range,
   then do the same with RV2 for COS.

!!! warning "TODO (owner): target reading"
    State the highest raw reading (or voltage at the XIAO pin) the trimpots should be set to.

## R1 and the masthead supply

R5 (4.7 kΩ), R12 (2.2 kΩ) and R1 form the divider that brings the speed pulses down to a
safe level for U1. A note in the schematic gives R1 for each masthead supply voltage. Each
value keeps the high level of the speed signal at about 2.85 V:

| Masthead supply (JP3) | R1 |
|---|---|
| 8 V | 3.9 kΩ |
| 7 V | 4.7 kΩ |
| 6 V | 6.2 kΩ |

The design files list 4.7 kΩ. With JP3 at 8 V that gives about 3.2 V, which is still inside the
3.3 V supply of U1. 3.9 kΩ leaves more margin.

## Board revisions

| Version | Status | Notes |
|---|---|---|
| **v1.0** | Documented here | Through-hole, XIAO's own ADC reads SIN/COS through trimpots |
| v2.0 | In development | SMD, external MCP3202 ADC, new power stage |
| v2.1 | In development | Revision of v2.0 |
