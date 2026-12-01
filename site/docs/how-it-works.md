# How it works

```mermaid
flowchart LR
    M["Masthead unit<br/>ST50 / ST60"] -- "sin, cos, speed pulses" --> B
    B -- "8 V supply" --> M
    subgraph B["N2K Wind board v1.0"]
        direction TB
        X["XIAO ESP32-C3<br/>reads the signals,<br/>computes the wind"]
        C["MCP2562<br/>CAN transceiver"]
        X --- C
    end
    C -- "PGN 130306 apparent wind" --> N[("NMEA 2000<br/>backbone")]
    N -- "PGN 128259 boat speed" --> C
    X <-. "Bluetooth" .-> A["NMEAWind2<br/>Android app"]
```

## The masthead unit

A Raymarine masthead wind transducer has two sensors in one housing:

- **The vane** turns a magnet over two sensors at right angles. They output two voltages
  that rise and fall like the sine and cosine of the vane angle. From the pair, the board
  works out where the vane points, all the way round.
- **The cups** spin a magnet past a sensor that produces pulses. The faster the cups turn,
  the more pulses per second, and the board converts that frequency into wind speed.

The masthead is powered with 8 V from the board, on the red wire.

## The board

The board takes power from the NMEA 2000 network (12 V). On board regulators make the 8 V
for the masthead and the lower voltages for the electronics. The XIAO ESP32-C3 reads the
sine, cosine and speed signals, smooths them, applies your calibration, and sends the
result to the network through the CAN transceiver.

## On the network

Every display on the network sees a standard **wind data** message (PGN 130306) with the
apparent wind angle and speed. Nothing on the network needs to know this is a home-built
sensor.

If a speed log on the network sends **boat speed** (PGN 128259), the board can use it
for the optional upwash correction (see [Calibrate and correct](calibrate.md)).

## The app

The board advertises itself over Bluetooth Low Energy. The NMEAWind2 app connects to it to
show live readings, run the calibration, and change settings such as the direction offset,
the speed adjustment and the smoothing. Settings are stored on the board, so the phone is
only needed when you want to change something.

## ST50 or ST60?

The two generations of masthead unit spin at different rates for the same wind: the newer
ST60 unit (egg-shaped body) spins faster than the older ST50 unit (cylindrical body). Tell
the board which one you have (the **vane type** setting in the app) so the wind speed is
right.
