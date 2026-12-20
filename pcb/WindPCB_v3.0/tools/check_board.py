#!/usr/bin/env python3
"""Check placement and routing rules that KiCad's own design rule check does not know about.
Run with: tools/kicad.sh py $PWD/tools/check_board.py [placed|routed]"""
import math, pathlib, sys
import pcbnew

ROOT = pathlib.Path(__file__).resolve().parent.parent
MM = 1e6
J1 = ["12V", "GND", "CAN-H", "CAN-L", "SHLD"]
J2 = ["GND", "8V", "SPEED", "SIN", "COS"]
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
    for ref, names in (("J1", J1), ("J2", J2)):
        for i, want in enumerate(names, 1):
            p = pad(ref, i)
            labels = [t for t in texts if t.GetText() in set(J1 + J2)]
            got = min(labels, key=lambda t: gap(p, t)).GetText() if labels else None
            need(got == want, f"label_matches_net: {ref}.{i} is labelled {got}, want {want}")
            net = short(p.GetNetname())
            need(net == NET_OF[want] if want != "SHLD" else p.GetNetname().startswith("unconnected"), f"{ref}.{i} carries {net}")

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
    for r in "D7 D8 D9 D10".split():
        near(r, "J2", 10)
    for c, u, pin in (("C20", "U3", 14), ("C22", "U3", 13), ("C24", "U4", 5), ("C26", "U5", 3), ("C28", "U5", 5), ("C30", "U6", 1)):
        d = min(gap(p, pad(u, pin)) for p in fp[c].Pads()); need(d <= 4, f"{c} is {d:.1f} mm from {u}.{pin}")
    d = gap(fp["L1"], fp["U3"]); need(d >= 20, f"L1 is {d:.1f} mm from the ADC")

    if stage == "routed":
        routed(b, fp, short, (x0, y0, x1, y1))
    print("\n".join(bad)); print(f"{'FAIL' if bad else 'OK'} {len(bad)} problems ({stage}, {len(fp)} parts, {x1-x0:.1f} x {y1-y0:.1f} mm)")
    return bool(bad)


ANT = (-13.1, -6.9)  # module top edge and end of its antenna, from the footprint origin


def routed(b, fp, short, edge):
    need(False, "routing checks are written in Task 5")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "routed"))
