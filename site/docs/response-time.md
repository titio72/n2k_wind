# Response time

How long does it take for a change in the wind to reach your instruments? With the default
settings, most of a change in **wind speed** is on the network in about **1.5 seconds**, and
most of a change in **wind angle** in about **1 second**.

## Typical delays

Time from a sudden change at the masthead to the wind message (PGN 130306) that shows it.
*Default* is both smoothing settings at 50. *Faster* is **Speed 𝛂** at 100 and
**Direction 𝛂** at 70.

| Part of the change visible | Speed, default | Speed, faster | Angle, default | Angle, faster |
|---|---|---|---|---|
| 10% | 0.3 s | 0.2 s | 0.1 s | 0.1 s |
| 50% | 0.9 s | 0.6 s | 0.35 s | 0.25 s |
| 90% | 1.5 s | 1.0 s | 0.9 s | 0.6 s |

For example, when the wind jumps from 10 to 20 knots, the network shows 19 knots after
about 1.5 s with the default settings, or 1 s with the faster ones. A drop in the wind takes
about as long as a rise.

These figures come from a simulation of the firmware's calculations, not from measurements
on a boat.

## Where the time goes

| Step | Wind speed | Wind angle |
|---|---|---|
| Measuring | The speed is an average over the last second or so, so it runs about 0.5 s behind | The angle is an average over the last 0.2 s, so it runs about 0.1 s behind |
| Smoothing, default | About 0.3 s | About 0.3 s |
| Smoothing, faster | None | About 0.15 s |
| Waiting for the next message | About 0.05 s | About 0.05 s |
| Travelling on the network | Under 1 ms on a quiet network | Under 1 ms on a quiet network |

The board sends a message 10 times per second, each with a fresh speed and angle.

## Effect of the smoothing settings

Smoothing is the part you can change, with **Speed 𝛂** and **Direction 𝛂** in the app
(see [Calibrate and correct](calibrate.md#5-smoothing-wind)). Time until 90% of a change is
visible:

| Setting | Wind speed | Wind angle |
|---|---|---|
| 100 (no smoothing) | 1.0 s | 0.2 s |
| 70 | 1.2 s | 0.6 s |
| 50 (default) | 1.5 s | 0.9 s |
| 16 | 3.9 s | 3.4 s |

The faster settings, 100 for speed and 70 for direction, are a good choice if you want a
livelier display:

- **Speed** is still averaged over at least 1 s, so it stays fairly steady without smoothing.
  If it jumps around, lower **Speed 𝛂**.
- **Direction** shows a little more of the vane's swing when the mast rolls in waves. If that
  bothers you, lower **Direction 𝛂** or use the damping of your display.

## Very light wind

The board times whole cycles of the speed signal. An ST60 masthead gives about one cycle per
second for each knot of wind, so below 1 knot a single cycle takes more than a second and the
reading is slower. After 4 seconds without a complete cycle, the board reports zero.

## What is not included

- **The cups.** They need time to speed up and slow down: roughly half a second in 10 knots
  of wind, and more in light wind. This is an estimate. Cups also speed up faster than they
  slow down, so a lull shows later than a gust.
- **The display.** Many instruments and chartplotters add damping of their own. If the wind on
  your display lags by more than the times above, check its damping setting first.
