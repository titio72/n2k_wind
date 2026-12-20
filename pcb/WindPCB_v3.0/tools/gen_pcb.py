#!/usr/bin/env python3
"""Build the v3.0 board from the schematic netlist. One-time generator: after Task 6 the .kicad_pcb is the master.
Run with plain python3: it exports the netlist, then restarts itself inside KiCad."""
import json, math, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parent.parent
TMP = ROOT / ".netlist.json"
W, H = 74.0, 54.0
JAVA = "/usr/lib/jvm/java-25-openjdk-amd64/bin/java"
JAR = pathlib.Path.home() / ".cache/windpcb-tools/freerouting-2.6.0.jar"
OX, OY = 100.0, 60.0   # board corner on the sheet

# ref: (x, y, rotation), from the board's top left corner
PLACE = {
    "H1": (4, 4, 0), "H2": (70, 4, 0), "H3": (4, 50, 0), "H4": (70, 50, 0),
    "J1": (11.2, 16.84, 270), "J2": (65.8, 34.62, 90), "J3": (47.5, 50.35, 0), "U6": (39, 13.25, 0),
    # input protection
    "F1": (18.2, 14.6, 90), "D1": (19.6, 9.1, 0), "Q1": (22.6, 14.2, 180), "D4": (26, 13.6, 270), "R1": (21.9, 17.4, 180),
    "C1": (20.5, 21.7, 0), "C2": (26.7, 21, 90), "TP1": (26.9, 17.3, 0),
    # CAN
    "D11": (18.4, 28.8, 0), "U5": (24.2, 30, 180), "C26": (29.7, 28.2, 0), "C27": (30, 30.1, 0), "C28": (20.4, 26.3, 0),
    "R22": (18.2, 32.2, 180), "JP1": (18.2, 34.8, 180), "TP11": (29.6, 33.4, 0), "TP12": (29.6, 25.9, 0),
    # buck
    "D2": (15.2, 49.3, 180), "D3": (15.2, 51.8, 180), "C3": (20, 49.6, 0), "C4": (20, 47.2, 0), "U1": (20, 44, 0),
    "C5": (22.4, 40.6, 0), "L1": (27.4, 44.4, 0), "C6": (27.6, 49.2, 180), "C7": (27.6, 51.7, 180),
    "R4": (16.2, 43.05, 180), "R3": (16.2, 41.4, 0), "C8": (16.2, 39.8, 0), "TP2": (23.6, 51.9, 0), "TP4": (31.5, 51.2, 0),
    # processor
    "C30": (27.6, 7.9, 180), "C29": (27.2, 10, 180), "R23": (31.6, 22.2, 0), "C31": (31.6, 23.9, 0), "R24": (35.6, 22.2, 0),
    "R25": (35.6, 23.9, 0), "R27": (43.6, 22.2, 0), "R32": (39.6, 22.2, 0), "SW1": (36.6, 44.2, 0), "SW2": (36.6, 50.6, 0),
    "TP13": (44.6, 25.2, 0), "TP14": (44.6, 28, 0), "TP6": (33.4, 27, 0), "TP7": (54.2, 47.6, 0),
    # USB
    "U7": (47.5, 41.6, 90), "R30": (47.5, 33.5, 180), "R31": (48.4, 37.6, 270), "R28": (43.3, 43.4, 90), "R29": (51.7, 43.4, 90), "R2": (43.3, 39.6, 90),
    # LEDs
    "D6": (57.6, 51.6, 180), "R7": (57.6, 49.6, 180), "D12": (63, 51.6, 180), "R26": (63, 49.6, 180),
    # 8 V supply
    "U2": (57.2, 43, 180), "C9": (52.6, 40.2, 180), "D5": (57.2, 46.3, 0), "C11": (53.6, 38, 180), "C10": (61.8, 45.2, 270), "C12": (62.1, 41.9, 180),
    "R5": (62.1, 40.3, 180), "R6": (62.1, 38.7, 0), "FB1": (60.2, 36.2, 0), "TP3": (64, 47.2, 0),
    # masthead inputs
    "D7": (58.6, 30.81, 180), "D8": (58.6, 27, 180), "D9": (58.6, 23.19, 180), "D10": (58.6, 19.38, 180),
    "C13": (58.6, 32.9, 180), "C14": (58.6, 28.9, 180), "C15": (58.6, 25.1, 180), "C16": (58.6, 21.3, 180),
    "R17": (54.3, 30, 0), "R18": (54.3, 28.4, 180), "R19": (54.3, 26.8, 0), "C23": (54.3, 25.2, 0), "U4": (50.2, 28, 180), "C24": (50.6, 25.2, 0), "TP10": (50.4, 31.6, 0),
    # ADC
    "U3": (54.6, 11.6, 270), "R8": (62, 8.4, 180), "R9": (62, 10, 0), "C17": (62, 11.6, 0), "R10": (62, 13.2, 180), "R11": (62, 14.8, 0), "C18": (62, 16.4, 0),
    "TP8": (66.4, 7.8, 0), "TP9": (66.4, 10.4, 0),
    "C20": (58.6, 16.9, 0), "C22": (54.6, 16.9, 180), "C21": (54.2, 18.9, 180), "C19": (54.3, 21, 180), "R12": (54.3, 22.6, 0),
    "R14": (50.6, 16.9, 0), "R13": (50.6, 18.5, 180), "R15": (50.6, 20.1, 0), "R16": (50.6, 21.7, 0), "TP5": (47.85, 22.6, 0),
    "R20": (49.9, 35.2, 0), "R21": (53.6, 35.2, 0), "C25": (50.6, 23.3, 0),
}

POWER = ["/Power/N2K_12V", "/Power/12V_FUSED", "+12V", "/Power/VIN_BUCK", "VBUS", "/Power/SW", "+3V3"]
CLASSES = {  # name: (clearance, track, via, drill, nets)
    "Default": (0.2, 0.2, 0.6, 0.3, []), "Power": (0.2, 0.8, 0.8, 0.4, POWER), "Rail8V": (0.2, 0.4, 0.6, 0.3, ["+8V", "8V_MAST"]),
    "USB": (0.2, 0.25, 0.6, 0.3, ["/Processor/USB_*"]), "CAN": (0.2, 0.25, 0.6, 0.3, ["CAN_H", "CAN_L"]),
}


def write_project():
    p = ROOT / "WindPCB.kicad_pro"
    j = json.loads(p.read_text())
    j["net_settings"] = {
        "meta": {"version": 4}, "net_colors": None, "netclass_assignments": None,
        "classes": [{"name": n, "clearance": c, "track_width": t, "via_diameter": v, "via_drill": d, "priority": 2147483647 if n == "Default" else i,
                     "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": t, "diff_pair_gap": 0.2, "diff_pair_via_gap": 0.25,
                     "bus_width": 12, "wire_width": 6, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
                    for i, (n, (c, t, v, d, _)) in enumerate(CLASSES.items())],
        "netclass_patterns": [{"netclass": n, "pattern": q} for n, v in CLASSES.items() for q in v[4]]}
    j.setdefault("board", {}).setdefault("design_settings", {})["rules"] = {
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.6, "min_via_annular_width": 0.15, "min_through_hole_diameter": 0.3,
        "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3, "min_silk_clearance": 0.0,
        "min_text_height": 0.8, "min_text_thickness": 0.12, "min_connection": 0.0, "solder_mask_to_copper_clearance": 0.0,
        "min_resolved_spokes": 2, "max_error": 0.005, "use_height_for_length_calcs": True}
    p.write_text(json.dumps(j, indent=2) + "\n")


def outer():
    from check_nets import parse, get
    net = ROOT / ".netlist.net"
    subprocess.run([ROOT / "tools/kicad.sh", "cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, ROOT / "WindPCB.kicad_sch"],
                   check=True, stdout=subprocess.DEVNULL)
    t = parse(net.read_text()); net.unlink()
    comps = []
    for c in get(t, "components")[1:]:
        sp = get(c, "sheetpath")
        props = {get(p, "name")[1]: (get(p, "value") or ["", ""])[1] for p in c if isinstance(p, list) and p[0] == "property"}
        comps.append(dict(ref=get(c, "ref")[1], value=get(c, "value")[1], fp=get(c, "footprint")[1], path=get(sp, "tstamps")[1] + get(c, "tstamps")[1],
                          sheet=get(sp, "names")[1], sheetfile=props.get("Sheetfile", ""), dnp="dnp" in props, nobom="exclude_from_bom" in props,
                          datasheet=(get(c, "datasheet") or ["", ""])[1], desc=(get(c, "description") or ["", ""])[1],
                          fields={x[1][1]: (x[2] if len(x) > 2 else "") for x in get(c, "fields")[1:]}))
    nets = {get(n, "name")[1]: [[get(x, "ref")[1], get(x, "pin")[1]] for x in n if isinstance(x, list) and x[0] == "node"] for n in get(t, "nets")[1:]}
    TMP.write_text(json.dumps({"comps": comps, "nets": nets}))
    write_project()
    r = subprocess.run([ROOT / "tools/kicad.sh", "py", HERE, "inner"]).returncode
    TMP.unlink()
    if r or "critical" in sys.argv:
        return r
    ses = ROOT / ".route.ses"; ses.unlink(missing_ok=True)
    log = (ROOT / ".route.log").open("w")
    subprocess.run(["unshare", "-rn", JAVA, "-Djava.awt.headless=true", "-jar", JAR, "-de", ROOT / ".route.dsn", "-do", ses, "-mp", "60", "-mt", "1"], stdout=log, stderr=log, timeout=600)
    if not ses.exists():
        sys.exit("Freerouting wrote no result, see .route.log")
    return subprocess.run([ROOT / "tools/kicad.sh", "py", HERE, "finish"]).returncode


def inner():
    import pcbnew
    from pcbnew import VECTOR2I_MM as V
    d = json.loads(TMP.read_text())
    out = ROOT / "WindPCB.kicad_pcb"
    out.unlink(missing_ok=True)
    b = pcbnew.NewBoard(str(out))
    b.SetCopperLayerCount(4)
    at = lambda x, y: V(OX + x, OY + y)
    b.SetLayerName(pcbnew.In1_Cu, "GND.Cu"); b.SetLayerName(pcbnew.In2_Cu, "PWR.Cu")
    tb = b.GetTitleBlock(); tb.SetTitle("N2K Wind board"); tb.SetRevision("3.0"); tb.SetDate("2026-12-20")
    stock = "/snap/kicad/current/usr/share/kicad/footprints/"
    pinnet = {}
    for n in d["nets"]:
        b.Add(pcbnew.NETINFO_ITEM(b, n))
    for n, nodes in d["nets"].items():
        for r, p in nodes:
            pinnet[(r, p)] = b.FindNet(n)
    missing = []
    for c in d["comps"]:
        lib, name = c["fp"].split(":")
        f = pcbnew.FootprintLoad(str(ROOT / "libs/windpcb.pretty") if lib == "windpcb" else stock + lib + ".pretty", name)
        f.SetFPID(pcbnew.LIB_ID(lib, name)); f.SetReference(c["ref"]); f.SetValue(c["value"])
        f.SetPath(pcbnew.KIID_PATH(c["path"])); f.SetSheetname(c["sheet"]); f.SetSheetfile(c["sheetfile"])
        f.SetDNP(c["dnp"]); f.SetExcludedFromBOM(c["nobom"])
        for k, v in c["fields"].items():
            if k not in ("Footprint",):
                f.SetField(k, v)
        for fld in f.GetFields():
            if fld.GetName() not in ("Reference", "Value"):
                fld.SetVisible(False)
        for p in f.Pads():
            if (c["ref"], p.GetNumber()) in pinnet:
                p.SetNet(pinnet[(c["ref"], p.GetNumber())])
        if c["ref"] not in PLACE:
            missing.append(c["ref"]); continue
        x, y, rot = PLACE[c["ref"]]
        f.SetPosition(at(x, y)); f.SetOrientationDegrees(rot)
        b.Add(f)
    if missing:
        sys.exit(f"no position for {missing}")
    # outline with rounded corners
    R = 2.0
    def edge(a, c):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(at(*a)); s.SetEnd(at(*c)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1)); b.Add(s)
    edge((R, 0), (W - R, 0)); edge((W, R), (W, H - R)); edge((W - R, H), (R, H)); edge((0, H - R), (0, R))
    q = R * (1 - math.sqrt(.5))
    for s0, m, e in [((0, R), (q, q), (R, 0)), ((W - R, 0), (W - q, q), (W, R)), ((W, H - R), (W - q, H - q), (W - R, H)), ((R, H), (q, H - q), (0, H - R))]:
        a = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); a.SetArcGeometry(at(*s0), at(*m), at(*e)); a.SetLayer(pcbnew.Edge_Cuts); a.SetWidth(pcbnew.FromMM(0.1)); b.Add(a)
    # antenna strip: nothing metal on any layer
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("Antenna")
    z.SetLayerSet(pcbnew.LSET.AllCuMask(4))
    for fn in (z.SetDoNotAllowCopperPour, z.SetDoNotAllowTracks, z.SetDoNotAllowVias): fn(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    ux = PLACE["U6"][0]
    for x, y in [(ux - 24.1, -1), (ux + 24.1, -1), (ux + 24.1, 6.4), (ux - 24.1, 6.4)]:
        ol.Append(at(x, y))
    b.Add(z)
    for h in ("H1", "H2", "H3", "H4"):  # nothing under the screw heads on the outer layers
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("Screw " + h)
        s = pcbnew.LSET(); s.AddLayer(pcbnew.F_Cu); s.AddLayer(pcbnew.B_Cu); z.SetLayerSet(s)
        for fn in (z.SetDoNotAllowCopperPour, z.SetDoNotAllowTracks, z.SetDoNotAllowVias): fn(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ol = z.Outline(); ol.NewOutline()
        for a in range(0, 360, 10):
            ol.Append(at(PLACE[h][0] + 3.25 * math.cos(math.radians(a)), PLACE[h][1] + 3.25 * math.sin(math.radians(a))))
        b.Add(z)
    silk(b, pcbnew, at)
    import routing
    routing.critical(b, pcbnew, at)
    pcbnew.SaveBoard(str(out), b)
    routing.no_vias_in_pads(b, pcbnew)  # only for the router, not saved
    if not pcbnew.ExportSpecctraDSN(b, str(ROOT / ".route.dsn")):
        sys.exit("DSN export failed")
    print("board written:", len(b.GetFootprints()), "parts,", len(b.GetTracks()), "track items")


def finish():
    import pcbnew, routing
    out = ROOT / "WindPCB.kicad_pcb"
    b = pcbnew.LoadBoard(str(out))
    if not pcbnew.ImportSpecctraSES(b, str(ROOT / ".route.ses")):
        sys.exit("SES import failed")
    routing.finish(b, pcbnew, lambda x, y: pcbnew.VECTOR2I_MM(OX + x, OY + y))
    pcbnew.SaveBoard(str(out), b)
    print("routed board written:", len(b.GetTracks()), "track items")


def silk(b, pcbnew, at):
    def text(s, x, y, size=0.9, rot=0, just=0, th=None):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(at(x, y))
        t.SetTextSize(pcbnew.VECTOR2I_MM(size, size)); t.SetTextThickness(pcbnew.FromMM(th or max(0.13, size * 0.15))); t.SetTextAngleDegrees(rot)
        t.SetHorizJustify({-1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 0: pcbnew.GR_TEXT_H_ALIGN_CENTER, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just]); b.Add(t)
    for i, (n, col) in enumerate([("12V", "RED"), ("GND", "BLACK"), ("CAN-H", "WHITE"), ("CAN-L", "BLUE"), ("SHLD", "BARE")]):
        y = PLACE["J1"][1] + 5.08 * i; text(n, 13.5, y, 0.8, 90); text(col, 14.8, y, 0.8, 90)
    for i, (n, col) in enumerate([("GND", "BARE"), ("8V", "RED"), ("SPEED", "YEL"), ("SIN", "GRN"), ("COS", "BLUE")]):
        y = PLACE["J2"][1] - 3.81 * i; text(n, 63.5, y, 0.8, 90); text(col, 62.3, y, 0.8, 90)
    text("NMEA 2000", 9, 46.4, 1.2); text("MASTHEAD", 69, 43.2, 1.0)
    text("N2K WIND", 20.5, 2.6, 1.8); text("v3.0  2026-12", 20.5, 5, 1.0)
    text("RESET", 41.3, 44.2, 0.9, 90); text("BOOT", 41.3, 50.6, 0.9, 90); text("POWER", 57.6, 53.2, 0.8); text("STATUS", 63, 53.2, 0.8)
    text("120R: BENCH ONLY", 21.7, 36.5, 0.8)
    names = dict(TP1="12V", TP2="VIN", TP3="8V", TP4="3V3", TP5="VREF", TP6="GND", TP7="GND", TP8="SIN", TP9="COS", TP10="SPD",
                 TP11="TX", TP12="RX", TP13="U-RX", TP14="U-TX")
    side = {"TP8": (2.6, 0), "TP9": (2.6, 0), "TP12": (2.2, 0), "TP11": (2.2, 0), "TP1": (-2.2, 0), "TP2": (-2.2, 0), "TP3": (1.9, 0), "TP13": (-2.6, 0), "TP14": (-2.6, 0)}
    for r, n in names.items():
        x, y, _ = PLACE[r]; dx, dy = side.get(r, (0, 1.75)); text(n, x + dx, y + dy, 0.8)
    place_refs(b, pcbnew)


def place_refs(b, pcbnew):
    """Put each reference name in free space next to its part; hide the few that do not fit (they stay on the Fab layer)."""
    mm = lambda r: (r.GetLeft() / 1e6, r.GetTop() / 1e6, r.GetRight() / 1e6, r.GetBottom() / 1e6)
    hit = lambda a, c, g=0.12: a[0] < c[2] + g and c[0] < a[2] + g and a[1] < c[3] + g and c[1] < a[3] + g
    body, busy = {}, []
    for f in b.GetFootprints():
        f.Value().SetVisible(False)
        f.BuildCourtyardCaches()
        body[f.GetReference()] = mm(f.GetCourtyard(pcbnew.F_CrtYd).BBox())
        busy += [mm(i.GetBoundingBox()) for i in f.GraphicalItems() if i.GetLayer() == pcbnew.F_SilkS]
    body["U6"] = (body["U6"][0] + 4.5, OY, body["U6"][2] - 4.5, body["U6"][3])
    busy += [mm(d.GetBoundingBox()) for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT"]
    hidden = []
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetArea()):
        ref, r = f.GetReference(), f.Reference()
        r.SetTextSize(pcbnew.VECTOR2I_MM(0.8, 0.8)); r.SetTextThickness(pcbnew.FromMM(0.12)); r.SetKeepUpright(True)
        if ref[:2] == "TP" or ref[0] == "H" or ref in ("SW1", "SW2", "J1", "J2"):
            r.SetVisible(False); continue
        x0, y0, x1, y1 = body[ref]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        L, T = 0.72 * len(ref) + 0.1, 0.95
        cand = []
        for g in (0.1, 0.4, 0.8):
            for s in (0, -0.8, 0.8):
                cand += [(cx + s, y0 - g - T / 2, 0), (cx + s, y1 + g + T / 2, 0), (x0 - g - L / 2, cy + s, 0), (x1 + g + L / 2, cy + s, 0),
                         (x0 - g - T / 2, cy + s, 90), (x1 + g + T / 2, cy + s, 90)]
        if ref in ("U1", "U2", "U3", "U5", "U6", "L1", "C1", "J3"):
            cand.append((cx, cy + (3 if ref == "J3" else 0), 0)) if ref in ("U6", "J3", "U3", "U5", "C1", "L1") else None
        for x, y, rot in cand:
            w, h = (L, T) if rot == 0 else (T, L)
            q = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            inside = (x, y) == (cx, cy) or ref == "J3"
            if q[0] < OX + .4 or q[1] < OY + .4 or q[2] > OX + W - .4 or q[3] > OY + H - .4:
                continue
            if any(hit(q, c, 0) for k, c in body.items() if not (inside and k == ref)) or any(hit(q, c) for c in busy):
                continue
            r.SetTextAngleDegrees(rot); r.SetPosition(pcbnew.VECTOR2I_MM(x, y)); busy.append(q); break
        else:
            r.SetVisible(False); hidden.append(ref)
    print("reference names hidden for lack of room:", " ".join(sorted(hidden)) or "none")


if __name__ == "__main__":
    if "inner" in sys.argv:
        sys.path.insert(0, str(HERE.parent)); inner()
    elif "finish" in sys.argv:
        sys.path.insert(0, str(HERE.parent)); finish()
    else:
        sys.exit(outer())
