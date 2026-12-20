#!/usr/bin/env python3
"""Check that every part to be assembled can be ordered from JLCPCB."""
import concurrent.futures as cf, json, re, sys, time, urllib.request
from check_nets import netlist

HAND = ("J1", "J4", "J5", "J6", "J7", "J8")  # soldered by hand, still need an order number
NOT_PARTS = re.compile(r"^(TP|H|JP)\d+$")
NODES_12V = "C1 C2 C3 C4 C9".split()  # the surge clamp lets these see 29 V
MIN_STOCK = 100
URL = "https://cart.jlcpcb.com/shoppingCart/smtGood/getComponentDetail?componentCode="


def lookup(code):
    for wait in (0, 2, 5):
        time.sleep(wait)
        try:
            q = urllib.request.Request(URL + code, headers={"User-Agent": "Mozilla/5.0"})
            return json.load(urllib.request.urlopen(q, timeout=15)).get("data") or {}
        except Exception:
            pass
    return None


def main():
    comps, _ = netlist()
    bad, by_code = [], {}
    for r, c in sorted(comps.items()):
        if NOT_PARTS.match(r) or c["dnp"]:
            continue
        code = c["fields"].get("LCSC", "")
        if not re.fullmatch(r"C\d+", code):
            bad.append(f"{r}: no LCSC number")
        elif not c["fields"].get("MPN"):
            bad.append(f"{r}: no MPN")
        else:
            by_code.setdefault(code, []).append(r)
    with cf.ThreadPoolExecutor(5) as ex:
        info = dict(zip(by_code, ex.map(lookup, by_code)))
    extended = 0
    for code, refs in sorted(by_code.items(), key=lambda x: x[1]):
        d, names = info[code], " ".join(refs)
        if d is None:
            bad.append(f"{names}: lookup of {code} failed"); continue
        model, stock, text = d.get("componentModelEn") or "", d.get("stockCount") or 0, d.get("describe") or ""
        basic, hand = d.get("componentLibraryType") == "base", refs[0] in HAND
        extended += not basic and not hand
        print(f"{code:>10} {'basic' if basic else 'hand' if hand else 'EXT':5} stock {stock:>9} {model:28} {d.get('componentSpecificationEn') or '':18} {names}")
        if stock < MIN_STOCK:
            bad.append(f"{names}: {code} stock is {stock}")
        if comps[refs[0]]["fields"]["MPN"] != model:
            bad.append(f"{names}: MPN field {comps[refs[0]]['fields']['MPN']} but {code} is {model}")
        for r in set(refs) & set(NODES_12V):
            v = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)V\b", text)]
            if not v or max(v) < 50:
                bad.append(f"{r}: needs a 50 V part, {code} says {v}")
    print(f"extended parts: {extended}, setup about ${3 * extended} per order at $3 each")
    print("\n".join(bad)); print(f"{'FAIL' if bad else 'OK'} {len(bad)} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
