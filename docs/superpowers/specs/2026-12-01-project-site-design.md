# n2k_wind project site — design

Date: 2026-12-01

## Intent

A public build guide, hosted on GitHub Pages, for sailors who own a Raymarine
ST50/ST60 masthead wind transducer and want to turn it into an NMEA 2000 wind
sensor using this board, this firmware and the NMEAWind2 Android app.
Success: a reasonably handy sailor can go from "I have an old ST60 masthead"
to "true/apparent wind on my plotter, calibrated" using only the site.

## Goals

- Explain what the device does and what you need before starting.
- Walk a builder through: get the board made, flash the firmware, wire it to
  the masthead and the N2K backbone, install the app, calibrate, set the
  upwash correction table.
- Show the app's five pages with real-looking screenshots.
- Stay easy to update from Markdown as boards and firmware change.

## Non-goals

- Developer docs for the firmware or app internals (design notes stay in
  `docs/superpowers/`, unpublished).
- Selling kits, a forum, or a comments system.
- A Google Site (no API to build one; replaced by GitHub Pages at the user's choice).

## Anti-goals

- Instructions that could damage a boat's network or the board (e.g. powering
  from USB and N2K wrong, termination jumper on a mid-backbone node) without a
  clear warning box.
- Publishing the internal design specs/plans by accident.
- Screenshots that look like a broken, disconnected app.

## Approaches considered

| Approach | Trade-off |
|---|---|
| **MkDocs Material in `site/`, deployed by a GitHub Action (chosen)** | Markdown pages, search, sidebar, mobile layout, admonitions, Mermaid. Costs a small Python step in CI. |
| Jekyll from `/docs` | No CI, but `/docs` already holds internal specs/plans that would publish unless excluded; weaker docs themes. |
| Hand-written single HTML page | Full control of look, but every edit is HTML and one long page suits a step-by-step build poorly. |

Chosen by the user: MkDocs Material.

Screenshot approaches considered: throwaway fake-data patch on the emulator
(chosen by the user), real phone screenshots on the boat (authentic, but
delayed until on board), phone on bench board (vane static, no boat speed or
correction data).

## Decided

- **Hosting:** GitHub Pages for `titio72/n2k_wind` (public repo), served from
  the `gh-pages` branch built by a GitHub Actions workflow on every push to
  `main` that touches `site/**` or the workflow. URL:
  `https://titio72.github.io/n2k_wind/`.
- **Source location:** `site/mkdocs.yml` and `site/docs/**` in this repo.
  `docs/superpowers/` is never part of the site.
- **App:** linked, not mirrored. APK from the WindXAndroid GitHub releases
  (currently `0.1.0`, pre-release), source at `titio72/WindXAndroid`.
- **Screenshots:** a local, uncommitted patch to NMEAWind2 feeds the view
  model fixed believable data (≈12 kn AWS at 40° AWA, boat speed ≈6 kn,
  a filled correction table, a calibration in progress). Capture all five
  pages (Wind, Calibration, Adjust, Correction, Settings) on the
  `Samsung_S26` AVD with `adb exec-out screencap`, then revert the patch and
  confirm `git status` in NMEAWind2 is clean.

## Site map

1. **Home** — one-paragraph pitch, signal-chain diagram, "what you need"
   checklist (masthead ST50/ST60, board, XIAO ESP32-C3, N2K drop cable,
   Android phone), links to each step.
2. **How it works** — Mermaid diagram: masthead (sin/cos/speed, 8 V supply)
   → board (MCP3202 ADC, ESP32-C3, MCP2562 CAN) → N2K PGN 130306 wind out,
   PGN 128259 boat speed in (used by the upwash correction) → BLE ↔ app.
   Short notes on ST50 vs ST60 vane type.
3. **Build the board** — the guide targets **v1.0** (`pcb/WindPCB_v1.0`),
   a mostly through-hole board (TO-220 7808/7805, TSR1-2433, DIP MCP2562,
   XIAO ESP32-C3, 74AHC1G14, two 5 kΩ trimpots RV1/RV2 scaling sin/cos into
   the ESP32 ADC). Bare PCB from JLCPCB using Gerbers plotted in KiCad
   (step-by-step), parts list as a table on the page (extracted from the
   schematic), soldering order, jumper settings (JP1–JP4, including N2K
   termination), and setting the trimpots. v2.x mentioned only as "in
   development" in the revision history.
4. **Flash the firmware** — install PlatformIO, use env
   `esp32-c3-seeed_1_0`, build, upload, check the serial console.
5. **Install and wire** — standard Raymarine masthead colours:
   bare/shield → GND, red → VCC (8 V), yellow → SPEED, green and blue →
   SIN/COS. Which of green/blue is sin vs cos is not confirmed: the page
   says to try one way and swap them if the direction turns the wrong way
   when the vane is rotated clockwise. N2K via the 4-pin connector,
   termination guidance, enclosure/mounting notes.
6. **The app** — install, connect over BLE, a tour of the five pages with
   screenshots and one-line captions.
7. **Calibrate and correct** — sin/cos calibration run, direction offset,
   speed adjustment, smoothing, vane type, the upwash correction table
   (import format, enabling it).
8. **Reference** — PGNs sent/received, BLE command letters, troubleshooting,
   board revision history, licence.

Captions on screenshots say "sample data". No on-screen badge in the images.
Photos of the built board and installation are marked placeholders.

## Licence

Apache-2.0 for the whole repo (firmware and hardware), matching the app.
Add a `LICENSE` file at the repo root; the site footer and Reference page
state it.

## Left to the builder

- Exact page wording, Material theme palette (pick something nautical,
  light + dark), nav ordering details.
- Extracting connector pinouts and wire colours from the KiCad schematic and
  firmware pin defines; flag anything that cannot be confirmed from source
  as a TODO for the owner rather than guessing.
- Shape of the fake-data patch (simplest place to inject `Data` state).
- Board images: if KiCad's CLI is available, render the v1.0 PCB; otherwise
  leave a marked placeholder.
- Generated Gerbers are not committed (owner's call not asked; builder's
  call: v1.0 has no fabrication folder and no `kicad-cli` on this machine, so
  the guide teaches plotting them in KiCad).
- Local preview with `mkdocs serve` before pushing.

## Owner's answers (2026-12-01)

- Board: v1.0.
- Licence: Apache-2.0.
- Wiring: standard Raymarine (above); green/blue order unconfirmed.
- Photos: placeholders.
