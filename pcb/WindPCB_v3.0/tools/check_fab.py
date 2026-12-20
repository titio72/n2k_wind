#!/usr/bin/env python3
"""Check the files that go to JLCPCB: nothing missing, nothing that should be fitted by hand."""
import csv, pathlib, re, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAB = ROOT / "fabrication"
WANT = {"Copper,L1,Top": 1, "Copper,L2,Inr": 1, "Copper,L3,Inr": 1, "Copper,L4,Bot": 1, "Soldermask,Top": 1, "Soldermask,Bot": 1,
        "Legend,Top": 1, "Legend,Bot": 1, "Paste,Top": 1, "Profile,NP": 1}
# Seen in JLCPCB's preview: their drawing of these parts starts from another angle than KiCad's (degrees, anticlockwise)
TURN = {"Q1": 180, "U2": -90, "U3": -90, "U5": -90, "U7": -90}
bad = []


def need(ok, what):
    if not ok:
        bad.append(what)


def main():
    z = FAB / "WindPCB_gerbers.zip"
    if not z.exists():
        sys.exit("FAIL: no fabrication/WindPCB_gerbers.zip")
    z = zipfile.ZipFile(z)
    functions = [m[1] for n in z.namelist() for m in [re.search(r"TF\.FileFunction,([^*]*)\*", z.read(n)[:2000].decode("latin1"))] if m and not n.endswith(".drl")]
    for k, v in WANT.items():
        n = sum(f.startswith(k) for f in functions); need(n == v, f"{n} gerber files for {k}, want {v}")
    need(len(functions) == len(WANT), f"gerber layers: {functions}")
    drills = [n for n in z.namelist() if n.endswith(".drl")]
    need(len(drills) == 2 and all(re.search(rb"^X", z.read(n), re.M) for n in drills), f"drill files {drills}")

    sys.path.insert(0, str(ROOT / "tools"))
    from check_nets import netlist
    bom = list(csv.DictReader((FAB / "WindPCB_BOM_JLCPCB.csv").open()))
    cpl = list(csv.DictReader((FAB / "WindPCB_CPL_JLCPCB.csv").open()))
    need(list(bom[0]) == ["Comment", "Designator", "Footprint", "LCSC Part #"], f"BOM columns {list(bom[0])}")
    need(list(cpl[0]) == ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], f"placement columns {list(cpl[0])}")
    inbom = [r for row in bom for r in row["Designator"].split(",")]; placed = [r["Designator"] for r in cpl]
    need(len(inbom) == len(set(inbom)) and len(placed) == len(set(placed)), "a part is listed twice")
    need(set(inbom) == set(placed), f"BOM and placement differ: {sorted(set(inbom) ^ set(placed))}")
    for r in inbom:
        need(not re.match(r"TP|H|JP", r) and r not in ("J1", "J2", "R16"), f"{r} must not be machine fitted")
    everything = {r for r in netlist()[0] if not re.match(r"TP|H\d|JP", r)} - {"J1", "J2", "R16"}
    need(set(inbom) == everything, f"parts missing from the files: {sorted(everything ^ set(inbom))}")
    need(all(re.fullmatch(r"C\d+", row["LCSC Part #"]) for row in bom), "a BOM line has no LCSC number")
    on_board = {}
    for f in (ROOT / "WindPCB.kicad_pcb").read_text().split("\n\t(footprint ")[1:]:
        at = re.search(r"\n\t\t\(at \S+ \S+?(?: (\S+))?\)", f); on_board[re.search(r'"Reference" "(.*?)"', f)[1]] = float(at[1] or 0)
    for r in cpl:
        want = (on_board[r["Designator"]] + TURN.get(r["Designator"], 0)) % 360
        need(float(r["Rotation"]) == want, f"{r['Designator']} rotation is {r['Rotation']}, JLCPCB needs {want:.0f}")
    need(all(r["Layer"] == "Top" for r in cpl), "a part is not on the top side")
    for n in ("WindPCB_schematic.pdf", "WindPCB_assembly.pdf", "WindPCB_top.png", "WindPCB_bottom.png"):
        need((FAB / n).exists() and (FAB / n).stat().st_size > 10000, f"{n} missing or empty")
    print("\n".join(bad)); print(f"{'FAIL' if bad else 'OK'} {len(bad)} problems ({len(functions)} gerber layers, {len(drills)} drill files, {len(bom)} BOM lines, {len(placed)} parts)")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
