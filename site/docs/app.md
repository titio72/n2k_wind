# 4. Install the app

**NMEAWind2** is the Android app that talks to the board over Bluetooth. You need it to
calibrate and set up the board, and it's a handy wind display too.

## Install

!!! danger "TODO (owner): publish the app"
    The [WindXAndroid releases page](https://github.com/titio72/WindXAndroid/releases)
    has no release yet, and the app can't be built by others because it uses the private
    `marine-kit` library. Publish an APK release before publishing this page.

1. On your phone, open the
   [WindXAndroid releases page](https://github.com/titio72/WindXAndroid/releases)
   and download the latest `.apk`.
2. Open the downloaded file. Android asks you to allow installing apps from your browser
   or file manager: allow it for this install.
3. Open the app (it's called **N2KWind** on your phone) and allow **Bluetooth** access when asked.

## Connect

Power the board. Swipe to the last page, **Devices**, and tap your board in the list. It's
called `Wind` unless you've renamed it. The bar at the bottom turns green and says
**Connected**. The app remembers the board and reconnects by itself next time. The ⚙ in the
bottom bar takes you back to the Devices page.

## A tour of the pages

Swipe left and right to move between pages. The Wind and Correction screenshots show
**sample data**. The others come from a real sensor with no wind, so some values are zero.

### Wind

<figure markdown>
  ![Wind page: wind dial with 12.4 kn apparent wind speed at 38° to starboard](img/app/wind.png){ width="300" loading=lazy }
  <figcaption>Wind page (sample data)</figcaption>
</figure>

The live wind dial, with the apparent wind speed in the middle. The pointer shows the
apparent wind angle sent to the network. Below the dial: the **Ellipse** quality
of the vane signal, the **Vane** type, and the angle (S = starboard, P = port). **Speed 𝛂**
and **Direction 𝛂** set the smoothing ([details](calibrate.md#5-smoothing-wind)).

### Calibration

<figure markdown>
  ![Calibration page: auto calibration running, with current and proposed ranges](img/app/calibration.png){ width="300" loading=lazy }
  <figcaption>Calibration page</figcaption>
</figure>

Raw angle, speed and pulse frequency, plus the **auto calibration**: coverage of the
circle so far, the score against the threshold, and the live SIN and COS readings. For
each signal you see the **current** range and the **proposed** new one. See [Direction calibration](calibrate.md#2-direction-calibration-calibration).

### Adjust

<figure markdown>
  ![Adjust page: sin and cos ranges, offset and speed adjustment](img/app/adjust.png){ width="300" loading=lazy }
  <figcaption>Adjust page</figcaption>
</figure>

Fine-tuning by hand: the SIN and COS ranges (with a selectable **Step**), the direction
**Offset** and the **Speed adjustment**. See [Direction offset](calibrate.md#3-direction-offset-adjust).

### Correction

<figure markdown>
  ![Correction page: correction switch on, four-row table in sync with the sensor](img/app/correction.png){ width="300" loading=lazy }
  <figcaption>Correction page (sample data)</figcaption>
</figure>

The upwash correction table: switch it on or off, see what it's correcting right now, edit
values (tap one, then use − / + with the chosen step), add or delete rows, import a table or
clear it. **In sync** means the board holds exactly the table you see.
See [Upwash correction table](calibrate.md#6-upwash-correction-table-correction-optional).

### Settings

<figure markdown>
  ![Settings page: device name, vane type, USB debug log](img/app/settings.png){ width="300" loading=lazy }
  <figcaption>Settings page</figcaption>
</figure>

The board's Bluetooth **Device name**, the **Vane type** (ST50/ST60), the **USB debug log**
switch, and two diagnostics: free memory and the board's NMEA 2000 address (**N2K source**).

### Devices

<figure markdown>
  ![Devices page: one connected sensor called Wind](img/app/devices.png){ width="300" loading=lazy }
  <figcaption>Devices page (Bluetooth address hidden)</figcaption>
</figure>

The sensors the app has found. Tap one to connect, or tap the search icon to look again.

## Source code

The app is open source (Apache 2.0):
[github.com/titio72/WindXAndroid](https://github.com/titio72/WindXAndroid).
