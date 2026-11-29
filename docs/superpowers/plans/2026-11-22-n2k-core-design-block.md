# N2K Core Design Block Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reusable KiCad 9 design block `N2K_Core` (NMEA 2000 CAN + 5 V + 3.3 V with N2K/MCU power coexistence) extracted from the Wind ADC board and the router v4.0 board.

**Architecture:** One schematic (hierarchical labels = the block interface) plus one PCB layout, stored as a `.kicad_block` folder inside a `.kicad_blocks` library in a new git repo. A test harness project places the block as a sheet; a Python test exports its netlist with `kicad-cli` and asserts the interface and the power topology. ERC and DRC must be clean.

**Tech Stack:** KiCad 9.0 (snap; CLI is `/snap/bin/kicad.kicad-cli`), Python 3 `unittest` (stdlib only), git.

**Spec:** `docs/superpowers/specs/2026-11-22-n2k-core-design-block-design.md` (in the `n2k_wind` repo). Behaviour reference: `n2k_wind/WindPCB ADC/POWER.md`. Source circuits: `n2k_wind/WindPCB ADC/WindPCB.kicad_sch` and `n2k_router_arduino/pcb/n2k_meteo_gps_s3_v4.0/n2k_meteo_gps_s3.kicad_sch`.

## Global Constraints

- Block name `N2K_Core`; repo `/home/aboni/Documents/PlatformIO/Projects/libs/n2k_hw_blocks/`; library folder `n2k_core.kicad_blocks/`; block folder `N2K_Core.kicad_block/`.
- Interface = hierarchical labels, exactly: `GND`, `+12V` (out), `+5V` (out), `+3V3` (bidir), `5V_MCU` (in), `CAN_TX` (in), `CAN_RX` (out).
- Power behaviour = POWER.md R1–R6: N2K-only, USB-only and both connected are all safe; no back-feed; no manual switching.
- OR-ing: 3 × LM66100 (VIN = source, VOUT = rail, CE (pin 3) = VOUT, ST (pin 5) = GND). 5 V rail = 78L05 via LM66100 OR `5V_MCU` via LM66100. 3.3 V rail = TSR1-2433 via LM66100 OR the MCU LDO (the designer wires `+3V3` to the MCU 3V3 pin).
- 5 V regulator: 78L05 (100 mA), SOT-89, sized for the MCP2562 only (IDD max 70 mA dominant, 10 mA recessive). `+5V` out has about 20 mA spare for the application; documented in README.
- MCP2562: VDD on the `+5V` rail, VIO on the `+3V3` rail. NUP2105L on CAN_H/CAN_L. 120 Ω termination behind a jumper, open by default.
- N2K connector: 5-pin JST XH (shield, +12V, GND, CAN_H, CAN_L) plus a parallel PCB-M12 symbol (router footprint `Amphenol_M12A_05PMMR_SF7003`) marked DNP.
- Input protection: fuse/PTC 1 A, TVS SMAJ18CA, series reverse-polarity Schottky (SS14), 100 µF/25 V bulk cap, and a 2-pin jumper that isolates N2K 12 V from the block (as `JP4` on Wind).
- No MCU, no application circuitry, no change to the Wind or router boards.
- Do not hand-edit generated `.kicad_*` files when KiCad tooling can produce them; if a step needs the KiCad GUI, stop and ask the user to do it, naming the exact action.

## Review Focus

1. **Reversed N2K 12 V / GND:** nothing downstream of the diode may see negative voltage and the fuse must not be the only protection. Pinned by Task 2 (diode orientation test).
2. **12 V isolation jumper open (N2K data only, MCU powered from USB):** CAN must still work, so MCP2562 VDD must sit on the `+5V` rail, never directly on the 78L05 output. Pinned by Task 3.
3. **`5V_MCU` left unconnected by the designer:** the block must behave like N2K-only; a 100 kΩ pulldown keeps the LM66100 input defined. Pinned by Task 2.
4. **`CAN_TX` floating while the MCU boots or resets:** must read recessive, not dominant (a dominant bus stalls the whole N2K network); 10 kΩ pull-up on TXD to `+3V3`. Pinned by Task 3.
5. **Bus at 16 V with a 18 V transient:** all parts must tolerate it (78L05 and TSR1-2433 input ratings, TVS standoff vs. 16 V). Pinned by Task 2 (rating check recorded in the README).

---

### Task 1: Repo skeleton, library registration, failing netlist test

**Files:**
- Create: `libs/n2k_hw_blocks/` (git repo), `n2k_core.kicad_blocks/N2K_Core.kicad_block/` (empty), `tests/harness/harness.kicad_pro`, `tests/harness/harness.kicad_sch`, `tests/netlist.py`, `tests/test_n2k_core.py`
- Modify: `~/.config/kicad/9.0/design-block-lib-table` (create if absent)

**Interfaces:**
- Produces: `netlist.export(sch_path: str) -> dict` returning `{"nets": {net_name: set[(ref, pin)]}, "parts": {ref: {"value": str, "footprint": str}}}`, parsed from `kicad-cli sch export netlist --format kicadxml`. All later tests use it.
- Produces: the harness places the block as a sheet and ties every sheet pin to a same-named global label, so net names in the netlist equal the interface names.

- [ ] **Step 1:** `git init` the repo; add the library table entry named `n2k_core` (type `KiCad`, uri = absolute path of `n2k_core.kicad_blocks`). Verify the file parses (matching parentheses) and the folder exists.
- [ ] **Step 2:** Write `tests/netlist.py` (`export` above, using `subprocess.run` on `/snap/bin/kicad.kicad-cli` and `xml.etree.ElementTree`).
- [ ] **Step 3:** Write `test_interface_nets_exist` in `tests/test_n2k_core.py`: asserts each of `GND`, `+12V`, `+5V`, `+3V3`, `5V_MCU`, `CAN_TX`, `CAN_RX` is a key of `export("tests/harness/harness.kicad_sch")["nets"]`.
- [ ] **Step 4:** Create the harness project (root sheet with one sheet symbol referencing the block schematic, pins tied to global labels). The block schematic is a placeholder with only the seven hierarchical labels so the harness loads.
- [ ] **Step 5:** Run `python3 -m unittest tests.test_n2k_core -v`. Expected: `test_interface_nets_exist` passes (placeholder has the labels); this proves the harness and exporter work. Every later test is written before its circuit and must fail first.
- [ ] **Step 6:** Commit: `git add -A && git commit -m "chore: block repo skeleton, harness and netlist exporter"`.

### Task 2: Power section (protection, jumper, regulators, OR-ing)

**Files:**
- Modify: `n2k_core.kicad_blocks/N2K_Core.kicad_block/N2K_Core.kicad_sch`, `tests/test_n2k_core.py`

**Interfaces:**
- Consumes: `netlist.export` (Task 1).
- Produces: nets `/12V_RAW` (jumper side from the connector), `/12V_PROT` (after fuse, TVS and diode, which is also the interface net `+12V`), `/5V_REG` (78L05 output), `/3V3_TSR` (TSR output). Task 3 attaches the connector to `/12V_RAW` and the CAN part to the rails.

- [ ] **Step 1:** Write failing tests in `tests/test_n2k_core.py`:
  - `test_oring_diodes`: for each of the three LM66100 parts, pin 3 and pin 6 are on the same net (VOUT = CE); pin 5 is on `GND`; VOUT nets are exactly `+5V`, `+5V`, `+3V3`; VIN nets are exactly `/5V_REG`, `5V_MCU`, `/3V3_TSR`.
  - `test_regulator_ratings`: the 5 V regulator's value is `L78L05` and its footprint contains `SOT-89`; TSR value contains `TSR1-2433`; the regulators' input net is `+12V` (`/12V_PROT`).
  - `test_reverse_polarity_diode`: a diode part (`SS14`) has anode on the post-jumper/fuse net and cathode on `+12V`; a TVS (`SMAJ18CA`) sits across `/12V_RAW`–`GND` before the diode.
  - `test_5v_mcu_pulldown`: a 100 kΩ resistor connects `5V_MCU` to `GND`.
  - `test_isolation_jumper`: a 2-pin jumper part lies between the connector 12 V net and `/12V_RAW`.
- [ ] **Step 2:** Run the tests; expect the five new tests to FAIL (parts missing).
- [ ] **Step 3:** Build the power schematic in `N2K_Core.kicad_sch` by copying the Wind circuit (U5 → 78L05 `Regulator_Linear:L78L05_SOT89` with `Package_TO_SOT_SMD:SOT-89-3`, U8, U9, U10, U11) and the router protection (fuse → TVS → SS14), with capacitor values taken from Wind/router (100 µF/25 V bulk, 10 µF + 100 nF at the 78L05 output, 100 µF + 10 µF at the 3.3 V rail, 10 µF at the 5 V rail). Replace the router's 1N4148 with SS14.
- [ ] **Step 4:** Run the tests; expect all PASS. Run `kicad.kicad-cli sch erc` on the block schematic; expect zero errors (warnings about hierarchical labels on a root sheet are acceptable only if listed in the README).
- [ ] **Step 5:** Record in `README.md` (created in Task 5) the rating check for Review Focus 5. For now add the figures as a comment block at the top of the schematic's text field: 78L05 and TSR1-2433 input maximums (from the datasheets; if a datasheet is not available, state that and flag it).
- [ ] **Step 6:** Commit: `git commit -am "feat: N2K_Core power section with protection and ideal-diode OR-ing"`.

### Task 3: CAN section and connectors

**Files:**
- Modify: `N2K_Core.kicad_sch`, `tests/test_n2k_core.py`

**Interfaces:**
- Consumes: nets `/12V_RAW`, `+5V`, `+3V3`, `GND` (Task 2).
- Produces: connector pin map (JST XH, pin 1–5 = shield, `/12V_RAW` side, GND, CAN_H, CAN_L; M12 per router footprint) used by the layout in Task 4.

- [ ] **Step 1:** Write failing tests:
  - `test_mcp2562_supply`: MCP2562 VDD (pin 3) is on `+5V` and VIO (pin 5) on `+3V3`; pin 8 (STBY) is on `GND`.
  - `test_can_interface`: MCP2562 TXD (pin 1) is on `CAN_TX`, RXD (pin 4) on `CAN_RX`.
  - `test_txd_pullup`: a 10 kΩ resistor connects `CAN_TX` to `+3V3`.
  - `test_esd_and_termination`: NUP2105L pins 1–2 are on CAN_H/CAN_L and pin 3 on `GND`; a 120 Ω resistor is in series with a 2-pin jumper between CAN_H and CAN_L.
  - `test_connectors_parallel`: the JST XH 5-pin and the M12 symbol have identical net connections pin for pin, and the M12 has attribute DNP.
- [ ] **Step 2:** Run the tests; expect FAIL.
- [ ] **Step 3:** Add MCP2562, NUP2105L, termination, 10 kΩ TXD pull-up, JST XH 5-pin and the DNP M12 symbol; pull parts and values from the Wind schematic (JST pinout per Wind J6/JP1) and the router.
- [ ] **Step 4:** Run all tests; expect PASS. Run ERC; zero errors.
- [ ] **Step 5:** Commit: `git commit -am "feat: N2K_Core CAN transceiver, termination and connectors"`.

### Task 4: PCB layout block

**Files:**
- Create/Modify: `N2K_Core.kicad_block/N2K_Core.kicad_pcb`
- Test: `tests/test_drc.py`

**Interfaces:**
- Consumes: the finished block schematic (Tasks 2–3).
- Produces: a placed and routed 2-layer layout with the interface nets as the only connections the application board needs to make.

- [ ] **Step 1:** Write `test_drc_clean` in `tests/test_drc.py`: runs `kicad.kicad-cli pcb drc --severity-error` on the block PCB and asserts the report has zero violations and zero unconnected items.
- [ ] **Step 2:** Run it; expect FAIL (no PCB yet).
- [ ] **Step 3:** Update the PCB from the schematic and lay out, reusing the Wind routing where parts match. Requirements: copper pour on the 78L05 SOT-89 tab pad (heat, see spec); input and TVS close to the connector; ground return of the CAN section away from the 3.3 V regulator loop. This step needs the KiCad GUI (placement and routing): stop and ask the user to do it, or to hand over the layout started from the Wind board for review.
- [ ] **Step 4:** Run `test_drc_clean`; expect PASS.
- [ ] **Step 5:** Commit: `git commit -am "feat: N2K_Core PCB layout block"`.

### Task 5: README, spec, and designer-chooser check

**Files:**
- Create: `README.md` (repo root), `n2k_core.kicad_blocks/N2K_Core.kicad_block/N2K_Core.json` (block metadata) if KiCad requires it.

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1:** Write `README.md`: interface table (copy from the spec), how to use the block (the designer wires `+3V3` to the MCU 3V3 pin and `5V_MCU` to the MCU 5V/VBUS pin), the `+5V` current budget (about 20 mA spare), connector choice (JST XH or M12, fit one), power modes (POWER.md §4 reworded for the block), the Review-Focus-5 rating check, and the open bench points V1–V4 from POWER.md.
- [ ] **Step 2:** Run the full test suite: `python3 -m unittest discover -s tests -v`; expect all PASS.
- [ ] **Step 3:** Ask the user to open KiCad, open the design block chooser in a new project, and place `N2K_Core` as a sheet; expected: the block appears under library `n2k_core` and its seven sheet pins match the interface table. Record the outcome.
- [ ] **Step 4:** Commit: `git add -A && git commit -m "docs: N2K_Core README and usage"`.
