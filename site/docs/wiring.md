# 3. Install and wire

!!! note "Photo coming"
    A picture of the board wired to the masthead cable will go here.

## Masthead cable

Raymarine masthead wind units use a standard set of wire colours. Connect them to the five
terminals on the board:

| Masthead wire | Board terminal | Signal |
|---|---|---|
| Bare (shield) | **GND** (J_GND1) | Ground |
| Red | **VCC** (J_VCC1) | 8 V supply to the masthead (set by JP3) |
| Yellow | **SPEED** (J_SPEED1) | Wind speed pulses |
| Green | **SIN** (J_SIN1) | Vane signal 1 |
| Blue | **COS** (J_COS1) | Vane signal 2 |

### Check the direction, swap if needed

Green and blue carry the two vane signals, but which one is SIN and which is COS isn't the
same in every reference. Start with the table above, then test it:

1. Power up the board and connect the app (see [Install the app](app.md)).
2. Turn the vane slowly **clockwise**, looking down at the masthead from above.
3. The wind angle in the app should **increase**.

If it decreases, the two signals are the wrong way round: **swap the green and blue wires**
and check again. Do this before you calibrate.

## NMEA 2000

The board connects to the network through J6, a 4-pin JST EH connector. Cut an NMEA 2000
drop cable (field-attachable connectors work too) and crimp a JST EH housing on its wires:

| J6 pin | Signal | Standard N2K wire colour |
|---|---|---|
| 1 | CAN-L | Blue |
| 2 | CAN-H | White |
| 3 | +12 V (NET-S) | Red |
| 4 | GND (NET-C) | Black |
| — | Shield (drain) | Bare: leave unconnected at this end |

Plug the drop cable into a free T-piece on the backbone. Keep JP1 (termination) open: see
[Jumpers](build-board.md#jumpers).

!!! tip "Check before you connect"
    With the drop cable plugged into a powered backbone but not yet into the board, measure
    12 V between the red and black wires.

## Where to put the board

- Mount it **below deck**, close to where the masthead cable comes down the mast.
  The NMEA 2000 network supplies its power, so it doesn't need its own fuse or switch.
- Put it in a small **plastic enclosure** (IP65 or better) with cable glands. Bluetooth
  doesn't get through a metal box.
- Leave the XIAO's USB-C port reachable if you can, for firmware updates.
- Use a short length of the original masthead cable or a junction box. Don't cut the
  cable inside the mast.
