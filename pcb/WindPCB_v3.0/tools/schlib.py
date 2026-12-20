"""Minimal KiCad 9 schematic writer: place symbols by a pin, join points with wires."""
import pathlib, re, uuid

STOCK = pathlib.Path("/snap/kicad/current/usr/share/kicad/symbols")
ROOT = pathlib.Path(__file__).resolve().parent.parent
G = 2.54
NS = uuid.UUID("6a1f0c52-0f5e-4a44-9c1b-7d1f5a0e3000")
uid = lambda *k: str(uuid.uuid5(NS, "/".join(map(str, k))))
r2 = lambda v: round(v, 4)


class Q(str):
    """quoted string"""


def parse(t):
    root, st = [], []
    st.append(root)
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', t):
        if m[2] == "(":
            n = []; st[-1].append(n); st.append(n)
        elif m[2] == ")":
            st.pop()
        else:
            st[-1].append(Q(m[1]) if m[1] is not None else m[3])
    return root[0]


def dump(n, ind=0):
    if isinstance(n, Q):
        return f'"{n}"'
    if not isinstance(n, list):
        return str(n)
    if all(not isinstance(x, list) for x in n):
        return "(" + " ".join(dump(x) for x in n) + ")"
    s = "("
    for i, x in enumerate(n):
        s += ("\n" + "\t" * (ind + 1) if isinstance(x, list) else (" " if i else "")) + dump(x, ind + 1)
    return s + "\n" + "\t" * ind + ")"


def key(n, k):
    return next((x for x in n if isinstance(x, list) and x and x[0] == k), None)


_libs = {}


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib not in _libs:
        p = ROOT / "libs/windpcb.kicad_sym" if lib == "windpcb" else STOCK / f"{lib}.kicad_sym"
        _libs[lib] = {s[1]: s for s in parse(p.read_text()) if isinstance(s, list) and s[0] == "symbol"}
    s = _libs[lib][name]
    ext = key(s, "extends")
    if ext:  # flatten: the parent's drawing with the child's properties
        base = _libs[lib][ext[1]]
        props = {p[1]: p for p in s if isinstance(p, list) and p[0] == "property"}
        out = []
        for x in base:
            if isinstance(x, list) and x[0] == "property":
                out.append(props.pop(x[1], x))
            elif isinstance(x, list) and x[0] == "symbol":
                out += list(props.values()); props = {}
                out.append([x[0], Q(x[1].replace(ext[1], name))] + x[2:])
            else:
                out.append(x)
        s = out
    return ["symbol", Q(lib_id)] + s[2:]


def lib_pins(sym):
    pins = {}
    for u in sym:
        if isinstance(u, list) and u[0] == "symbol":
            for p in u:
                if isinstance(p, list) and p[0] == "pin":
                    a = key(p, "at")
                    pins[str(key(p, "number")[1])] = (float(a[1]), float(a[2]))
    return pins


class Part:
    def __init__(s, x, y, rot, mirror, pins):
        s.x, s.y, s.rot, s.mirror, s.pins = x, y, rot, mirror, pins

    def off(s, n):
        px, py = s.pins[str(n)]
        if s.mirror == "y":
            px = -px
        for _ in range(s.rot // 90):
            px, py = -py, px
        return px, -py

    def p(s, n):
        dx, dy = s.off(n)
        return r2(s.x + dx), r2(s.y + dy)


class Sheet:
    def __init__(s, file, title, paper, root_uuid, sheet_uuid, page, parts):
        s.file, s.title, s.paper, s.page, s.parts = file, title, paper, page, parts
        s.uuid = sheet_uuid or root_uuid
        s.path = f"/{root_uuid}/{sheet_uuid}" if sheet_uuid else f"/{root_uuid}"
        s.own = root_uuid if not sheet_uuid else uid("file", file)
        s.libs, s.items, s.segs, s.pts, s.n = {}, [], [], [], 0

    def id(s, *k):
        s.n += 1
        return Q(uid(s.file, s.n, *k))

    def _place(s, lib_id, at, rot, mirror, anchor):
        if lib_id not in s.libs:
            s.libs[lib_id] = lib_symbol(lib_id)
        part = Part(0, 0, rot, mirror, lib_pins(s.libs[lib_id]))
        x, y = at[0] * G, at[1] * G
        if anchor is not None:
            dx, dy = part.off(anchor)
            x, y = x - dx, y - dy
        part.x, part.y = r2(x), r2(y)
        return part

    def _emit(s, lib_id, part, ref, value, props, txt, bom=True, board=True, dnp=False):
        n = ["symbol", ["lib_id", Q(lib_id)], ["at", part.x, part.y, part.rot]]
        if part.mirror:
            n.append(["mirror", part.mirror])
        yn = lambda b: "yes" if b else "no"
        n += [["unit", 1], ["exclude_from_sim", "no"], ["in_bom", yn(bom)], ["on_board", yn(board)], ["dnp", yn(dnp)],
              ["uuid", s.id(ref)]]
        fang = 90 if part.rot in (90, 270) else 0
        for name, val, (dx, dy, just), hide in props_layout(ref, value, props, txt):
            eff = ["effects", ["font", ["size", 1.27, 1.27]]]
            if just:
                eff.append(["justify", just])
            if hide:
                eff.append(["hide", "yes"])
            n.append(["property", Q(name), Q(val), ["at", r2(part.x + dx), r2(part.y + dy), fang], eff])
        for p in part.pins:
            n.append(["pin", Q(p), ["uuid", s.id(ref, p)]])
        n.append(["instances", ["project", Q("WindPCB"), ["path", Q(s.path), ["reference", Q(ref)], ["unit", 1]]]])
        s.items.append(n)

    def sym(s, ref, lib_id, at, rot=0, anchor=None, mirror=None, txt=None, bom=True):
        part = s._place(lib_id, at, rot, mirror, anchor)
        d = s.parts[ref]
        if txt is None:
            v = part.rot in ((0, 180) if lib_id.split(":")[1] in VERT else (90, 270))
            flip = part.rot in (90, 180)
            txt = ((2.3, -1.27, "right" if flip else "left"), (2.3, 1.27, "right" if flip else "left")) if v else \
                  ((0, -2.8, None), (0, 2.8, None))
        s._emit(lib_id, part, ref, d["value"], d, txt, bom=bom, dnp=d.get("dnp", False))
        s.pts += [part.p(n) for n in part.pins]
        return part

    def pwr(s, name, at, rot=0):
        part = s._place(f"power:{name}", at, rot, None, "1")
        s.n += 1
        up = name != "GND"
        off = {0: (0, -3.6 if up else 3.9, None), 90: (3.2, 0, "left"), 180: (0, 3.6, None), 270: (-3.2, 0, None)}[rot]
        ref = f"#FLG{s.page}{s.n:03d}" if name == "PWR_FLAG" else f"#PWR{s.page}{s.n:03d}"
        s._emit(f"power:{name}", part, ref, name, {"hide_value": name in ("GND", "PWR_FLAG")}, ((0, 0, None), off))
        s.pts.append((part.x, part.y))

    def w(s, *pts):
        q = [(r2(x * G), r2(y * G)) for x, y in pts]
        for a, b in zip(q, q[1:]):
            assert a[0] == b[0] or a[1] == b[1], (s.file, a, b)
            if a != b:
                s.segs.append((a, b))

    def lab(s, name, at, rot=0):
        p = (r2(at[0] * G), r2(at[1] * G)); s.pts.append(p)
        s.items.append(["label", Q(name), ["at", *p, rot], ["effects", ["font", ["size", 1.27, 1.27]],
                        ["justify", "right" if rot == 180 else "left", "bottom"]], ["uuid", s.id(name)]])

    def glab(s, name, at, rot=0, shape="bidirectional"):
        p = (r2(at[0] * G), r2(at[1] * G)); s.pts.append(p)
        s.items.append(["global_label", Q(name), ["shape", shape], ["at", *p, rot],
                        ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "right" if rot == 180 else "left"]],
                        ["uuid", s.id(name)],
                        ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", *p, 0],
                         ["effects", ["font", ["size", 1.27, 1.27]], ["hide", "yes"]]]])

    def nc(s, part, pin):
        s.items.append(["no_connect", ["at", *part.p(pin)], ["uuid", s.id("nc", pin)]])

    def text(s, t, at, size=1.27, bold=False):
        f = ["font", ["size", size, size]] + ([["bold", "yes"]] if bold else [])
        s.items.append(["text", Q(t.replace("\n", "\\n")), ["exclude_from_sim", "no"], ["at", r2(at[0] * G), r2(at[1] * G), 0],
                        ["effects", f, ["justify", "left", "top"]], ["uuid", s.id("t")]])

    def box(s, name, file, at, size, sheet_uuid, page, root):
        x, y = at[0] * G, at[1] * G
        s.items.append(["sheet", ["at", x, y], ["size", size[0] * G, size[1] * G], ["exclude_from_sim", "no"], ["in_bom", "yes"],
                        ["on_board", "yes"], ["dnp", "no"], ["stroke", ["width", 0.1524], ["type", "solid"]],
                        ["fill", ["color", 255, 250, 225, 1.0]], ["uuid", Q(sheet_uuid)],
                        ["property", Q("Sheetname"), Q(name), ["at", x, r2(y - 0.7), 0],
                         ["effects", ["font", ["size", 1.8, 1.8]], ["justify", "left", "bottom"]]],
                        ["property", Q("Sheetfile"), Q(file), ["at", x, r2(y + size[1] * G + 0.6), 0],
                         ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "top"]]],
                        ["instances", ["project", Q("WindPCB"), ["path", Q(f"/{root}"), ["page", Q(str(page))]]]]])

    def save(s):
        ends = {p for a in s.segs for p in a}
        nodes = ends | set(s.pts)
        out = set()
        for a, b in s.segs:  # split wires wherever something lands on them
            inside = [p for p in nodes if p != a and p != b and
                      ((a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or
                       (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])))]
            chain = [a] + sorted(inside, key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1])) + [b]
            out |= {tuple(sorted(e)) for e in zip(chain, chain[1:])}
        deg = {}
        for e in out:
            for p in e:
                deg[p] = deg.get(p, 0) + 1
        for p in s.pts:
            if p in deg:
                deg[p] += 1
        wires = [["wire", ["pts", ["xy", *a], ["xy", *b]], ["stroke", ["width", 0], ["type", "default"]], ["uuid", s.id("w")]]
                 for a, b in sorted(out)]
        js = [["junction", ["at", *p], ["diameter", 0], ["color", 0, 0, 0, 0], ["uuid", s.id("j")]]
              for p, d in sorted(deg.items()) if d >= 3]
        t = ["kicad_sch", ["version", 20250114], ["generator", Q("windpcb")], ["generator_version", Q("9.0")],
             ["uuid", Q(s.own)], ["paper", Q(s.paper)],
             ["title_block", ["title", Q(s.title)], ["date", Q("2026-12-20")], ["rev", Q("3.0")], ["company", Q("N2K Wind")]],
             ["lib_symbols"] + list(s.libs.values())] + js + wires + s.items
        if s.page == 1:
            t.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        t.append(["embedded_fonts", "no"])
        (ROOT / s.file).write_text(dump(t) + "\n")


VERT = {"R", "C", "C_Polarized", "L", "Polyfuse", "FerriteBead"}


def props_layout(ref, value, d, txt):
    yield "Reference", ref, txt[0], ref.startswith("#")
    yield "Value", value, txt[1], d.get("hide_value", False)
    for k in ("Footprint", "Datasheet", "Description", "LCSC", "MPN"):
        if k in ("LCSC", "MPN") and not d.get(k):
            continue
        yield k, d.get(k, ""), (0, 0, None), True
