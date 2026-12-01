# n2k_wind Project Site Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A public MkDocs Material build guide for the v1.0 wind board, firmware and NMEAWind2 app, deployed to GitHub Pages.

**Architecture:** Markdown pages under `site/docs/`, configured by `site/mkdocs.yml`. A GitHub Actions workflow runs `mkdocs gh-deploy` from `site/` on pushes to `main`. App screenshots come from the emulator with a throwaway, never-committed fake-data patch in NMEAWind2.

**Tech Stack:** MkDocs + mkdocs-material 9.8.x (Python, pinned in `site/requirements.txt`), Mermaid via `pymdownx.superfences`, GitHub Actions, Android emulator + adb.

**Spec:** `docs/superpowers/specs/2026-12-01-project-site-design.md`

## Global Constraints

- Audience: sailors building one; plain language, no internals beyond what a builder needs.
- Board revision documented: **v1.0** (`pcb/WindPCB_v1.0`); firmware env **`esp32-c3-seeed_1_0`**. v2.x appears only as "in development" in revision history.
- v1.0 pins (from `platformio.ini`): CAN TX GPIO21, CAN RX GPIO20, SIN GPIO3, COS GPIO2, SPEED GPIO4, no LED, no temp.
- Wiring: bare/shield → GND, red → VCC (8 V), yellow → SPEED, green/blue → SIN/COS, order unconfirmed: "rotate the vane clockwise; if the reading turns the other way, swap green and blue".
- PGNs: sends 130306 (wind), receives 128259 (boat speed, used by the upwash correction).
- Licence: Apache-2.0, root `LICENSE`, stated in site footer (`copyright`) and Reference page.
- Photos and board renders: visible placeholders using a `!!! note "Photo coming"` admonition, not broken images.
- Screenshot captions say "sample data"; no badge in the images.
- `docs/superpowers/**` never published; the site's `docs_dir` is `site/docs`.
- Anything not confirmable from source is written as `!!! warning "TODO (owner)"` in the page, never guessed.
- `site_url: https://titio72.github.io/n2k_wind/`, `repo_url: https://github.com/titio72/n2k_wind`.
- No push, and no change to GitHub Pages settings, without the owner's explicit OK at that moment.

## Review Focus

1. **Relative links under the `/n2k_wind/` subpath** — every internal link and image must resolve when served from a subpath; pinned by `mkdocs build --strict` (Task 1 onwards) plus serving `site/site` under a prefix in Task 4.
2. **N2K termination jumper misuse** — a builder on a mid-backbone node must be told not to terminate; Task 2 test greps for a `!!! danger` admonition on the build page mentioning termination.
3. **Wrong firmware env flashed** — the flash page must name only `esp32-c3-seeed_1_0` as the target; Task 3 test greps that the env string appears and `seeed_2_0` does not.
4. **Phone-width reading** — wide tables (parts list, PGNs, commands) must not break the layout; Task 4 checks the built page at 390 px width in Chrome.
5. **Dark mode** — Mermaid diagram and screenshots must stay legible with the slate scheme; Task 4 checks both palettes.

---

### Task 1: Scaffold, licence and home page

**Files:**
- Create: `LICENSE` (Apache-2.0 full text, copyright line "Copyright 2026 <holder>" where the holder is the name the owner confirms; propose the repo's git author name from `git log --format=%an | sort -u`)
- Create: `site/mkdocs.yml`, `site/requirements.txt`, `site/docs/index.md`, `site/docs/how-it-works.md`
- Modify: `.gitignore` (add `site/site/`)

**Interfaces:**
- Produces: nav entries other tasks fill — `index.md`, `how-it-works.md`, `build-board.md`, `flash.md`, `wiring.md`, `app.md`, `calibrate.md`, `reference.md`; image folder `site/docs/img/` (`img/app/` for screenshots); stub pages contain one heading and `!!! note "Coming soon"`.

- [ ] **Step 1: Write the check script** `site/check.sh`: creates/uses `.venv` in `site/` (gitignored), installs `requirements.txt`, runs `mkdocs build --strict -f site/mkdocs.yml`, then fails if any built file path contains `superpowers`.
- [ ] **Step 2: Run it** — Expected: FAIL (no `mkdocs.yml`).
- [ ] **Step 3: Write `mkdocs.yml`**: `theme: material`, palette with light (`default`) and dark (`slate`) toggle, primary `indigo`, accent `cyan`; features `navigation.sections`, `navigation.footer`, `content.code.copy`, `search.suggest`; markdown extensions `admonition`, `pymdownx.details`, `pymdownx.superfences` with the Mermaid custom fence, `tables`, `attr_list`, `md_in_html`; `copyright: "Apache-2.0 · n2k_wind"`; nav in the order of the Interfaces list. `requirements.txt`: `mkdocs-material==9.8.2`.
- [ ] **Step 4: Write `index.md`** (pitch, "What you need" checklist from the spec's site map item 1, a step list linking each page, photo placeholder) **and `how-it-works.md`** (Mermaid flowchart: masthead sin/cos/speed + 8 V → v1.0 board (ESP32-C3 ADC, MCP2562 CAN) → N2K PGN 130306 out / PGN 128259 in → BLE ↔ NMEAWind2 app; ST50 vs ST60 note from `src/WindSpeed.cpp:13-18`). Stub the other six pages.
- [ ] **Step 5: Run `site/check.sh`** — Expected: build succeeds, no warnings, no `superpowers` path.
- [ ] **Step 6: Commit** `git add LICENSE .gitignore site && git commit -m "Add project site scaffold, home and how-it-works pages, Apache-2.0 licence"`

### Task 2: Hardware pages — build the board, wiring

**Files:**
- Modify: `site/docs/build-board.md`, `site/docs/wiring.md`

**Interfaces:**
- Consumes: Task 1 scaffold and `site/check.sh`.

- [ ] **Step 1: Add checks to `site/check.sh`**: `grep -q '!!! danger' site/docs/build-board.md && grep -qi 'terminat' site/docs/build-board.md`; `grep -qi 'swap' site/docs/wiring.md && grep -qi 'green' site/docs/wiring.md`.
- [ ] **Step 2: Run** — Expected: FAIL on the new greps.
- [ ] **Step 3: Write `build-board.md`**: parts table from the v1.0 schematic (`pcb/WindPCB_v1.0/WindPCB.kicad_sch`, references/values listed with `grep -oE '\(property "(Reference|Value)" "[^"]*"'`, skip `#` power symbols), grouped by function; ordering bare PCBs from JLCPCB via KiCad *File → Fabrication Outputs → Gerbers* + *Drill Files*, zipped; soldering order (low parts first: resistors, caps, ICs/sockets, regulators, connectors, XIAO last); jumpers JP1–JP4 and JP3 with what each does taken from the schematic nets — any jumper whose purpose is not clear from nets becomes a TODO (owner); `!!! danger` box on N2K termination (only at a backbone end); RV1/RV2 trimpot step, and the schematic note "6.2k at 6 V / 4.7k at 7 V / 3.9k at 8 V" quoted as a TODO (owner) asking what it applies to; photo placeholder; revision history (v1.0 documented, v2.0/v2.1 in development).
- [ ] **Step 4: Write `wiring.md`**: masthead colour table (Global Constraints), connector names from the schematic (`J_VCC1`, `J_GND1`, `J_SPEED1`, `J_SIN1`, `J_COS1`, N2K `J6`), the green/blue swap test, N2K drop cable to J6 with pin order from the schematic (TODO (owner) if J6 pin labels are absent), enclosure/mounting notes, photo placeholder.
- [ ] **Step 5: Run `site/check.sh`** — Expected: PASS.
- [ ] **Step 6: Commit** `git commit -am "Site: board build and wiring pages"`

### Task 3: Firmware pages — flash, calibrate, reference

**Files:**
- Modify: `site/docs/flash.md`, `site/docs/calibrate.md`, `site/docs/reference.md`

- [ ] **Step 1: Add checks**: `grep -q 'esp32-c3-seeed_1_0' site/docs/flash.md && ! grep -q 'seeed_2_0' site/docs/flash.md`; `grep -q 130306 site/docs/reference.md && grep -q 128259 site/docs/reference.md && grep -qi apache site/docs/reference.md`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Write `flash.md`**: install VS Code + PlatformIO, clone repo, `pio run -e esp32-c3-seeed_1_0 -t upload`, serial monitor at 115200 (`pio device monitor -e esp32-c3-seeed_1_0`), what a healthy boot log looks like (take the startup lines from `src/main.cpp`), note that `upload_port` is `/dev/ttyACM0` and how to change it on Windows/macOS.
- [ ] **Step 4: Write `calibrate.md`**: from `src/CommandHandler.cpp:326-343` and `src/Calibration.cpp` — vane type ST50/ST60, sin/cos calibration (auto calibration + threshold, finalize, abort, factory reset), direction offset, speed adjustment, smoothing, upwash correction table (enable, rows by TWS, import), each tied to the app page where it's done (link to `app.md` anchors).
- [ ] **Step 5: Write `reference.md`**: PGN table (130306 out, 128259 in); BLE command letter table (the 18 commands at `src/CommandHandler.cpp:326-343`, one-line meaning each); troubleshooting (no wind on plotter → check N2K power/termination/serial log; direction mirrored → swap green/blue; speed off → vane type/speed adjust); licence section (Apache-2.0, link to `LICENSE`); links to firmware and app repos.
- [ ] **Step 6: Run `site/check.sh`** — Expected: PASS.
- [ ] **Step 7: Commit** `git commit -am "Site: flashing, calibration and reference pages"`

### Task 4: App screenshots, app page, deploy workflow

**Files:**
- Temporary only (never committed): `~/AndroidStudioProjects/NMEAWind2/app/src/main/java/com/aboni/n2kRouter/MainActivity.kt:69-70`
- Create: `site/docs/img/app/{wind,calibration,adjust,correction,settings}.png`, `.github/workflows/site.yml`
- Modify: `site/docs/app.md`

- [ ] **Step 1: Record NMEAWind2's clean state**: `git -C ~/AndroidStudioProjects/NMEAWind2 status --porcelain` → Expected: empty (if not, stop and ask the owner).
- [ ] **Step 2: Fake-data patch**: in `MainActivity.kt` replace `link.status`/`link.data` with fixed `MutableStateFlow`s: status `LinkState.Connected` with device name `"WindSensor"`; `Data` with AWS 12.0 kn, AWA 40°, smoothed/output equal, sin/cos raw values and low/high bounds inside 0–4095, calibration valid, vane type ST60, offset 0, speed adjustment 100, smoothing 50/50, correction enabled with corrected AWA 38° / AWS 11.6 kn, and a `CorrectionTable` with rows at TWS 6/10/14/20 kn. Use the `BaseValue` setters the classes provide (read `BaseData.kt`).
- [ ] **Step 3: Build and install** on the `Samsung_S26` AVD: `emulator -avd Samsung_S26 &`, `./gradlew installDebug`, launch. Expected: app opens on Wind page showing the sample values.
- [ ] **Step 4: Capture** each of the five pages with `adb exec-out screencap -p > site/docs/img/app/<page>.png`, swiping between them. View each PNG; Expected: populated, no error banner.
- [ ] **Step 5: Revert**: `git -C ~/AndroidStudioProjects/NMEAWind2 checkout -- app/src/main/java/com/aboni/n2kRouter/MainActivity.kt` then `status --porcelain` → Expected: empty. `./gradlew installDebug` again so the emulator holds the real app.
- [ ] **Step 6: Write `app.md`**: install from https://github.com/titio72/WindXAndroid/releases (0.1.0 pre-release, sideload APK), BLE pairing, one section per page with its screenshot (`width="300"` via `attr_list`) and caption "sample data", links to calibrate.md sections; source link.
- [ ] **Step 7: Add check**: five PNGs exist and are non-empty; `site/check.sh` → Expected: PASS.
- [ ] **Step 8: Write `.github/workflows/site.yml`**: on push to `main` with paths `site/**` and the workflow file, plus `workflow_dispatch`; `permissions: contents: write`; steps: checkout, setup-python 3.12, `pip install -r site/requirements.txt`, `mkdocs gh-deploy --force -f site/mkdocs.yml`. Verify with `actionlint` if available, else `python3 -c "import yaml,sys; yaml.safe_load(open('.github/workflows/site.yml'))"`.
- [ ] **Step 9: Visual check** (Review Focus 1, 4, 5): build, serve `site/site` under `/n2k_wind/` (copy it to `<scratchpad>/serve/n2k_wind/`, then `python3 -m http.server -d <scratchpad>/serve`, open `http://localhost:8000/n2k_wind/`), open in Chrome at 390 px and desktop width, light and dark; every page loads, images and Mermaid render, tables scroll horizontally.
- [ ] **Step 10: Commit** `git add site .github && git commit -m "Site: app page with screenshots, Pages deploy workflow"`
- [ ] **Step 11: Stop and ask the owner** before `git push` and before setting Pages source to the `gh-pages` branch (`gh api -X POST repos/titio72/n2k_wind/pages -f 'source[branch]=gh-pages' -f 'source[path]=/'`).
