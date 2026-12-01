# 2. Flash the firmware

You load the firmware onto the XIAO ESP32-C3 once, over USB. You can do it with the XIAO
on the board or on its own.

!!! danger "TODO (owner): pin assignment for v1.0"
    The v1.0 board design connects the XIAO like this: speed on D0 (GPIO2), COS on D1
    (GPIO3), SIN on D2 (GPIO4), CAN RX on D5 (GPIO7), CAN TX on D6 (GPIO21). The
    `esp32-c3-seeed_1_0` build setting expects speed on GPIO4, COS on GPIO2, SIN on GPIO3
    and CAN RX on GPIO20. Confirm which one matches a working v1.0 board and fix the
    other before publishing this page.

## Install the tools

1. Install [Visual Studio Code](https://code.visualstudio.com/).
2. In VS Code, open the Extensions panel and install **PlatformIO IDE**.
3. Get the firmware: either `git clone https://github.com/titio72/n2k_wind.git`, or
   download the repository as a zip from GitHub and unpack it.
4. In VS Code, **File → Open Folder…** and pick the `n2k_wind` folder. PlatformIO downloads
   the compilers and libraries the first time. This takes a few minutes.

## Build and upload

Connect the XIAO to your computer with a USB-C cable, then in a PlatformIO terminal run:

```bash
pio run -e esp32-c3-seeed_1_0 -t upload
```

`esp32-c3-seeed_1_0` is the build setting for the v1.0 board. Don't use the others in
`platformio.ini`: they are for other boards and use different pins.

!!! tip "Upload port"
    `platformio.ini` sets the upload port to `/dev/ttyACM0`, the usual name on Linux. On
    Windows (`COM3`, `COM4`…) or macOS (`/dev/cu.usbmodem…`), change `upload_port` in the
    `[env:esp32-c3-seeed_1_0]` section, or delete that line and let PlatformIO find the board.
    If the upload doesn't start, hold the XIAO's **BOOT** button while you plug it in.

## Check it runs

Open the serial monitor:

```bash
pio device monitor -e esp32-c3-seeed_1_0
```

The board stays quiet until you turn on **USB debug log** on the app's Settings page. Then
it prints a status line continuously, like this:

```text
[APP] Wind ST50 Sin/Cos {2051[1020..3080]/2049[1018..3077] 1.0} Dir { 42.0[ 41.8]} Speed {11.9Kn/12.1Hz} Auto {0} Err {0 0} RxDrop {0}
```

The fields are: vane type, raw SIN and COS readings with their calibrated ranges, the
wind angle, the wind speed, whether auto calibration is running, and error counters.

!!! warning "USB and NMEA 2000 together"
    See the JP2 and JP4 notes in [Jumpers](build-board.md#jumpers) before connecting
    USB while the board is powered from the network.
