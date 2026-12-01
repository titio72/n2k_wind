# N2K Wind

**Give an old Raymarine ST50 or ST60 masthead wind transducer a second life on an NMEA 2000 network.**

N2K Wind is a small board that sits between your masthead unit and your NMEA 2000
backbone. It reads the raw signals from the vane and the cups, turns them into
apparent wind angle and speed, and puts them on the network as a standard wind
message that any chartplotter or instrument display understands. An Android app
talks to the board over Bluetooth so you can calibrate it and tune it from the cockpit.

!!! note "Photo coming"
    A picture of the finished board and the masthead unit will go here.

## What you get

- Apparent wind angle and speed on NMEA 2000 (PGN 130306), from a masthead you already own.
- Calibration of the direction sensor by turning the boat, done from your phone.
- An optional **upwash correction table**: the board can correct the wind angle and
  speed for the distortion caused by the sails, using boat speed read from the network.
- Open hardware, open firmware, open app: you can build, fix and change everything.

## What you need

- [ ] A Raymarine **ST50 or ST60 masthead wind transducer** and its mast cable.
- [ ] The **N2K Wind board, v1.0**: a bare PCB you order online plus mostly
      through-hole parts you solder yourself ([parts list](build-board.md#parts-list)).
- [ ] A **Seeed Studio XIAO ESP32-C3**, the small computer that runs on the board.
- [ ] An **NMEA 2000 drop cable** and a free T-piece on your backbone.
- [ ] A computer with a USB-C cable, to load the firmware once.
- [ ] An **Android phone** for the app.
- [ ] Basic soldering tools and a multimeter.

## The steps

1. [Build the board](build-board.md): order the PCB, solder the parts, set the jumpers.
2. [Flash the firmware](flash.md): load the software onto the XIAO from your computer.
3. [Install and wire](wiring.md): connect the masthead cable and the NMEA 2000 drop.
4. [Install the app](app.md): get the app and connect to the board over Bluetooth.
5. [Calibrate and correct](calibrate.md): teach the board your vane, then fine-tune.

New to how it fits together? Read [How it works](how-it-works.md) first.
Looking for message numbers, Bluetooth commands or troubleshooting? See the [Reference](reference.md).

!!! info "Board version"
    This guide covers the **v1.0** board. Newer boards (v2.x) are in development and are
    not covered here yet.
