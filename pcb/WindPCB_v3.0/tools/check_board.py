#!/usr/bin/env python3
"""Check placement and routing rules that KiCad's own design rule check does not know about.
Run with: tools/kicad.sh py $PWD/tools/check_board.py [placed|routed]"""
import math, pathlib, sys
import pcbnew

ROOT = pathlib.Path(__file__).resolve().parent.parent
MM = 1e6
# connector pin -> the name printed beside it
LABEL = {("J1", 1): "12V", ("J1", 2): "GND", ("J1", 3): "CAN-H", ("J1", 4): "CAN-L", ("J1", 5): "SHLD",
         ("J4", 1): "GND", ("J5", 1): "8V", ("J6", 1): "SPEED", ("J7", 1): "SIN", ("J8", 1): "COS"}
NET_OF = {"12V": "N2K_12V", "GND": "GND", "CAN-H": "CAN_H", "CAN-L": "CAN_L", "8V": "8V_MAST",
          "SPEED": "SPEED_IN", "SIN": "SIN_IN", "COS": "COS_IN"}
bad = []


def need(ok, what):
    if not ok:
        bad.append(what)


def xy(v):
    return v.x / MM, v.y / MM


def main(stage):
    f = ROOT / "WindPCB.kicad_pcb"
    if not f.exists():
        sys.exit("FAIL: WindPCB.kicad_pcb does not exist")
    b = pcbnew.LoadBoard(str(f))
    fp = {x.GetReference(): x for x in b.GetFootprints()}
    short = lambda n: n.split("/")[-1]

    def pad(ref, num):
        return next(p for p in fp[ref].Pads() if p.GetNumber() == str(num))

    def gap(a, c):
        return math.dist(xy(a.GetPosition()), xy(c.GetPosition()))

    def near(ref, other, lim):
        """closest pad of ref to closest pad of other"""
        d = min(gap(p, q) for p in fp[ref].Pads() for q in fp[other].Pads())
        need(d <= lim, f"{ref} is {d:.1f} mm from {other}, limit {lim}")

    box = b.GetBoardEdgesBoundingBox()
    x0, y0, x1, y1 = box.GetLeft() / MM, box.GetTop() / MM, box.GetRight() / MM, box.GetBottom() / MM
    need(b.GetCopperLayerCount() == 4, "not 4 layers")
    need(x1 - x0 <= 75.2 and y1 - y0 <= 55.2, f"outline {x1-x0:.1f} x {y1-y0:.1f} mm")
    holes = [p for x in fp.values() for p in x.Pads() if x.GetReference().startswith("H") and abs(p.GetDrillSize().x / MM - 3.2) < .01]
    need(len(holes) == 4, f"{len(holes)} mounting holes")
    need(not [r for r, x in fp.items() if x.IsFlipped()], "parts on the bottom")

    # Printed label beside each wire must be the one for the net on that pin
    texts = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS]
    labels = [t for t in texts if t.GetText() in LABEL.values()]
    need(not [r for r, _ in LABEL if r not in fp], f"connectors missing: {sorted({r for r, _ in LABEL if r not in fp})}")
    for (ref, i), want in LABEL.items():
        if ref not in fp: continue
        p = pad(ref, i); got = min(labels, key=lambda t: gap(p, t)).GetText() if labels else None
        need(got == want, f"label_matches_net: {ref}.{i} is labelled {got}, want {want}")
        net = short(p.GetNetname())
        need(net == NET_OF[want] if want != "SHLD" else p.GetNetname().startswith("unconnected"), f"{ref}.{i} carries {net}")

    # Masthead tabs (Keystone 1267): room for a push-on sleeve, and the 4.0 mm shoulder rests on its own pad, not on ground copper
    tabs = [r for r in ("J4", "J5", "J6", "J7", "J8") if r in fp]
    for r, q in zip(tabs, tabs[1:]):
        need(gap(pad(r, 1), pad(q, 1)) >= 5, f"{r} and {q} are {gap(pad(r, 1), pad(q, 1)):.1f} mm apart, sleeves need 5")
    for r in tabs:
        p = pad(r, 1); bb = p.GetBoundingBox()
        need(abs(p.GetDrillSize().x / MM - 1.2) < .01 and bb.GetWidth() / MM >= 4.2, f"{r} hole or pad does not fit a 1267")

    # Antenna: at the top edge, nothing metal in its strip for 15 mm each side
    u6 = fp["U6"]
    cx, cy = xy(u6.GetPosition())
    top, bottom = cy + ANT[0], cy + ANT[1]
    need(abs(top - y0) < 0.3 and u6.GetOrientationDegrees() == 0, f"antenna end is {top-y0:.2f} mm from the top edge")
    left, right = cx - 9 - 15, cx + 9 + 15
    inside = lambda x, y, m=0.0: left - m < x < right + m and y0 - 1 < y < bottom + m
    for r, x in fp.items():
        for p in x.Pads():
            px, py = xy(p.GetPosition())
            need(not inside(px, py, 0.2), f"{r} pad in the antenna strip")
    for t in b.GetTracks():
        need(not any(inside(*xy(q)) for q in (t.GetStart(), t.GetEnd())), f"track of {t.GetNetname()} in the antenna strip")
    rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowCopperPour() and z.GetDoNotAllowTracks()]
    need(any(z.Outline().Contains(pcbnew.VECTOR2I_MM(x, y0 + 3)) for z in rules for x in [left + 1]) and
         any(z.Outline().Contains(pcbnew.VECTOR2I_MM(right - 1, y0 + 3)) for z in rules), "antenna strip has no rule area")

    d = gap(pad("C4", 1), pad("U1", 3)); need(d < 3, f"C4 is {d:.1f} mm from U1 VIN")
    near("D1", "J1", 15); near("F1", "J1", 15); near("D11", "J1", 10); near("U7", "J3", 8)
    for r, j in (("D7", "J5"), ("D8", "J6"), ("D9", "J7"), ("D10", "J8")):
        if j in fp: near(r, j, 10)
    for c, u, pin in (("C20", "U3", 14), ("C22", "U3", 13), ("C24", "U4", 5), ("C26", "U5", 3), ("C28", "U5", 5), ("C30", "U6", 1), ("C32", "U7", 5)):
        d = min(gap(p, pad(u, pin)) for p in fp[c].Pads()); need(d <= 4, f"{c} is {d:.1f} mm from {u}.{pin}")
    d = gap(fp["L1"], fp["U3"]); need(d >= 20, f"L1 is {d:.1f} mm from the ADC")

    if stage == "routed":
        routed(b, fp, short, (x0, y0, x1, y1))
    print("\n".join(bad)); print(f"{'FAIL' if bad else 'OK'} {len(bad)} problems ({stage}, {len(fp)} parts, {x1-x0:.1f} x {y1-y0:.1f} mm)")
    return bool(bad)


ANT = (-13.1, -6.9)  # module top edge and end of its antenna, from the footprint origin


def routed(b, fp, short, edge):
    F, L2, L3, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
    tracks = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA"]
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    zones = [z for z in b.Zones() if not z.GetIsRuleArea()]

    def filled(layer, net):
        """(number of pieces, mm2) of the filled copper of one net on one layer"""
        ps = [z.GetFilledPolysList(layer) for z in zones if z.IsOnLayer(layer) and short(z.GetNetname()) == net]
        return sum(p.OutlineCount() for p in ps), sum(p.Area() for p in ps) / MM ** 2

    # Layer 2 is one unbroken ground plane
    need(not [t for t in tracks if t.IsOnLayer(L2)], "tracks on layer 2")
    need(not [z for z in zones if z.IsOnLayer(L2) and z.GetNetname() != "GND"], "layer 2 carries something other than GND")
    n, area = filled(L2, "GND"); need(n == 1 and area > 2800, f"layer 2 ground: {n} pieces, {area:.0f} mm2")
    n, area = filled(L3, "+3V3"); need(n == 1 and area > 2500, f"layer 3 supply: {n} pieces, {area:.0f} mm2")
    for l in (F, B):
        need(filled(l, "GND")[1] > 800, f"no ground fill on {b.GetLayerName(l)}")

    # Switching node: top layer only, small
    sw = [t for t in b.GetTracks() if short(t.GetNetname()) == "SW"]
    need(not [t for t in sw if t.GetClass() == "PCB_VIA" or not t.IsOnLayer(F)], "SW leaves the top layer")
    area = sum(t.GetLength() * t.GetWidth() for t in sw if t.GetClass() != "PCB_VIA") / MM ** 2 + filled(F, "SW")[1]
    need(0 < area < 60 and not any(filled(l, "SW")[0] for l in (L2, L3, B)), f"SW copper {area:.0f} mm2")

    # Pairs: same length, side by side
    def pair(name, x, y, limit, apart):
        m = [[t for t in tracks if short(t.GetNetname()) in s] for s in (x, y)]
        ln = [sum(t.GetLength() for t in k) / MM for k in m]
        need(all(ln) and abs(ln[0] - ln[1]) <= 2 and max(ln) < limit, f"{name} lengths {ln[0]:.1f} / {ln[1]:.1f} mm")
        pts = [[xy(q) for t in k for q in (t.GetStart(), t.GetEnd(), t.GetCenter())] for k in m]
        far = max((min(math.dist(p, q) for q in pts[1 - i]) for i in (0, 1) for p in pts[i]), default=99)
        need(far <= apart, f"{name} pair is {far:.1f} mm apart somewhere")
    pair("USB", {"USB_DP_J", "USB_DP_C", "USB_DP"}, {"USB_DN_J", "USB_DN_C", "USB_DN"}, 40, 3)
    pair("CAN", {"CAN_H"}, {"CAN_L"}, 40, 6)

    # Ground vias along the edges, at most 10 mm apart (the antenna strip stays empty)
    x0, y0, x1, y1 = edge
    g = [xy(v.GetPosition()) for v in vias if v.GetNetname() == "GND"]
    w, h = x1 - x0, y1 - y0
    ring = []
    for x, y in g:
        d = {"t": y - y0, "r": x1 - x, "b": y1 - y, "l": x - x0}; s = min(d, key=d.get)
        if d[s] <= 3:
            ring.append(({"t": x - x0, "r": w + y - y0, "b": w + h + x1 - x, "l": 2 * w + h + y1 - y}[s], x, y))
    ring.sort()
    cx = fp["U6"].GetPosition().x / MM
    for p, q in zip(ring, ring[1:] + ring[:1]):
        over = p[1] < cx < q[1] and min(p[2], q[2]) - y0 < 8
        need(over or math.dist(p[1:], q[1:]) <= 10, f"no ground via between ({p[1]-x0:.0f},{p[2]-y0:.0f}) and ({q[1]-x0:.0f},{q[2]-y0:.0f}) on the edge")
    need(len(ring) >= 15, f"only {len(ring)} ground vias along the edges")

    # Heat: vias under the two parts with a metal belly
    for ref in ("U2", "U6"):
        big = max((p for p in fp[ref].Pads() if p.GetNetname() == "GND"), key=lambda p: p.GetBoundingBox().GetArea()).GetBoundingBox()
        n = len([p for p in fp[ref].Pads() if p.GetNetname() == "GND" and p.GetDrillSize().x and big.Contains(p.GetPosition())]) + \
            len([v for v in vias if v.GetNetname() == "GND" and big.Contains(v.GetPosition())])
        need(n >= 4, f"{n} vias under {ref}")

    # No via drilled into a soldering pad: the solder would run down the hole
    for f in fp.values():
        for p in f.Pads():
            if p.GetDrillSize().x or (f.GetReference(), p.GetNumber()) in (("U2", "9"), ("U6", "19")):
                continue
            bb = p.GetBoundingBox()
            for v in vias:
                x, y = xy(v.GetPosition()); r = v.GetDrill() / MM / 2
                dx = max(bb.GetLeft() / MM - x, 0, x - bb.GetRight() / MM); dy = max(bb.GetTop() / MM - y, 0, y - bb.GetBottom() / MM)
                need(math.hypot(dx, dy) >= r, f"via in pad {f.GetReference()}.{p.GetNumber()}")

    # Screw heads (M3, 6 mm) must not sit on copper
    for r in ("H1", "H2", "H3", "H4"):
        c = fp[r].GetPosition()
        for l in (F, B):
            hit = [a for a in range(0, 360, 10) for z in zones if z.IsOnLayer(l) and
                   z.GetFilledPolysList(l).Contains(pcbnew.VECTOR2I(int(c.x + 3e6 * math.cos(math.radians(a))), int(c.y + 3e6 * math.sin(math.radians(a)))))]
            need(not hit, f"copper under the screw head at {r} on {b.GetLayerName(l)}")

    # The supply path is wide enough for the fuse current
    for t in tracks:
        if short(t.GetNetname()) in ("N2K_12V", "12V_FUSED"):
            need(t.GetWidth() / MM >= 0.8, f"{short(t.GetNetname())} track only {t.GetWidth()/MM} mm wide")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "routed"))
