"""Tracks, vias and copper areas. Positions are in mm from the board's top left corner.
critical(): the routes whose shape matters, drawn by hand and locked. Freerouting does the rest. finish(): planes and stitching."""
import math

W, H = 74.0, 54.0
P = "/Power/"

# (net, width, layer, points)
ROUTES = [
    # 12 V from the connector: fuse, then surge clamp, then reverse-polarity switch
    ("N2K_12V", 2.0, 1, [(11.2, 16.84), (17.6, 16.74)]),
    ("12V_FUSED", 2.0, 1, [(18.2, 12.46), (18.2, 9.6), (17.7, 9.1)]),
    ("12V_FUSED", 0.8, 1, [(19.4, 12.46), (20.2, 12.46), (21.66, 13.92), (21.66, 14.2)]),
    ("Q1_G", 0.25, 1, [(23.54, 15.15), (26, 15.25)]), ("Q1_G", 0.25, 1, [(23.54, 15.15), (22.72, 16.0), (22.72, 17.4)]),
    ("+12V", 0.8, 1, [(23.54, 13.25), (24.7, 13.25), (26, 11.95)]),
    ("+12V", 1.0, 1, [(26, 11.95), (27.4, 11.95), (28.3, 12.85), (28.3, 21.97), (27.8, 22.47), (26.7, 22.47), (26.7, 23.4), (18.6, 23.4), (17.8, 22.6), (17.8, 21.7)]),
    ("+12V", 0.8, 1, [(26.9, 17.3), (28.3, 17.3)]),
    ("+12V", 0.8, 1, [(17.8, 22.6), (17, 23.4), (15.4, 23.4), (15.4, 24.4)]),
    ("+12V", 0.8, 4, [(15.4, 23.4), (15.4, 24.4), (14.9, 24.9), (14.9, 47.6), (13.2, 49.3), (12.9, 49.3)]), ("+12V", 0.5, 1, [(12.9, 49.3), (14.15, 49.3)]),
    ("+12V", 0.8, 1, [(28.3, 21.97), (28.6, 22.6), (28.6, 23.6)]),
    ("+12V", 0.8, 4, [(28.6, 22.6), (28.6, 24.1), (43, 38.5), (50.5, 38.5), (53.2, 41.2), (53.2, 43)]),
    # buck: input loop, switching node, boost, feedback, output
    ("VIN_BUCK", 0.5, 1, [(16.25, 49.3), (18.53, 49.6)]), ("VIN_BUCK", 0.5, 1, [(16.25, 51.8), (17.4, 51.8), (18.53, 50.4), (18.53, 49.6)]),
    ("VIN_BUCK", 0.5, 1, [(17.4, 51.8), (23.6, 51.9)]),
    ("VIN_BUCK", 0.8, 1, [(18.53, 49.6), (18.53, 47.6), (18.86, 47.2)]), ("VIN_BUCK", 0.6, 1, [(18.86, 47.2), (18.86, 44)]),
    ("GND", 0.6, 1, [(21.14, 44.95), (21.14, 46.6), (20.78, 47.2), (21.47, 48.4), (21.47, 49.6)]),
    ("GND", 0.6, 1, [(21.14, 46.1), (22.4, 46.1)]), ("GND", 0.6, 1, [(20.78, 47.2), (22.4, 47.2)]),
    ("SW", 0.6, 1, [(21.14, 44), (24.8, 44)]), ("SW", 0.4, 1, [(23.17, 40.6), (24.8, 42.2)]),
    ("BST", 0.3, 1, [(21.14, 43.05), (21.14, 41.3), (21.62, 40.6)]),
    ("BUCK_FB", 0.2, 1, [(18.86, 43.05), (17.03, 43.05), (17.03, 41.4), (16.97, 39.8)]),
    ("+3V3", 1.5, 1, [(29.65, 46.4), (28.55, 48.6), (28.55, 51.7)]), ("+3V3", 0.8, 1, [(28.55, 51.7), (31.5, 51.2)]),
    *[("+3V3", 0.8, 1, [(29.65, y), (31.6, y)]) for y in (42.4, 43.6, 44.8, 46)], ("+3V3", 0.8, 1, [(28.55, 49.2), (30.6, 49.2)]),
    # USB
    ("USB_DN_J", 0.2, 1, [(47.75, 46.31), (47.75, 45.2), (46.75, 45.2), (46.75, 46.31)]), ("USB_DN_J", 0.25, 1, [(46.75, 45.2), (46.55, 45), (46.55, 42.74)]),
    ("USB_DP_J", 0.2, 1, [(47.25, 46.31), (47.25, 47.35), (48.25, 47.35), (48.25, 46.31)]), ("USB_DP_J", 0.25, 1, [(48.25, 46.31), (48.25, 45), (48.45, 44.8), (48.45, 42.74)]),
    ("USB_DN_C", 0.25, 1, [(46.55, 40.46), (46.55, 33.6)]), ("USB_DP_C", 0.25, 1, [(48.45, 40.46), (48.4, 38.42)]),
    ("USB_DP", 0.25, 1, [(48.4, 36.78), (48.4, 36.2), (47.5, 35.3), (47.5, 32.6), (46, 31.1), (46, 14.2), (46.95, 13.25), (47.75, 13.25)]),
    ("USB_DN", 0.25, 1, [(48.33, 33.5), (48.33, 32.7), (46.45, 30.82), (46.45, 15.3), (47, 14.75), (47.75, 14.75)]),
    ("CC1", 0.2, 1, [(46.25, 46.31), (46.25, 45.5), (45.75, 44.5), (45.2, 43.9), (43.6, 43.9), (43.3, 44.22)]), ("CC2", 0.2, 1, [(49.25, 46.31), (49.25, 44.6), (49.95, 43.9), (51.4, 43.9), (51.7, 44.22)]),
    ("VBUS", 0.5, 1, [(45.05, 46.31), (45.05, 44.75)]), ("VBUS", 0.5, 1, [(49.95, 46.31), (49.95, 44.75)]), ("VBUS", 0.5, 1, [(47.5, 41.45), (47.5, 40.46)]),
    ("VBUS", 0.5, 1, [(44.6, 40.9), (43.3, 40.42)]), ("VBUS", 0.5, 1, [(12.9, 51.8), (14.15, 51.8)]),
    ("VBUS", 0.6, 4, [(49.95, 44.75), (42, 44.75), (41.3, 45.45), (41.3, 48.3), (38.15, 51.45), (13.2, 51.45), (12.9, 51.8)]), ("VBUS", 0.5, 4, [(49.95, 44.75), (49.5, 44.3), (49.5, 42.9), (48.05, 41.45), (47.5, 41.45)]),
    ("VBUS", 0.5, 4, [(45.05, 44.75), (44.6, 44.3), (44.6, 40.9)]),
    ("GND", 0.4, 1, [(44.25, 46.31), (43.18, 46.8)]), ("GND", 0.4, 1, [(50.75, 46.31), (51.82, 46.8)]),
    ("GND", 0.4, 1, [(47.5, 42.74), (47.5, 43.9)]), ("GND", 0.3, 1, [(62.78, 16.4), (63.45, 15.65)]),
    # CAN
    ("CAN_H", 0.25, 1, [(11.2, 27), (16.6, 27), (17.46, 27.85), (18.0, 27.3), (18.9, 27.3)]), ("CAN_H", 0.25, 4, [(18.9, 27.3), (20.1, 28.5), (20.1, 30.64)]),
    ("CAN_H", 0.25, 1, [(21.72, 30.64), (20.1, 30.64), (19.66, 31.2), (19.66, 32.2)]),
    ("CAN_L", 0.25, 1, [(11.2, 32.08), (13.9, 32.08), (16.23, 29.75), (20.2, 29.75), (20.6, 29.36), (21.72, 29.36)]), ("CAN_L", 0.25, 1, [(13.9, 32.08), (16.62, 34.8), (17.55, 34.8)]),
    ("CAN_TERM", 0.3, 1, [(16.74, 32.2), (16.74, 32.95), (17.4, 33.6), (18.4, 33.6), (18.85, 34.1), (18.85, 34.8)]),
    # 8 V supply
    ("+12V", 0.35, 1, [(53.2, 42.03), (55.05, 42.03)]), ("+12V", 0.35, 1, [(53.2, 43), (54.17, 43.97), (55.05, 43.97), (55.05, 45.3), (56.15, 46.3)]),
    ("+12V", 0.8, 1, [(54.07, 40.2), (54.07, 41.2), (53.4, 42)]),
    ("LDO_NR", 0.2, 1, [(55.05, 42.67), (56.08, 42.67), (56.08, 39.4), (54.67, 38), (54.38, 38)]),
    ("+8V", 0.5, 1, [(61.8, 44.25), (62.9, 43.2), (62.88, 41.9), (62.93, 40.3), (63.9, 39.3), (63.9, 38.2), (63.2, 37.5), (59.9, 37.5), (59.14, 36.7), (59.14, 36.2)]),
    ("+8V", 0.35, 1, [(58.25, 46.3), (59.35, 45.2), (59.35, 43.97), (61.5, 43.97), (61.8, 44.25)]), ("+8V", 0.4, 1, [(61.8, 44.25), (63.2, 44.6), (64, 45.4), (64, 47.2)]),
    ("+8V", 0.4, 1, [(59.14, 36.2), (57.5, 34.5), (56.9, 33.9), (54.4, 33.9), (53.47, 32.97), (53.47, 30)]),
    ("LDO_FB", 0.2, 1, [(59.35, 43.33), (60.6, 43.33), (61.32, 42.61), (61.32, 41.9), (61.28, 38.7)]), ("GND", 0.3, 1, [(59.35, 42.03), (58.4, 42.03), (57.9, 42.3)]),
    ("8V_MAST", 0.8, 1, [(61.26, 36.2), (60.05, 34.6), (60.05, 30.81), (65.8, 30.81)]), ("8V_MAST", 0.6, 1, [(59.38, 32.9), (60.05, 32.9)]),
    # masthead signals: connector, surge clamp, filter, converter
    ("SPEED_IN", 0.25, 1, [(65.8, 27), (60.05, 27), (59.38, 27.67), (59.38, 28.9)]), ("SPEED_IN", 0.25, 1, [(59.38, 28.07), (55.45, 28.07), (55.12, 28.4), (55.12, 30)]),
    ("SPEED_F", 0.2, 1, [(53.47, 28.4), (53.47, 25.2)]), ("SPEED_F", 0.2, 1, [(51.34, 28), (53.07, 28), (53.47, 28.4)]),
    ("SIN_IN", 0.25, 1, [(65.8, 23.19), (60.05, 23.19), (59.38, 23.86), (59.38, 25.1), (61, 25.1)]), ("SIN_IN", 0.25, 4, [(61, 25.1), (62.7, 23.4), (62.7, 9.4), (63.7, 8.4), (64, 8.4)]), ("SIN_IN", 0.25, 1, [(64, 8.4), (62.82, 8.4)]),
    ("COS_IN", 0.25, 1, [(65.8, 19.38), (60.05, 19.38), (60.05, 20.63), (59.38, 21.3)]),
    ("COS_IN", 0.25, 1, [(60.05, 19.38), (60.05, 18.6), (60.9, 17.75), (63.2, 17.75), (64.1, 16.85), (64.1, 14.1), (63.2, 13.2), (62.82, 13.2)]),
    ("SIN_ADC", 0.2, 1, [(61.18, 8.4), (61.18, 11.6)]), ("SIN_ADC", 0.2, 1, [(61.18, 9.12), (58.41, 9.12)]),
    ("COS_ADC", 0.2, 1, [(61.18, 16.4), (61.18, 13.2), (60.2, 13.2), (57.14, 10.14), (57.14, 9.12)]),
    ("VREF", 0.25, 1, [(51.43, 16.9), (52.31, 17.78), (54.6, 17.78), (55.15, 18.33), (55.15, 18.9)]), ("VREF", 0.25, 1, [(55.15, 18.33), (55.38, 18.1), (55.38, 16.9), (56.38, 15.9), (56.6, 15.9), (57.14, 15.36), (57.14, 14.08)]),
    ("3V3_ADC", 0.25, 1, [(55.12, 22.6), (55.07, 21), (56.08, 19.99), (56.08, 18.64), (57.82, 16.9), (58.41, 16.31), (58.41, 14.08)]),
    ("VREF_DIV", 0.2, 1, [(49.78, 16.9), (49.78, 20.1)]),
    ("PWR_LED", 0.2, 1, [(56.78, 49.6), (56.81, 51.6)]), ("LED_A", 0.2, 1, [(62.18, 49.6), (62.21, 51.6)]),
]
# (net, x, y, diameter, drill)
VIAS = [("+12V", x, y, .8, .4) for x, y in [(15.4, 23.4), (15.4, 24.4), (12.9, 49.3), (28.6, 22.6), (28.6, 23.6), (53.2, 42), (53.2, 43)]] + \
       [("+3V3", 31.6, y, .8, .4) for y in (42.4, 43.6, 44.8, 46)] + [("+3V3", 30.6, 49.2, .8, .4)] + \
       [("VBUS", x, y, .6, .3) for x, y in [(45.05, 44.75), (49.95, 44.75), (47.5, 41.45), (44.6, 40.9), (12.9, 51.8)]] + \
       [("GND", 22.4, 46.1, .6, .3), ("GND", 22.4, 47.2, .6, .3), ("GND", 47.5, 43.9, .6, .3), ("GND", 63.45, 15.65, .6, .3)] + \
       [("CAN_H", 18.9, 27.3, .6, .3), ("CAN_H", 20.1, 30.64, .6, .3), ("SIN_IN", 61, 25.1, .6, .3), ("SIN_IN", 64, 8.4, .6, .3)]
# copper areas that widen the power paths on the top layer (net, outline)
AREAS = [
    ("12V_FUSED", [(16.1, 7.9), (19.9, 7.9), (19.9, 11.6), (22.45, 13.3), (22.45, 14.9), (20.7, 14.9), (20.2, 13.4), (16.1, 13.4)]),
    ("VIN_BUCK", [(17.9, 43.68), (19.8, 43.68), (19.8, 50.8), (18.2, 52.3), (15.8, 52.3), (15.8, 48.9), (17.9, 46.4)]),
    ("SW", [(20.6, 43.72), (22.2, 43.72), (24.1, 41.5), (26.05, 41.5), (26.05, 47.3), (24.25, 47.3), (22.2, 44.3), (20.6, 44.3)]),
    ("+3V3", [(28.7, 41.5), (32.2, 41.5), (32.2, 50.4), (31.2, 52.5), (27.9, 52.5), (27.9, 48.3), (28.7, 47.5)]),
    ("+12V", [(53.4, 39.2), (54.75, 39.2), (54.75, 41.7), (55.7, 41.8), (55.7, 42.2), (54, 42.4), (54, 43.6), (55.7, 43.8), (55.7, 44.2), (52.7, 44.2), (52.7, 41.5)]),
]


class Board:
    def __init__(self, b, pcbnew, at):
        self.b, self.k, self.at = b, pcbnew, at
        self.o = at(0, 0)
        self.nets = {str(n).split("/")[-1]: i for n, i in b.GetNetsByName().items()}
        self.L = {1: pcbnew.F_Cu, 2: pcbnew.In1_Cu, 3: pcbnew.In2_Cu, 4: pcbnew.B_Cu}

    def mm(self, v):
        return (v.x - self.o.x) / 1e6, (v.y - self.o.y) / 1e6

    def track(self, net, w, layer, pts, lock=True):
        for p, q in zip(pts, pts[1:]):
            t = self.k.PCB_TRACK(self.b); t.SetStart(self.at(*p)); t.SetEnd(self.at(*q)); t.SetWidth(self.k.FromMM(w)); t.SetLayer(self.L[layer])
            t.SetNet(self.nets[net]); t.SetLocked(lock); self.b.Add(t)

    def via(self, net, x, y, d=0.6, h=0.3, lock=True):
        v = self.k.PCB_VIA(self.b); v.SetPosition(self.at(x, y)); v.SetWidth(self.k.FromMM(d)); v.SetDrill(self.k.FromMM(h)); v.SetNet(self.nets[net]); v.SetLocked(lock); self.b.Add(v)

    def zone(self, net, layer, pts, prio=0, solid=False):
        z = self.k.ZONE(self.b); z.SetLayer(self.L[layer]); z.SetNet(self.nets[net]); z.SetAssignedPriority(prio)
        ol = z.Outline(); ol.NewOutline()
        for p in pts:
            ol.Append(self.at(*p))
        z.SetLocalClearance(self.k.FromMM(0.2)); z.SetMinThickness(self.k.FromMM(0.2)); z.SetIslandRemovalMode(self.k.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetThermalReliefGap(self.k.FromMM(0.25)); z.SetThermalReliefSpokeWidth(self.k.FromMM(0.4))
        z.SetPadConnection(self.k.ZONE_CONNECTION_FULL if solid else self.k.ZONE_CONNECTION_THERMAL)
        self.b.Add(z)

    def scan(self):
        """obstacles: pads as rectangles, tracks and vias as thick segments, holes"""
        F, B = self.k.F_Cu, self.k.B_Cu
        self.pads, self.segs, self.holes = [], [], []
        for f in self.b.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox(); a, c = self.mm(bb.GetOrigin()), self.mm(bb.GetEnd())
                self.pads.append((a[0], a[1], c[0], c[1], p.GetNetname(), p.IsOnLayer(F), p.IsOnLayer(B)))
                if p.GetDrillSize().x:
                    self.holes.append((*self.mm(p.GetPosition()), max(p.GetDrillSize().x, p.GetDrillSize().y) / 2e6))
        for t in self.b.GetTracks():
            via = t.GetClass() == "PCB_VIA"
            self.segs.append((self.mm(t.GetStart()), self.mm(t.GetEnd()), t.GetWidth(F) / 2e6 if via else t.GetWidth() / 2e6, t.GetNetname(), via or t.GetLayer() == F, via or t.GetLayer() == B, via or t.GetLayer() == self.k.In2_Cu))
            if via:
                self.holes.append((*self.mm(t.GetPosition()), t.GetDrill() / 2e6))

    def free_via(self, x, y, net, r=0.3, gap=0.2):
        if not (0.8 + r / 2 < x < W - 0.8 - r / 2 and 0.8 + r / 2 < y < H - 0.8 - r / 2) or (14.5 < x < 63.5 and y < 6.4 + r):
            return False
        for a0, b0, a1, b1, n, *_ in self.pads:
            d = math.hypot(max(a0 - x, 0, x - a1), max(b0 - y, 0, y - b1))
            if d < r + (0.05 if n == net else gap):  # never drill into a pad: solder would run down the hole
                return False
        for p, q, w, n, *_ in self.segs:
            if n != net and seg(x, y, p, q) < r + w + gap:
                return False
        return all(math.dist((x, y), h[:2]) >= h[2] + 0.15 + 0.3 for h in self.holes)

    def free_stub(self, p, q, w, net, gap=0.2):
        n = max(2, int(math.dist(p, q) / 0.1))
        for i in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
            for a0, b0, a1, b1, m, top, _ in self.pads:
                if top and m != net and math.hypot(max(a0 - x, 0, x - a1), max(b0 - y, 0, y - b1)) < w / 2 + gap:
                    return False
            for s, e, sw, m, top, *_ in self.segs:
                if top and m != net and seg(x, y, s, e) < w / 2 + sw + gap:
                    return False
        return True


def seg(x, y, p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]; l = dx * dx + dy * dy
    t = 0 if l == 0 else max(0, min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / l))
    return math.hypot(x - p[0] - t * dx, y - p[1] - t * dy)


def fanout(B):
    """Give every ground and 3.3 V pad its own short track and via down to the planes."""
    B.scan(); failed = []
    for f in sorted(B.b.GetFootprints(), key=lambda f: f.GetReference()):
        done = set()
        for p in f.Pads():
            net = p.GetNetname()
            if net not in ("GND", "+3V3") or p.GetDrillSize().x or f.GetReference() in ("L1",) or (f.GetReference(), p.GetNumber()) in (("U2", "9"), ("U6", "19"), ("U2", "4")):
                continue
            c = B.mm(p.GetPosition())
            if c in done or not p.IsOnLayer(B.k.F_Cu):
                continue
            done.add(c); bb = p.GetBoundingBox(); hw, hh = bb.GetWidth() / 2e6, bb.GetHeight() / 2e6
            w = min(0.5, 2 * hw, 2 * hh)
            best = None
            for k in range(0, 14):
                for a in range(0, 360, 15):
                    dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
                    edge = min(hw / abs(dx) if abs(dx) > 1e-6 else 99, hh / abs(dy) if abs(dy) > 1e-6 else 99)
                    r = edge + 0.38 + k * 0.15; v = (round(c[0] + dx * r, 3), round(c[1] + dy * r, 3))
                    if B.free_via(*v, net) and B.free_stub(c, v, w, net) and (best is None or r < best[0]):
                        best = (r, v)
            if not best:
                failed.append(f"{f.GetReference()}.{p.GetNumber()}"); continue
            v = best[1]; B.track(net, round(w, 2), 1, [c, v]); B.via(net, *v)
            B.segs.append((c, v, w / 2, net, True, False, False)); B.segs.append((v, v, 0.3, net, True, True, True)); B.holes.append((*v, 0.15))
    print("pads without their own via:", " ".join(failed) or "none")


FULL = [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]


def critical(b, pcbnew, at):
    B = Board(b, pcbnew, at)
    for r in ROUTES:
        B.track(*r)
    for v in VIAS:
        B.via(*v)
    fanout(B)
    B.zone("GND", 2, FULL); B.zone("+3V3", 3, FULL)
    b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)


def no_vias_in_pads(b, pcbnew):
    """the router would happily drill into soldering pads, where the solder then drains away"""
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetDrillSize().x:
                continue
            z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetLayer(pcbnew.F_Cu); z.SetZoneName("pad")
            z.SetDoNotAllowVias(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            bb = p.GetBoundingBox(); ol = z.Outline(); ol.NewOutline()
            for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())):
                ol.Append(pcbnew.VECTOR2I(x, y))
            b.Add(z)


def finish(b, pcbnew, at):
    B = Board(b, pcbnew, at)
    for n, pts in AREAS:
        B.zone(n, 1, pts, 5, True)
    B.zone("GND", 1, FULL); B.zone("GND", 4, FULL)
    stitch(B)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


def stitch(B):
    B.scan(); n = 0
    def put(x, y):
        nonlocal n
        if not B.free_via(x, y, "GND", gap=0.25):
            return False
        B.via("GND", x, y); B.segs.append(((x, y), (x, y), 0.3, "GND", True, True, True)); B.holes.append((x, y, 0.15)); n += 1
        return True
    # along the edges
    e = 1.3; ring = []
    for a, c in zip([(e, e), (W - e, e), (W - e, H - e), (e, H - e)], [(W - e, e), (W - e, H - e), (e, H - e), (e, e)]):
        L = math.dist(a, c); k = int(L / 0.25)
        ring += [(a[0] + (c[0] - a[0]) * i / k, a[1] + (c[1] - a[1]) * i / k) for i in range(k)]
    last = None
    for x, y in ring:
        if any(math.dist((x, y), h) < 3.6 for h in ((4, 4), (70, 4), (4, 50), (70, 50))):
            continue
        if last is None or math.dist(last, (x, y)) >= 6:
            if put(x, y):
                last = (x, y)
    # and through the rest of the board, where there is room
    for i in range(int(W / 6)):
        for j in range(int(H / 6)):
            for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1)):
                x, y = 4 + i * 6 + dx, 4 + j * 6 + dy
                if any(math.dist((x, y), h) < 3.6 for h in ((4, 4), (70, 4), (4, 50), (70, 50))) or (22 < x < 27 and 40 < y < 48):
                    continue
                if min((math.dist((x, y), v[0]) for v in B.segs if v[0] == v[1] and v[3] == "GND"), default=9) > 2.5 and put(x, y):
                    break
    print("stitching vias:", n)
