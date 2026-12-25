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
   calibration by itself. **Cancel** throws away the samples collected so far and starts
   collecting again. (**Commit** is only available while auto calibration is off.)
5. When you're happy with the result, switch **Auto calibration** off. Otherwise it keeps
   running and calibrates again whenever it collects a new full circle.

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

**Speed adjustment** multiplies the wind speed: 1.00 means no change. Use it to match
a trusted reference.

## 5. Smoothing: **Wind**

**Direction 𝛂** and **Speed 𝛂** set how much the readings are smoothed. Lower values give a
steadier, slower reading. Higher values react faster but jump around more.

## 6. Upwash correction table: **Correction** (optional)

On the wind, the sails bend the airflow around the mast. The masthead sees the wind further
from the bow than it really is, and the error changes with wind strength. As a result, the
true wind direction you see changes when you tack. The correction table reduces this. For each
apparent wind speed (AWS) it holds three anchor points, each with an apparent wind angle
(AWA), an angle correction (dA) and a speed correction (dS). The board applies the correction
directly to the apparent wind it measures, so it needs no other instrument.

**Sign of the corrections:** positive dA moves the angle away from the bow (wider), negative
dA moves it towards the bow. A masthead that reads too wide needs **negative** dA. Positive dS
adds wind speed, negative dS removes it.

- **Add row**, tap a value to change it, **Delete row**. The table holds up to 10 rows.
- **Import…**: paste or open lines in this format (knots and degrees, one row per line;
  lines starting with `#` are comments, an optional leading `U` is ignored):

    ```text
    # aws, angle1, dA1, dS1, angle2, dA2, dS2, angle3, dA3, dS3
    10.0, 40, -6.0, -0.4, 90, -3.0, -0.2, 150, -1.0, 0.0
    ```

- Turn the correction on or off with the **Correction** switch.

!!! note "Old tables"
    Tables made before this version were based on true wind. Their numbers mean something
    else here: don't import them.

!!! warning "Keep corrections gentle"
    The board rejects a row whose corrections change too steeply between anchors or
    between neighbouring rows (more than 0.5° per degree, or 0.5 kn per knot), and it never
    corrects by more than 30° or 10 kn.

### Tune it from your tacks

Sail a few tacks in steady wind, sailing equally fast on both sides, and note the true
wind direction (TWD) on each tack. Take **half the difference** between the two and divide it
by the factor for your point of sail (a change in the apparent angle moves the true angle by
a different amount):

| Point of sail (true wind angle) | Factor |
|---|---|
| Close-hauled to 60° | 1.2–1.4 (higher in light wind) |
| Beam reach | 1.0 |
| 120° | 0.55–0.75 |
| 150° | 0.4–0.6 |

The factors were computed for a Dufour 40; other boats will differ a little.

- If TWD reads higher on starboard tack (wind from starboard), make dA more negative;
  if it reads higher on port tack, make it less negative.
- Change the row nearest your **apparent** wind speed, then measure again.

