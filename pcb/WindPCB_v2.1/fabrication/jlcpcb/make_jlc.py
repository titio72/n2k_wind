#!/usr/bin/env python3
"""Regenerate the JLCPCB assembly files from the schematic and the board.

  fabrication/WindPCB_BOM.csv            general BOM (with LCSC column)
  fabrication/jlcpcb/WindPCB_BOM_JLCPCB.csv
  fabrication/jlcpcb/WindPCB_CPL_JLCPCB.csv
  fabrication/jlcpcb/gerbers/ and WindPCB_v2.1_gerbers.zip (every copper layer in the board)

CPL rotation fixes (JLCPCB footprint 0deg != KiCad 0deg) are keyed by LCSC part,
in degrees CCW positive. They were found on the JLCPCB 3D preview for the same
LCSC parts on n2k_router_arduino (pcb/n2k_meteo_gps_s3_v5.0, make_jlc_cpl.py).
Through-hole parts are placed at their pad centre: KiCad's THT footprints have
their origin on pin 1, JLCPCB centres them.

usage (from the project dir): python3 fabrication/jlcpcb/make_jlc.py [kicad-cli]"""
import csv, glob, json, math, os, re, subprocess, sys, zipfile

CLI = sys.argv[1] if len(sys.argv) > 1 else "/snap/bin/kicad.kicad-cli"
NAME = "WindPCB"
OUT = "fabrication/jlcpcb"

OFFSET = {  # LCSC: degrees (-90 = 90 deg clockwise)
    "C14486": -90,     # NUP2105L, SOT-23            (router D3)
    "C2869734": -90,   # LM66100DCKR, SOT-363        (router U4-U6)
    "C191417": -90,    # MCP2562T-E/SN, SOIC-8       (router U2)
    "C22433320": -90,  # TCAN3413DR, SOIC-8          (pin 1 from v3.0 tools/jlc_drawings.csv)
    "C56997": -90,     # MCP3202-CI/SN, SOIC-8       (not on router: same as its SOIC-8s)
    "C124694": 180,    # MC78M08BDTRKG, DPAK        (JLCPCB preview, this board)
    "C7469": 180,      # SN74AHC1G14DBVR, SOT-23-5   (router U9)
    "C32713268": 90,   # 1x2 pin header              (router JP1/JP2)
    "C157991": 180,    # JST XH 5p                   (router J1)
}
# JLCPCB centre relative to KiCad's footprint origin, mm in the unrotated footprint
# (x right, y up); it turns with the part.
SHIFT = {
    "C124694": (-1.89, 0),  # DPAK: JLCPCB centres midway between pin pads and tab pad
}
# Checked on the router with no fix needed: C43116 SOT-89, C47460/C151240 SMA,
# C5156920 LED 0805, C128462/C336737 electrolytics, C151170 1812, chip R/C.
UNVERIFIED = {"C22433320": "TCAN3413DR SOIC-8 (fix inferred)",
              "C5369643": "K7803-500R3 module",
              "C56997": "MCP3202 SOIC-8 (fix inferred)"}


def tht_centres(pcb):
    """ref -> pad centre (x, y) in KiCad board coords (mm, y down), THT parts only."""
    t = open(pcb).read()
    out = {}
    for m in re.finditer(r"\n\t\(footprint ", t):
        s = m.start(); e = t.index("\n\t)\n", s); b = t[s:e]
        if "(attr through_hole" not in b:
            continue
        ref = re.search(r'\(property "Reference" "([^"]+)"', b).group(1)
        a = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", b)
        X, Y, th = float(a.group(1)), float(a.group(2)), math.radians(float(a.group(3) or 0))
        P = [(float(x), float(y)) for x, y in
             re.findall(r'\(pad "[^"]*" thru_hole \w+\s*\(at ([-\d.]+) ([-\d.]+)', b)]
        dx = sum(p[0] for p in P) / len(P); dy = sum(p[1] for p in P) / len(P)
        out[ref] = (X + dx * math.cos(th) + dy * math.sin(th),
                    Y - dx * math.sin(th) + dy * math.cos(th))
    return out


def cli(*args):
    subprocess.run([CLI, *args], check=True, capture_output=True)


def check_board():
    """Stop if the saved board has rule errors, such as zones not refilled after an edit."""
    rpt = f"{OUT}/.drc.json"
    cli("pcb", "drc", f"{NAME}.kicad_pcb", "--severity-error", "--format", "json", "-o", rpt)
    d = json.load(open(rpt)); os.remove(rpt)
    bad = d["violations"] + d["unconnected_items"]
    if bad:
        kinds = sorted({b["type"] for b in bad})
        sys.exit(f"{len(bad)} board errors ({', '.join(kinds)}): nothing written. "
                 "Refill zones (B) in KiCad, run DRC, save, and try again.")


def gerbers():
    """Plot gerbers and drills, and zip them. Copper layers are read from the board."""
    t = open(f"{NAME}.kicad_pcb").read()
    i = t.index("\n\t(layers")
    copper = re.findall(r'"([^"]+\.Cu)"', t[i:t.index("\n\t)", i)])
    out = f"{OUT}/gerbers"
    for p in glob.glob(f"{out}/{NAME}-*"):
        os.remove(p)
    cli("pcb", "export", "gerbers", f"{NAME}.kicad_pcb", "-o", out + "/", "-l", ",".join(copper + [
        "F.Paste", "B.Paste", "F.Silkscreen", "B.Silkscreen", "F.Mask", "B.Mask", "Edge.Cuts"]))
    cli("pcb", "export", "drill", f"{NAME}.kicad_pcb", "-o", out + "/", "--format", "excellon",
        "--excellon-units", "mm", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2")
    files = sorted(p for p in glob.glob(f"{out}/{NAME}-*") if not p.endswith((".gbr", ".gbrjob")))
    plotted = [p for p in files if "FileFunction,Copper" in open(p).read()]
    assert len(plotted) == len(copper), (copper, plotted)
    with zipfile.ZipFile(f"{OUT}/{NAME}_v2.1_gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, os.path.basename(p))
    print(len(copper), "copper layers in the gerbers:", ", ".join(copper))


dkey = lambda d: (re.match(r"[A-Z_]+", d).group(), int(re.search(r"\d+$", d).group()))

if __name__ == "__main__":
    check_board()
    raw, pos = f"{OUT}/.bom_raw.csv", f"{OUT}/.pos.csv"
    cli("sch", "export", "bom", f"{NAME}.kicad_sch", "-o", raw,
        "--fields", "Reference,Value,Footprint,${QUANTITY},${DNP},MPN,Manufacturer,LCSC",
        "--labels", "Designator,Value,Footprint,Qty,DNP,MPN,Manufacturer,LCSC",
        "--group-by", "Value,Footprint,MPN,LCSC,${DNP}", "--ref-range-delimiter", "")
    cli("pcb", "export", "pos", f"{NAME}.kicad_pcb", "-o", pos,
        "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp")
    rows = [r for r in csv.DictReader(open(raw))]
    os.remove(raw)
    for r in rows:
        r["Designator"] = ",".join(sorted(r["Designator"].split(","), key=dkey))
    rows.sort(key=lambda r: dkey(r["Designator"].split(",")[0]))

    with open(f"fabrication/{NAME}_BOM.csv", "w", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        w.writerow(["Designator", "Value", "Footprint", "Quantity", "MPN", "Manufacturer", "LCSC"])
        for r in rows:
            if r["DNP"]:
                continue
            w.writerow([r["Designator"].replace(",", ", "), r["Value"], r["Footprint"], r["Qty"],
                        r["MPN"], r["Manufacturer"], r["LCSC"]])

    # one line per LCSC part; parts with no LCSC code stay, so JLCPCB flags them
    jlc, lcsc_of = {}, {}
    for r in rows:
        if r["DNP"]:
            continue
        refs = r["Designator"].split(",")
        key = r["LCSC"] or r["Designator"]
        j = jlc.setdefault(key, {"refs": [], "vals": [], "fp": r["Footprint"].split(":")[-1],
                                 "lcsc": r["LCSC"]})
        j["refs"] += refs; j["vals"].append(r["Value"])
        lcsc_of.update({x: r["LCSC"] for x in refs})
    with open(f"{OUT}/{NAME}_BOM_JLCPCB.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for j in sorted(jlc.values(), key=lambda j: dkey(sorted(j["refs"], key=dkey)[0])):
            w.writerow(["/".join(dict.fromkeys(j["vals"])), ",".join(sorted(j["refs"], key=dkey)),
                        j["fp"], j["lcsc"]])

    C = tht_centres(f"{NAME}.kicad_pcb")
    with open(f"{OUT}/{NAME}_CPL_JLCPCB.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in csv.DictReader(open(pos)):
            ref = r["Ref"]
            if ref not in lcsc_of:
                continue
            x, y = float(r["PosX"]), float(r["PosY"])
            if ref in C:                      # pos file is y-up
                x, y = C[ref][0], -C[ref][1]
            dx, dy = SHIFT.get(lcsc_of[ref], (0, 0)); th = math.radians(float(r["Rot"]))
            x += dx * math.cos(th) - dy * math.sin(th)
            y += dx * math.sin(th) + dy * math.cos(th)
            rot = (float(r["Rot"]) + OFFSET.get(lcsc_of[ref], 0)) % 360
            w.writerow([ref, f"{x:.4f}mm", f"{y:.4f}mm",
                        "Top" if r["Side"] == "top" else "Bottom", f"{rot:g}"])
    os.remove(pos)

    gerbers()
    print(len(jlc), "JLCPCB BOM lines;", "THT centred:", ",".join(sorted(C, key=dkey)))
    print("no LCSC code:", ",".join(sorted((x for x, l in lcsc_of.items() if not l), key=dkey)))
    for l, what in UNVERIFIED.items():
        refs = sorted((x for x, v in lcsc_of.items() if v == l), key=dkey)
        if refs:
            print(f"check rotation in JLCPCB preview: {','.join(refs)} {what}")
