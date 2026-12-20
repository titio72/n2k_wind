# WindPCB v3.0 design notes

Why the board is the way it is, written for someone who has not designed many boards. Each block has
the same four parts: what it does, the practice behind it, the sum, and what goes wrong without it.

- [What the board does](#what-the-board-does)
- [Power in](#power-in), [3.3 V](#33-v-supply), [8 V](#8-v-supply-for-the-masthead)
- [Sensor inputs](#sensor-inputs), [CAN](#can), [Processor](#processor), [USB](#usb)
- [Layout](#layout)
- [Ordering from JLCPCB](#ordering-from-jlcpcb)
- [First power-up](#first-power-up)
- [Assumptions still to prove](#assumptions-still-to-prove)
- [Working on the board](#working-on-the-board)
- [Footprint checks](#footprint-checks)

## What the board does

It reads a Raymarine ST50/ST60 masthead, sends wind data to the NMEA 2000 network and to the phone over
Bluetooth, and takes its power from the network. USB is for programming and debugging.

```
J1 12V ─ F1 fuse ─┬─ Q1 reverse switch ─ +12V ─┬─ U2 ─ +8V ─ FB1 ─ J5 masthead
                  D1 surge clamp               └─ D2 ─┐
                                                      ├─ U1 ─ +3V3 (everything else)
USB 5V ──────────────────────────────────────── D3 ───┘
```

The rule behind most of this board: **assume every wire that leaves it will one day be connected wrongly,
pick up a surge, or be unplugged at the worst moment.** Inside the board you control what happens. On the
boat you don't.

## Power in

### Fuse, F1

- **What:** a 0.5 A fuse that resets itself when it cools.
- **Practice:** a fuse comes first, before anything that can fail short. It protects the cable and the rest
  of the network, not your parts.
- **Sum:** the board needs about 0.5 W at 3.3 V plus 55 mA for the masthead supply, so roughly 110 mA at 12 V.
  The fuse holds 0.5 A and opens near 1 A.
- **Without it:** one shorted capacitor takes down the whole instrument network, or heats the drop cable.

### Surge clamp, D1

- **What:** a diode that does nothing below 18 V and conducts hard above it.
- **Practice:** put it right after the fuse. The surge then flows through the fuse and D1 to ground and never
  travels across the board. If the clamp itself fails short, the fuse opens.
- **Sum:** it holds the line to 29.2 V at worst. Everything behind it must survive that: Q1 60 V, capacitors
  50 V, U2 36 V, U1 32 V.
- **Without it:** starter motors, windlasses and nearby lightning put short spikes on 12 V wiring. They
  kill regulators, often weeks later.

### Reverse-polarity switch, Q1, D4, R1

- **What:** a transistor that turns on only when 12 V is the right way round.
- **Practice:** a series diode also works but wastes 0.4 to 0.7 V. A transistor wastes almost nothing. D4 limits
  its gate to 12 V, because the gate breaks at 20 V and the surge clamp lets 29 V through. R1 pulls the gate to ground.
- **Sum:** 0.11 A through about 0.35 Ω is 0.04 V lost. That matters because the masthead needs 8 V and the
  network may sag to 9 V.
- **Without it:** swapping two wires destroys the board.

### Bulk capacitors, C1 and C2

- **What:** C1 (47 µF) stores energy, C2 (10 µF) handles fast changes.
- **Practice:** a long cable plus a ceramic capacitor rings like a bell when you plug it in, up to about twice the
  supply. C1 is an electrolytic on purpose: its internal resistance damps the ringing.
- **Sum:** ceramic capacitors lose much of their value near their rated voltage, so the 12 V side uses 50 V parts.
- **Without it:** plugging into a live network can produce 24 V spikes on its own.

## 3.3 V supply

- **What:** U1 is a switching regulator (a "buck"). It chops the input 500 000 times a second and L1 smooths the result.
- **Practice:** one 3.3 V supply, with the two sources joined in front of it through D2 (network) and D3 (USB).
  Each diode blocks the way back, so USB never feeds the boat and the boat never feeds your laptop.
- **Sums:**
  - Output: 0.8 V × (1 + 150 k / 47 k) = **3.35 V**. R3 and R4 set it.
  - Ripple current in L1: (12 − 3.35) × (3.35 / 12) / (6.8 µH × 500 kHz) = 0.7 A, normal for a 2 A part.
  - From USB: 5 V − 0.4 V = 4.6 V, above the 3.8 V that U1 needs.
- **Without it:** a linear regulator would burn (12 − 3.3) × 0.15 A = 1.3 W as heat. Two separate 3.3 V supplies
  would fight each other whenever both cables are in.

R2 drains the USB connector. Diodes leak a little when hot, and a bare USB plug should not sit at several volts.

## 8 V supply for the masthead

- **What:** U2 is a linear regulator: quiet, no switching.
- **Practice:** use a switching supply where efficiency matters and a linear one where noise matters. The
  wind signal is a fraction of this voltage, so its noise becomes wind noise.
- **Sums:**
  - Output: 1.185 V × (1 + 27 k / 4.7 k) = **7.99 V**. R5 and R6 set it.
  - Lowest input: 8 V + 0.26 V, so it still regulates at 8.5 V.
  - Heat at 16 V: (16 − 8) × 55 mA = 0.44 W, about 30 °C above the air around it. The metal belly and
    its vias carry that into the ground plane.
- **D5** lets the output discharge into the input at switch-off. U2 is damaged if its output stays more than
  0.3 V above its input.
- **FB1 and D7** stop what the mast cable picks up from reaching the regulator. The limit built into U2 protects
  against a short in the cable.
- **Without it:** powering the sensor straight from 12 V makes the reading move with the battery.

With USB only, this supply is off and the wind sensor is not powered. That is intended.

## Sensor inputs

### Clamps and first capacitor, D7 to D10, C13 to C16

Every masthead wire meets a clamp, then 1 nF, before anything else. The cable runs up the mast beside the VHF
antenna, so it is an excellent receiver. Without these, transmitting on the radio can move the reading, and static
can destroy the converter.

### Wind angle, SIN and COS

- **What:** two voltages between 2 and 6 V. The converter U3 accepts 3 V at most, so they are divided first.
- **Practice: measure a ratio, not a voltage.** The converter compares its input with a reference. Here the
  reference comes from the same 8 V that feeds the sensor, through a divider of the same ratio. If the 8 V
  drifts by 2 %, signal and reference drift together and the result does not change.
- **Sums:**
  - Divider: 12 k / (20 k + 12 k) = 0.375, so 2 to 6 V becomes 0.75 to 2.25 V.
  - Reference: 8 V × 1.2 k / (2 k + 1.2 k) = **3.0 V**.
  - Codes: 4096 × 0.75 / 3.0 = **1024** to 4096 × 2.25 / 3.0 = **3072**. The firmware treats anything below
    600 as a broken sensor, so there is room on both sides.
  - Filter: 20 k and 12 k together act as 7.5 k. With 220 nF that passes up to 96 Hz, far above how fast a vane
    moves and far below radio noise.
- R12 with C19 and C20 gives the converter its own quiet corner of the 3.3 V supply.
- **Without it:** every change in battery voltage looks like a small wind shift.

### Wind speed

- **What:** the cup wheel pulls the wire to ground once per pulse. R17 pulls it up to 8 V, R18 and R19 halve it, and
  U4 cleans it up.
- **Practice:** U4 has two thresholds, one for rising and one for falling, so a slow or noisy edge gives one clean
  pulse.
- **Sums:** high level 8 × 10 k / (4.7 k + 10 k + 10 k) = 3.2 V. If a sensor drives the wire to 8 V, U4 sees 4 V,
  and it accepts 5.5 V. R18, R19 and C23 filter at about 3 kHz.
- **Without it:** one slow edge counts as several pulses and the wind speed jumps.

### 8 V monitor

R20 and R21 bring 8 V × 33 / 133 = 1.98 V to GPIO0. The firmware can then say "sensor has no power" instead of
sending a made-up angle. After the supply returns, the firmware waits half a second before it trusts the readings
again, because the angle is an average and still holds samples taken without supply.

## CAN

- **What:** U5 translates between the processor and the network.
- **Practice:**
  - U5 runs from 3.3 V, so no second supply is needed. Its network pins survive ±58 V, which covers the
    commonest wiring mistake: 12 V on a CAN wire.
  - D11 at the connector takes the static discharge.
  - **No terminator.** A network has exactly two, one at each end of the backbone. R22 is there for tests on the
    bench and is connected only when you bridge JP1 with solder.
  - The shield position of J1 is connected to nothing. NMEA 2000 grounds the shield at one point only; a second
    point makes a loop that picks up noise.
- **Without it:** a third terminator weakens the signal for every device on the boat.

## Processor

- **What:** an ESP32-C3 module with its own antenna and radio approval.
- **Practice:**
  - The chip reads pins 2, 8 and 9 at power-up to decide how to start. R24, R25 and R27 hold them high, so it always
    starts your program. Holding BOOT while pressing RESET starts the downloader.
  - R23 and C31 keep the chip in reset for a few milliseconds until the supply is steady.
  - GPIO21 prints messages at start-up, whatever your program does. It goes to a test pad and nowhere else. On a
    CAN driver those messages would disturb the whole network.
  - Each chip has a 100 nF capacitor within 4 mm of its supply pin. It supplies the current for the first
    nanoseconds, before the regulator can react.

| GPIO | Use | GPIO | Use |
|---|---|---|---|
| 0 | 8 V monitor | 7 | Converter select |
| 1 | Wind speed | 8 | Status LED, on when low |
| 2 | Held high, not used | 9 | BOOT button |
| 3 | CAN receive | 10 | CAN transmit |
| 4, 5, 6 | Converter clock, data in, data out | 18, 19 | USB |

## USB

- R28 and R29 tell a USB-C charger or laptop that a device is there. Each contact needs its own resistor. With one
  shared resistor, some cables give no power.
- U7 takes static discharge from the connector. It sits next to J3, so the discharge never travels across the board.
- U7's positive clamp has its own capacitor, C32, and is **not** joined to the USB 5 V. The processor holds one USB data line
  high all the time. Through U7, that line would put about 2 V on the unplugged socket, and a laptop with a USB-C to
  USB-C cable may then refuse to switch its 5 V on.
- R30 and R31 match the lines to the cable.

## Layout

### Four layers

| Layer | Holds |
|---|---|
| 1, top | Parts, most connections, ground in the gaps |
| 2 | Ground, nothing else |
| 3 | 3.3 V, nothing else |
| 4, bottom | Remaining connections, ground in the gaps |

**The most useful idea in this document: every current flows back, and fast currents flow back directly under their
own track.** An unbroken ground on layer 2 gives each one that path. Cut a slot in it and the current goes around,
the loop becomes an antenna, and the board both sends and receives noise. That is why layer 2 has no tracks at all, and
why four layers are worth a few euros more than two.

### Position of the blocks

- NMEA 2000 and power on the left, masthead and converter on the right, processor between them. The noisy 3.3 V
  supply is in the bottom left corner, more than 40 mm from the converter.
- Protection parts stand between the connector and everything else.

### The 3.3 V supply

- Current jumps between C4, U1 and ground 500 000 times a second. C4 is 2.3 mm from U1, so this loop is tiny. It is the
  most important placement on the board.
- The copper between U1 and L1 swings the full 12 V. It is as small as the current allows, on the top layer only.
- R3, R4 and C8 sit at U1's measuring pin, on the side away from L1.

### Other rules used

- **Antenna:** at the board edge, with no copper on any layer for 15 mm on each side. Copper there would cut the Bluetooth range.
- **Pairs:** USB and CAN wires run side by side with nearly equal lengths, so noise hits both equally and cancels.
- **Ground vias:** one beside every ground pad, and one at least every 10 mm along the edges.
- **No via inside a solder pad.** Solder runs down the hole and leaves a weak joint. The large pads under U2 and U6 are the exception:
  there the vias carry heat.
- **Screw heads:** no copper under them, so a scratched board cannot connect ground to a metal case.
- **Wide where current flows:** 2 mm at the 12 V input, 0.8 to 1 mm for the rest of the 12 V, 0.2 mm for signals.
- **Connectors:** a keyed 5-way JST XH for the network (J1) and five single 2.8 mm push-on tabs for the masthead (J4 to J8), so the two can
  never be swapped. Names and wire colours are printed beside each position. Two masthead wires can still be swapped. That
  harms nothing on this board (8 V on a signal input stays within its limits), but the readings are wrong.
- **Tabs:** 5.08 mm apart, so push-on sleeves fit side by side. The tab's shoulder is 4 mm wide and stands on the board, so the copper pad is
  4.4 mm wide: otherwise only the green varnish would separate a signal from the ground copper under it.
- **Test points** on every supply and important signal. You will need them on the first day.

## Ordering from JLCPCB

Files are in [fabrication/](fabrication/):

| File | Use |
|---|---|
| `WindPCB_gerbers.zip` | Upload first. 4 layers, 1.6 mm |
| `WindPCB_BOM_JLCPCB.csv` | Assembly: list of parts |
| `WindPCB_CPL_JLCPCB.csv` | Assembly: positions |
| `WindPCB_schematic.pdf` | To read |
| `WindPCB_assembly.pdf` | Position of every part, including the 30 whose name is not printed on the board |

1. Choose assembly on the **top side**.
2. Order these from LCSC and solder them yourself: one J1, JST B5B-XH-A (C157991), and **five** tabs per board, Keystone 1267 (C3029539), for
   J4 to J8. Only 790 tabs were in stock on 2026-12-20.
3. For the network cable: JST housing XHP-5 and 5 contacts SXH-001T-P0.6, for wire from AWG 28 to 22. For the masthead wires: five
   **insulated** female push-on terminals, 2.8 × 0.5 mm. Many 2.8 mm terminals are for 0.8 mm tabs and sit loose on these.
4. Neither connector locks with a screw. Fix both cables to the case close to the board, so that movement on the boat does not pull on them.

**Cost of setup:** JLCPCB charges about $3 for each different part outside its basic list. There are 17, so about **$51 per
order**, whether you order 5 boards or 50. Parts and boards come on top.

### Check the rotation before paying

JLCPCB does not use the footprints on this board to place parts. It looks up the part number and places **its own drawing** of that part,
and that drawing may be turned or centred differently. So the same package can need a correction for one part number and none for another:
never copy a correction from part to part because the packages have the same name.

`tools/jlc_files.py` corrects the angle of D11, Q1, U1, U2, U3, U4, U5 and U7 and the position of J3. `tools/check_fab.py` then places
JLCPCB's drawings (`tools/jlc_drawings.csv`) as the placement file says, and checks that their pads land on ours. If you change a part number,
the check stops until you add its drawing.

Check twice against [WindPCB_orientation.png](fabrication/WindPCB_orientation.png), which shows pin 1 of every polarised part as a red dot and
every cathode as a blue bar:

1. **In the preview, before paying.** The space bar turns a part 90° anticlockwise. If a part needs turning, correct `TURN` in
   `tools/jlc_files.py` as well, or the next order is wrong again.
2. **In the production file, after ordering.** JLCPCB puts it in the order history. It is what their machine will follow, so it counts more than
   the preview.

The angles of D11, Q1, U1, U2, U3, U4, U5 and U7 were seen in JLCPCB's preview. Look hardest at **D2, D3, D4 and D5**: their drawing is the usual one
for the package, not looked up by part number. On D6 and D12 the red dot is the anode, because JLCPCB counts the pins of that LED the other way.

| Parts | Must look like this, with the antenna at the top |
|---|---|
| U1 | Pin 1 (dot) top left, at the printed triangle |
| U2, U4, U5 | Pin 1 bottom right |
| U3 | Pin 1 top right |
| U6 | Antenna at the top edge |
| U7 | Pin 1 bottom left |
| Q1 | Single leg to the left |
| D11 | Single leg to the right |
| C1 | Plus to the left, at the printed + |
| D2, D3 | Stripe to the right |
| D4 | Stripe at the top |
| D5 | Stripe to the left |
| D7 to D10 | Stripe to the right |
| D6, D12 | Cathode (often a green mark) to the right |
| J3 | Opening at the bottom edge |

Look twice at **D2, D3, D5, D6 and D12** for another reason too: their data sheets could not settle the marking.

## First power-up

Do the steps in order and stop at the first wrong value. Measure against a GND test point.

1. **Look.** Solder bridges at U2, U3 and J3, part directions as in the table above. Measure resistance from 12V, 8V and 3V3 to GND: none may
   be a short.
2. **USB only.** 3V3 = 3.35 V, VIN about 4.6 V, 8V near 0. 12V may show up to about 2 V, because D2 leaks a little and nothing
   drains that line. POWER LED on. STATUS stays off until the board is programmed.
3. **USB out, 12 V from a bench supply limited to 100 mA.** 12V = 12 V, 3V3 = 3.35 V, 8V = 8.0 V, VREF = 3.0 V. If the limit trips, unplug
   and look for a hot part. Afterwards raise the limit to 500 mA.
4. **Program it.** `pio run -e esp32-c3-wind_3_0 -t upload`. If the port does not appear, hold BOOT, press RESET, release BOOT.
   Afterwards STATUS blinks on USB alone, because the masthead has no power. Steady means all is well, blinking means no signal or
   calibration off, and off means the program is not running.
5. **9 V, then 16 V.** 8V must stay at 8.0 V. At 16 V, U2 is warm but you can keep a finger on it.
6. **Reversed 12 V**, limited to 100 mA. No current, nothing warm. Then turn it round: the board must still work.
7. **Both sources, every order.** USB then 12 V, 12 V then USB, remove each one first. The board must never restart while one source stays. With
   USB unplugged, the USB 5 V contact must be below 0.5 V. With 12 V disconnected, nothing may come out of J1.
8. **Connect the masthead and measure its current** in the 8 V wire. The design assumes 50 mA; U2 can give 150 mA.
9. **CAN.** Connect to the network with JP1 open. The device must appear on the plotter and other devices must keep working.
10. **Check the direction.** Turn the vane clockwise, seen from above. The angle must rise. If it falls, swap the green and blue wires.
11. **Calibrate** by turning the vane slowly through full circles, as with any new board.

## Assumptions still to prove

- **The masthead output follows its supply.** You can test this on a v1.0 board today. Hold the vane still and measure
  SIN with JP3 at 8 V, then at 5 V. If it falls to about 5/8, the assumption holds.
  If it doesn't, **move R14 to R16** (a 0 Ω resistor, same size). The converter then uses the 3.3 V supply as its reference, with codes of about 917 to
  2750. Fit one or the other, never both.
- **The masthead draws about 50 mA.** Measure it in step 8.
- **Green is SIN and blue is COS.** Raymarine does not say which is which, so the printed colours may be the wrong way round. If they are,
  the angle turns the wrong way and calibration cannot correct it. Step 10 finds it.
- **Protection** has been calculated, not tested with a surge generator. The board has no NMEA 2000 or CE certification.

## Working on the board

The KiCad files are the master: change them in KiCad 9. Scripts drew the first version; they are in the git history, not here.

`tools/fab.sh` runs every check and then writes the files in `fabrication/`. It writes nothing if a check fails. Run it after every change:

| Check | Question it answers |
|---|---|
| `check_nets.py` | Is every pin connected as the design says? The table in this file is the design. |
| `check_bom.py` | Is every part in stock, and is it the right part? |
| KiCad's rule checks | Are there electrical mistakes? Can it be made? Do schematic and board agree? |
| `check_board.py` | Is the ground whole, are the capacitors close, do the labels match the wires? |
| `check_fab.py` | Are the files for JLCPCB complete? |

If you change a connection on purpose, change `check_nets.py` too.

## Footprint checks

Pin numbers and pads compared with the datasheet of the exact part ordered, before layout.

| Ref | Part ordered | Source checked | Pins | Pads |
|---|---|---|---|---|
| U1 | AP63200WU-7 | Diodes DS41326, top view and pin table | 1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 BST: match | TSOT-23-6, match |
| U2 | TPS7A4901DGNR | TI SBVS121E, DGN drawing | 1 OUT, 2 FB, 4 GND, 5 EN, 6 NR, 8 IN, pad 9: match | 1.57 × 1.89 mm pad, match |
| U3 | MCP3204T-CI/SL | Microchip 21298E | 1 to 4 CH0 to CH3, 7 DGND, 8 CS, 9 DIN, 10 DOUT, 11 CLK, 12 AGND, 13 VREF, 14 VDD: match | SOIC-14, match |
| U4 | 74LVC1G17GV | Tech Public, page 1 | 2 A, 3 GND, 4 Y, 5 VCC: match | SOT-23-5, match |
| U5 | TCAN3413DR | TI TCAN3413, figure 4-2 | 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB: match | SOIC-8, match |
| U6 | ESP32-C3-WROOM-02-N4 | Espressif v1.7, table 3-1 | 1 to 18 and pad 19: match | KiCad's own footprint for this module; heat vias enlarged to 0.3 mm (local copy) |
| U7 | USBLC6-2SC6 | ST, figure 1 | 1/6 pair, 3/4 pair, 2 GND, 5 VBUS: match | SOT-23-6, match |
| Q1 | SI2309CDS-T1-GE3 | Vishay, page 1 | 1 gate, 2 source, 3 drain: match | SOT-23, match |
| D11 | NUP2105LT1G | onsemi, page 1 | 1 and 2 bus lines, 3 ground: match | SOT-23, match |
| D1 | SMBJ18CA/TR13 | Package only; works either way round | no polarity | SMB |
| D7 to D10 | SMF12A | Seller data sheet, body marking is the cathode | pad 1 = cathode: match | SOD-123FL |
| D4 | BZT52C12 | Seller data sheet, bar is the cathode | pad 1 = cathode: match | SOD-123 |
| D2, D3, D5 | B5819WS-TP | Data sheet could not be downloaded | pad 1 = cathode (standard): **check in JLCPCB's preview** | SOD-323 |
| D6, D12 | KT-0603R | Data sheet does not state the marking clearly | pad 1 = cathode: **check in JLCPCB's preview** | 0603 |
| L1 | SWPA6045S6R8MT | KiCad's own footprint for this series | no polarity | match |
| J1 | B5B-XH-A(LF)(SN) | JLCPCB part data: 5 pins, 2.5 mm | 1 12 V, 2 GND, 3 CAN-H, 4 CAN-L, 5 shield (our choice) | KiCad's own footprint for this part |
| J4 to J8 | 1267 | Keystone catalogue M65, page 58 | one leg | drawn from the catalogue: 1.2 mm hole, 4.0 mm shoulder |
| J3 | TYPE-C-31-M-12 | HRO drawing | A1 to B12: match | match |
| SW1, SW2 | TS-1187A-B-A-B | XKB drawing | A-B joined, C-D joined: match | match |
