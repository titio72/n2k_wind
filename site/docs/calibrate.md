# 5. Calibrate and correct

All the settings on this page are made from the app and **stored on the board**. They survive
power cuts and firmware updates. Each step names the app page where you'll find it. See
[Install the app](app.md) for a tour.

## 1. Vane type: **Settings**

Pick **ST50** or **ST60** to match your masthead unit. This sets how cup rotations are
converted to wind speed. The ST60 unit (egg-shaped body) spins faster than the older ST50
(cylindrical body). Getting this wrong makes the wind speed read too high or too low.

## 2. Direction calibration: **Calibration**

The vane's two signals don't come out of the masthead as a perfect circle. The board needs
to learn the lowest and highest reading of each one. It does this by watching the vane go
round a full circle.

1. On the **Calibration** page, turn on **Auto calibration**.
2. Make the vane go through a full circle. At the dock, turn it by hand with the masthead
   off the mast. On the water, motor the boat slowly in one or two full circles.
3. Watch **Coverage**: the dial fills in as the vane passes through each direction.
   **Score** says how good the samples are.
4. When the score reaches the **Score threshold**, the board applies and saves the new
   calibration by itself. **Commit** applies it right away with the samples collected so far.
   **Cancel** stops the calibration and keeps the old one.

**Ellipse** shows how round the circle traced by the two signals is: close to 1.00 is good.

!!! tip "Manual calibration"
    The **Adjust** page shows the calibrated **Sin low/high** and **Cos low/high** values. You
    can change them by hand with the step buttons, for example to fine-tune after an auto
    calibration.

## 3. Direction offset: **Adjust**

If the masthead unit isn't perfectly aligned with the bow, the wind angle reads the same
amount off on both tacks. Motor slowly straight into the wind and set **Offset (°)** so the
wind angle reads 0°.

## 4. Speed adjustment: **Adjust**

**Speed adjustment** scales the wind speed, in percent: 100 means no change. Use it to match
a trusted reference.

## 5. Smoothing: **Wind**

**Direction 𝛂** and **Speed 𝛂** set how much the readings are smoothed. Lower values give a
steadier, slower reading. Higher values react faster but jump around more.

## 6. Upwash correction table: **Correction** (optional)

On the wind, the sails bend the airflow around the mast. The masthead sees the wind further
from the bow than it really is, and the error changes with wind strength. As a result, the
true wind direction you see changes when you tack. The correction table fixes this
the way high-end systems do. For each true wind speed (TWS) it holds up to three anchor points,
each with a true wind angle, an angle correction and a speed correction. The board uses boat
speed from the network (PGN 128259) to work out true wind, applies the correction, and
sends the corrected apparent wind.

- **Add row**, tap a value to change it, **Delete row**. The table holds up to 10 rows.
- **Import…**: paste or open lines in this format (knots and degrees, one row per line;
  `#` starts a comment, an optional leading `U` is ignored):

    ```text
    # tws, angle1, dA1, dS1, angle2, dA2, dS2, angle3, dA3, dS3
    10.0, 40, 6.0, 0.4, 90, 3.0, 0.2, 150, 1.0, 0.0
    ```

- Turn the correction on or off with the **Correction** switch. While it's on, the board
  needs boat speed on the network. Without it, the wind passes through uncorrected.

!!! warning "Keep corrections gentle"
    The board rejects a row whose corrections change too steeply between anchors or
    between neighbouring rows (more than 0.5° per degree, or 0.5 kn per knot), and it never
    corrects by more than 30° or 10 kn.

## Start over

The **X** command (factory reset, see [Reference](reference.md#bluetooth-commands)) restores
the default calibration and clears the correction table.
