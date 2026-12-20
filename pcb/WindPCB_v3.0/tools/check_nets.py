#!/usr/bin/env python3
"""Compare the schematic's netlist with the intended connections (the contract)."""
import collections, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
NETS = {  # REF.pad
 "N2K_12V":   "J1.1 F1.1",
 "GND":       "J1.2 D1.2 R1.2 C1.2 C2.2 R2.2 C3.2 C4.2 U1.4 C6.2 C7.2 R4.2 U2.4 U2.9 C9.2 C10.2 C11.2 R6.2 "
              "D6.1 D7.2 C13.2 J4.1 D8.2 D9.2 D10.2 C14.2 C15.2 C16.2 R9.2 C17.2 R11.2 C18.2 U3.3 U3.4 U3.7 U3.12 "
              "C19.2 C20.2 R15.2 C21.2 C22.2 R19.2 C23.2 U4.3 C24.2 R21.2 C25.2 U5.2 U5.8 C26.2 C27.2 C28.2 D11.3 "
              "U6.9 U6.19 C29.2 C30.2 C31.2 SW1.2 SW2.2 J3.GND J3.SHIELD R28.2 R29.2 U7.2 C32.2 TP6.1 TP7.1",
 "12V_FUSED": "F1.2 D1.1 Q1.D",
 "+12V":      "Q1.S D4.K C1.1 C2.1 D2.A U2.8 U2.5 C9.1 D5.K TP1.1",
 "Q1_G":      "Q1.G D4.A R1.1",
 "VBUS":      "J3.VBUS D3.A R2.1",           # nothing else: the D+ pull-up would feed the socket through U7
 "USB_ESD":   "U7.5 C32.1",
 "VIN_BUCK":  "D2.K D3.K C3.1 C4.1 U1.3 U1.2 TP2.1",
 "SW":        "U1.5 L1.1 C5.2",
 "BST":       "U1.6 C5.1",
 "BUCK_FB":   "U1.1 R3.2 R4.1 C8.2",
 "+3V3":      "L1.2 C6.1 C7.1 R3.1 C8.1 R7.1 R12.1 U4.5 C24.1 U5.3 U5.5 C26.1 C27.1 C28.1 U6.1 C29.1 C30.1 "
              "R23.1 R24.1 R25.1 R26.1 R27.1 R32.1 TP4.1",
 "PWR_LED":   "R7.2 D6.2",
 "+8V":       "U2.1 R5.1 C12.1 C10.1 D5.A FB1.1 R13.1 R17.1 R20.1 TP3.1",
 "LDO_FB":    "U2.2 R5.2 R6.1 C12.2",
 "LDO_NR":    "U2.6 C11.1",
 "8V_MAST":   "FB1.2 D7.1 C13.1 J5.1",
 "SPEED_IN":  "J6.1 D8.1 C14.1 R17.2 R18.1",
 "SIN_IN":    "J7.1 D9.1 C15.1 R8.1",
 "COS_IN":    "J8.1 D10.1 C16.1 R10.1",
 "SIN_ADC":   "R8.2 R9.1 C17.1 U3.1 TP8.1",
 "COS_ADC":   "R10.2 R11.1 C18.1 U3.2 TP9.1",
 "3V3_ADC":   "R12.2 C19.1 C20.1 U3.14 R16.1",
 "VREF_DIV":  "R13.2 R15.1 R14.1",
 "VREF":      "R14.2 R16.2 C21.1 C22.1 U3.13 TP5.1",
 "SPEED_F":   "R18.2 R19.1 C23.1 U4.2",
 "SPEED":     "U4.4 U6.17 TP10.1",
 "V8_MON":    "R20.2 R21.1 C25.1 U6.18",
 "CAN_H":     "J1.3 D11.1 U5.7 R22.1",
 "CAN_L":     "J1.4 D11.2 U5.6 JP1.2",
 "CAN_TERM":  "R22.2 JP1.1",
 "CAN_TX":    "U6.10 U5.1 TP11.1",
 "CAN_RX":    "U6.15 U5.4 TP12.1",
 "ADC_SCK":   "U6.3 U3.11",
 "ADC_MISO":  "U6.4 U3.10",
 "ADC_MOSI":  "U6.5 U3.9",
 "ADC_CS":    "U6.6 U3.8 R32.2",
 "EN":        "U6.2 R23.2 C31.1 SW1.1",
 "BOOT":      "U6.8 R24.2 SW2.1",
 "LED":       "U6.7 R25.2 D12.1",
 "LED_A":     "R26.2 D12.2",
 "GPIO2":     "U6.16 R27.2",
 "USB_DN":    "U6.13 R30.1",
 "USB_DP":    "U6.14 R31.1",
 "USB_DN_C":  "R30.2 U7.6",
 "USB_DP_C":  "R31.2 U7.4",
 "USB_DN_J":  "U7.1 J3.DN",
 "USB_DP_J":  "U7.3 J3.DP",
 "CC1":       "J3.CC1 R28.1",
 "CC2":       "J3.CC2 R29.1",
 "UART_RX":   "U6.11 TP13.1",
 "UART_TX":   "U6.12 TP14.1",
}
NO_CONNECT = "J1.5 J3.SBU1 J3.SBU2 U2.3 U2.7 U3.5 U3.6 U4.1"
DNP = "R16"   # 3.3 V reference option
VALUES = {
 "F1":"0.5A 33V", "D1":"SMBJ18CA", "Q1":"SI2309CDS", "D4":"BZT52C12", "C1":"47uF 50V", "U1":"AP63200", "L1":"6.8uH",
 "U2":"TPS7A4901", "U3":"MCP3204", "U4":"74LVC1G17", "U5":"TCAN3413", "U6":"ESP32-C3-WROOM-02-N4", "U7":"USBLC6-2SC6",
 "D2 D3 D5":"B5819WS", "D7 D8 D9 D10":"SMF12A", "D11":"NUP2105L", "D6 D12":"LED", "FB1":"600R 500mA", "JP1":"Open",
 "R1 R20":"100k", "R2 R28 R29":"5.1k", "R3":"150k", "R4":"47k", "R5":"27k", "R18 R19 R23 R24 R25 R27 R32":"10k",
 "R7 R26":"2.2k", "R8 R10":"20k", "R9 R11":"12k", "R12":"10", "R13":"2k", "R14 R16":"0", "R15":"1.2k", "R6 R17":"4.7k",
 "R21":"33k", "R22":"120", "R30 R31":"22",
 "C2 C3 C9":"10uF 50V", "C10 C21 C27 C29":"10uF 25V", "C6 C7":"22uF 25V", "C8":"100pF", "C11 C12 C23":"10nF",
 "C13 C14 C15 C16":"1nF 50V", "C17 C18":"220nF", "C19 C31":"1uF", "C4 C5 C20 C22 C24 C25 C26 C28 C30 C32":"100nF 50V",
}

# Pin names used above -> pad numbers
ALIAS = {"D2.A": "2", "D2.K": "1", "D3.A": "2", "D3.K": "1", "D5.A": "2", "D5.K": "1", "D4.A": "2", "D4.K": "1",
         "Q1.G": "1", "Q1.S": "2", "Q1.D": "3"}
USB = {"GND": "A1 A12 B1 B12", "SHIELD": "S1", "VBUS": "A4 A9 B4 B9", "DN": "A7 B7", "DP": "A6 B6",
       "CC1": "A5", "CC2": "B5", "SBU1": "A8", "SBU2": "B8"}


def pads(spec):
    out = set()
    for p in spec.split():
        ref, pin = p.split(".")
        if ref == "J3":
            out |= {("J3", q) for q in USB[pin].split()}
        else:
            out.add((ref, ALIAS.get(p, pin)))
    return out


def parse(text):
    root, stack = [], []
    stack.append(root)
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', text):
        if m[2] == "(":
            n = []; stack[-1].append(n); stack.append(n)
        elif m[2] == ")":
            stack.pop()
        else:
            stack[-1].append(m[1] if m[1] is not None else m[3])
    return root[0]


def get(node, key):
    return next((x for x in node if isinstance(x, list) and x[0] == key), None)


def netlist():
    """-> (components {ref: {value, footprint, fields, dnp}}, nets {name: {(ref, pad)}})"""
    sch = ROOT / "WindPCB.kicad_sch"
    if not sch.exists():
        sys.exit(f"FAIL: {sch.name} does not exist")
    with tempfile.TemporaryDirectory(dir=ROOT) as d:  # the KiCad snap cannot write to /tmp
        out = pathlib.Path(d) / "n.net"
        subprocess.run([ROOT / "tools/kicad.sh", "cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                        "-o", out, sch], check=True, stdout=subprocess.DEVNULL)
        t = parse(out.read_text())
    comps = {}
    for c in get(t, "components")[1:]:
        f = {x[1][1]: (x[2] if len(x) > 2 else "") for x in (get(c, "fields") or [])[1:]}
        props = [get(p, "name")[1] for p in c if isinstance(p, list) and p[0] == "property"]
        comps[get(c, "ref")[1]] = dict(value=get(c, "value")[1], footprint=(get(c, "footprint") or ["", ""])[1],
                                       fields=f, dnp="dnp" in props)
    nets = {}
    for n in get(t, "nets")[1:]:
        nets[get(n, "name")[1]] = {(get(x, "ref")[1], get(x, "pin")[1]) for x in n if isinstance(x, list) and x[0] == "node"}
    return comps, nets


def main():
    comps, nets = netlist()
    bad = []
    where = {p: name for name, ps in nets.items() for p in ps}
    want = {name: pads(v) for name, v in NETS.items()}
    for name, ps in want.items():
        homes = {where.get(p, "(missing)") for p in ps}
        if len(homes) != 1 or "(missing)" in homes:
            bad.append(f"{name}: split over {sorted((where.get(p, '(missing)'), '.'.join(p)) for p in ps)}")
            continue
        home = homes.pop()
        if home.split("/")[-1] != name:
            bad.append(f"{name}: is called {home}")
        if nets[home] - ps:
            bad.append(f"{name}: extra pins {sorted(nets[home] - ps)}")
    known = set().union(*want.values())
    nc = pads(NO_CONNECT)
    for p, name in where.items():
        if p not in known and p not in nc:
            bad.append(f"unexpected pin {'.'.join(p)} on {name}")
        if p in nc and len(nets[name]) != 1:
            bad.append(f"{'.'.join(p)} should be unconnected, is on {name}")
    for refs, v in VALUES.items():
        for r in refs.split():
            if r not in comps:
                bad.append(f"{r}: missing")
            elif comps[r]["value"] != v:
                bad.append(f"{r}: value {comps[r]['value']}, want {v}")
    if {r for r, c in comps.items() if c["dnp"]} != set(DNP.split()):
        bad.append(f"DNP parts are {sorted(r for r, c in comps.items() if c['dnp'])}, want {DNP}")

    def same(a, b):
        return where.get(tuple(a.split("."))) is not None and where.get(tuple(a.split("."))) == where.get(tuple(b.split(".")))

    # Boot messages come out of U6.12 (GPIO21). They must never reach the CAN bus.
    uart_tx_isolated = nets.get(where.get(("U6", "12")), set()) == {("U6", "12"), ("TP14", "1")}
    # A blank or crashed module must be recoverable: boot pins pulled up, buttons to GND.
    v33, gnd = "U6.1", "U6.9"
    flashable = all(same(f"{r}.1", v33) and same(f"{r}.2", pin) for r, pin in
                    [("R25", "U6.7"), ("R24", "U6.8"), ("R27", "U6.16"), ("R23", "U6.2")]) and \
        same("SW1.1", "U6.2") and same("SW2.1", "U6.8") and same("SW1.2", gnd) and same("SW2.2", gnd)
    for name, ok in [("uart_tx_isolated", uart_tx_isolated), ("flashable", flashable)]:
        print(f"{name}: {'pass' if ok else 'FAIL'}")
        if not ok:
            bad.append(name)
    print("\n".join(bad))
    print(f"{'FAIL' if bad else 'OK'} {len(bad)} differences ({len(where)} pins, {len(comps)} parts)")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
