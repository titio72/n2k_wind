#!/usr/bin/env python3
"""Turn KiCad's netlist and position file into JLCPCB's two assembly files. Usage: jlc_files.py <kicad positions.csv>"""
import csv, pathlib, re, sys
from check_nets import netlist

FAB = pathlib.Path(__file__).resolve().parent.parent / "fabrication"
HAND = ("J1", "J2")  # soldered by hand
# JLCPCB draws these parts from another starting angle than KiCad (degrees, anticlockwise), as seen in their preview.
# Change it here and in check_fab.py if a part number changes.
TURN = {"Q1": 180, "U2": -90, "U3": -90, "U5": -90, "U7": -90}
key = lambda r: (re.match(r"\D+", r)[0], int(re.search(r"\d+", r)[0]))

comps = {r: c for r, c in netlist()[0].items() if not re.match(r"TP|H\d|JP", r) and r not in HAND and not c["dnp"]}
lines = {}
for r, c in comps.items():
    lines.setdefault((c["fields"]["LCSC"], c["value"], c["footprint"].split(":")[1]), []).append(r)
with (FAB / "WindPCB_BOM_JLCPCB.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (code, value, fp), refs in sorted(lines.items(), key=lambda x: key(sorted(x[1], key=key)[0])):
        w.writerow([value, ",".join(sorted(refs, key=key)), fp, code])
with (FAB / "WindPCB_CPL_JLCPCB.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for p in sorted(csv.DictReader(open(sys.argv[1])), key=lambda p: key(p["Ref"])):
        if p["Ref"] in comps:
            w.writerow([p["Ref"], f"{float(p['PosX']):.3f}mm", f"{float(p['PosY']):.3f}mm", "Top" if p["Side"] == "top" else "Bottom", f"{(float(p['Rot']) + TURN.get(p['Ref'], 0)) % 360:.0f}"])
