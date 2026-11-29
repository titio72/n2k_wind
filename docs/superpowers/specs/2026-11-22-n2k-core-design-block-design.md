# N2K Core — KiCad design block (short design)

Date: 2026-11-22. Status: draft, awaiting approval.

## Intent and why

The Wind ADC board and the router v4.0 board repeat the same NMEA 2000 +
power circuit. Each new N2K device currently means re-copying and re-verifying
it. We want one reusable, already-verified block that gives a designer
**NMEA 2000 CAN + 5 V + 3.3 V**, where the 5 V and 3.3 V rails can be fed by
N2K and/or by the MCU (USB) at the same time, so the designer only adds
the application-specific parts.

## Goals / non-goals / anti-goals

Goals
- A KiCad 9 design block (schematic + PCB layout) named `N2K_Core`, usable from
  the KiCad design-block chooser in any new project.
- Behaviour per `WindPCB ADC/POWER.md` (R1–R6), unchanged: N2K-only, USB-only
  and both-connected all safe, no manual switching, no back-feed.
- Fixed, documented interface (see below) so it is MCU-agnostic.
- Closes the protection gap: both boards today lack one or more of input fuse,
  reverse-polarity protection, TVS on the 12 V input (Wind has no TVS and no input fuse).

Non-goals
- No MCU, no application circuitry (Wind's 8 V sensor rail, ADC, router GPS/I2C stay in their boards).
- Not retrofitting the existing Wind / router boards now.
- No physical daughter-board variant for now (the design block is its source if we want one later).

Anti-goals
- A block that only works with one MCU pinout.
- Changing the validated OR-ing topology just to be different.

## Interface (hierarchical sheet pins)

| Pin | Signal | Dir | Note |
|---|---|---|---|
| `GND` | ground | | N2K NET-C |
| `+12V` | protected N2K 12 V | out | for app rails (e.g. Wind 8 V) |
| `+5V` | 5 V rail | out | max(7805 via LM66100, `5V_MCU` via LM66100) |
| `+3V3` | 3.3 V rail | bidir | max(TSR via LM66100, MCU LDO). Designer wires it to the MCU 3V3 pin. |
| `5V_MCU` | MCU 5 V / VBUS pin | in | lets USB power the 5 V rail |
| `CAN_TX` | to MCP2562 TXD | in | 3.3 V logic |
| `CAN_RX` | from MCP2562 RXD | out | 3.3 V logic |

## Contents

- N2K connector: 5-pin JST (shield, 12 V, GND, CAN_H, CAN_L), plus a parallel
  PCB-M12 symbol marked DNP (router footprint), choose one per build.
- Input protection: fuse/PTC, reverse-polarity protection, TVS.
- 12 V → 78M05 (5 V) and → TSR1-2433 (3.3 V); 3 × LM66100 OR-ing, wired as in POWER.md §2.
- MCP2562 (VDD 5 V, VIO 3.3 V), NUP2105L ESD, 120 Ω termination with jumper.

## Approaches

1. **Design block only** (chosen): reusable schematic + layout, zero extra connectors, can be
   turned into a module later.
2. Plug-on daughter board with 8-pin header: validated once physically, but costs a
   connector and board space; deferred.
3. Carrier board including the MCU: rejected, MCU pinouts differ (XIAO vs ESP32-S3).

## Decisions I made (please check)

- Location: new folder `~/Documents/PlatformIO/Projects/libs/n2k_hw_blocks/`
  containing `n2k_core.kicad_blocks/N2K_Core.kicad_block/`, its own git repo, added to the
  user-level `design-block-lib-table`. The interface/behaviour spec lives next to it
  (`README.md`, derived from `POWER.md`).
- Power parts follow the Wind board (SOT-223 78M05, TSR1-2433, LM66100), since it is the
  newer, SMD-only implementation; router v4.0 is the cross-check for protection parts.
- 5 V regulator: **78L05 (100 mA class) in SOT-89**, replacing the 500 mA 78M05 (Wind, SOT-223)
  and the 1 A 7805 (router, TO-252). Sized only for the MCP2562: IDD max 70 mA dominant
  (RL = 60 Ω), 10 mA recessive (datasheet DS20005167C §2.2). Dissipation at 70 mA dominant is about
  0.6 W at 13.8 V and 0.77 W at the 16 V N2K maximum, but the bus is dominant only part of the time
  (the MCP2562 has a TXD dominant timeout), so the average is well under 0.4 W. SOT-89 is the
  smallest 100 mA package that can shed this, provided its tab pad gets a copper pour.
  Consequence: `+5V` out is NOT for application loads; the block's README budgets about 20 mA spare.
  Apps that need real 5 V current take it from `5V_MCU` or their own regulator off `+12V`.
  The builder confirms the thermal numbers against the chosen MPN's datasheet.
- Protection part values (fuse rating, TVS, reverse-polarity topology) are taken from router v4.0
  where present and verified, otherwise chosen by the builder and flagged in the README.

## Left to the builder

- Exact component values/MPNs (copy from the two boards, resolve the 7805 package difference).
- Layout of the PCB block (copy Wind's routing, adapt to the connector choice).
- ERC clean in KiCad 9; a throwaway test project that places the block to prove the chooser works.
- Verification of the open points V1–V4 from POWER.md remains a bench task on the first built board.
