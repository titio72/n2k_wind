#!/usr/bin/env python3
"""Draw the v3.0 schematic. One-time generator: after Task 6 the .kicad_sch files are the master."""
import schlib
from schlib import Sheet, uid
from check_nets import VALUES, DNP

R, C, C12, C08 = ("Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric",
                  "Capacitor_SMD:C_1206_3216Metric", "Capacitor_SMD:C_0805_2012Metric")
FP = {"J1": "windpcb:KF2EDGRM-5.08-5P", "J2": "windpcb:KF2EDGRM-3.81-5P",
      "J3": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "F1": "Fuse:Fuse_1812_4532Metric", "D1": "Diode_SMD:D_SMB",
      "Q1": "Package_TO_SOT_SMD:SOT-23", "D4": "Diode_SMD:D_SOD-123", "C1": "Capacitor_SMD:CP_Elec_6.3x7.7",
      "U1": "Package_TO_SOT_SMD:TSOT-23-6", "L1": "Inductor_SMD:L_Sunlord_SWPA6045S",
      "U2": "Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_ThermalVias", "U3": "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
      "U4": "Package_TO_SOT_SMD:SOT-23-5", "U5": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "U6": "windpcb:ESP32-C3-WROOM-02",
      "U7": "Package_TO_SOT_SMD:SOT-23-6", "D11": "Package_TO_SOT_SMD:SOT-23", "FB1": "Inductor_SMD:L_0805_2012Metric",
      "JP1": "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", "R22": "Resistor_SMD:R_1206_3216Metric",
      "D6": "LED_SMD:LED_0603_1608Metric", "D12": "LED_SMD:LED_0603_1608Metric"}
for r in "D2 D3 D5".split(): FP[r] = "Diode_SMD:D_SOD-323"
for r in "D7 D8 D9 D10".split(): FP[r] = "Diode_SMD:D_SMF"
for r in "SW1 SW2".split(): FP[r] = "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A"
for r in "C2 C3 C9".split(): FP[r] = C12
for r in "C6 C7 C10 C21 C27 C29".split(): FP[r] = C08
ORDER = {  # refs -> (LCSC, MPN)
    "J1": ("C441291", "KF2EDGRM-5.08-5P"), "J2": ("C441271", "KF2EDGRM-3.81-5P"), "J3": ("C165948", "TYPE-C-31-M-12"),
    "F1": ("C70112", "mSMD050-33V"), "D1": ("C78413", "SMBJ18CA/TR13"), "Q1": ("C10493", "SI2309CDS-T1-GE3"),
    "D2 D3 D5": ("C78734", "B5819WS-TP"), "D4": ("C43491", "BZT52C12"), "D6 D12": ("C2286", "KT-0603R"),
    "D7 D8 D9 D10": ("C123800", "SMF12A"), "D11": ("C14486", "NUP2105LT1G"), "L1": ("C57254", "SWPA6045S6R8MT"),
    "FB1": ("C1017", "GZ2012D601TF"), "SW1 SW2": ("C318884", "TS-1187A-B-A-B"),
    "U1": ("C2071868", "AP63200WU-7"), "U2": ("C16430", "TPS7A4901DGNR"), "U3": ("C2669887", "MCP3204T-CI/SL"),
    "U4": ("C19829593", "74LVC1G17GV"), "U5": ("C22433320", "TCAN3413DR"), "U6": ("C2934560", "ESP32-C3-WROOM-02-N4"),
    "U7": ("C7519", "USBLC6-2SC6"),
    "C1": ("C72523", "RVT1H470M0607"), "C2 C3 C9": ("C13585", "CL31A106KBHNNNE"), "C10 C21 C27 C29": ("C15850", "CL21A106KAYNNNE"),
    "C6 C7": ("C45783", "CL21A226MAQNNNE"), "C8": ("C14858", "CL10C101JB8NNNC"), "C11 C12 C23": ("C57112", "0603B103K500NT"),
    "C13 C14 C15 C16": ("C1588", "CL10B102KB8NNNC"), "C17 C18": ("C21120", "CL10B224KA8NNNC"), "C19 C31": ("C15849", "CL10A105KB8NNNC"),
    "C4 C5 C20 C22 C24 C25 C26 C28 C30": ("C14663", "CC0603KRX7R9BB104"),
    "R1 R20": ("C25803", "0603WAF1003T5E"), "R2 R28 R29": ("C23186", "0603WAF5101T5E"), "R3": ("C22807", "0603WAF1503T5E"),
    "R4": ("C25819", "0603WAF4702T5E"), "R5": ("C22967", "0603WAF2702T5E"), "R6 R17": ("C23162", "0603WAF4701T5E"),
    "R18 R19 R23 R24 R25 R27 R32": ("C25804", "0603WAF1002T5E"), "R7 R26": ("C4190", "0603WAF2201T5E"),
    "R8 R10": ("C4184", "0603WAF2002T5E"), "R9 R11": ("C22790", "0603WAF1202T5E"), "R12": ("C22859", "0603WAF100JT5E"),
    "R13": ("C22975", "0603WAF2001T5E"), "R15": ("C22765", "0603WAF1201T5E"), "R14 R16": ("C21189", "0603WAF0000T5E"),
    "R21": ("C4216", "0603WAF3302T5E"), "R22": ("C17909", "1206W4F1200T5E"), "R30 R31": ("C23345", "0603WAF220JT5E"),
}
LCSC = {r: v for refs, v in ORDER.items() for r in refs.split()}

P = {}
for refs, v in VALUES.items():
    for r in refs.split():
        P[r] = {"value": v, "Footprint": FP.get(r, R if r[0] == "R" else C), "dnp": r in DNP.split()}
P["J1"] = {"value": "NMEA 2000", "Footprint": FP["J1"]}
P["J2"] = {"value": "Masthead", "Footprint": FP["J2"]}
P["J3"] = {"value": "USB-C", "Footprint": FP["J3"]}
for r, v in [("SW1", "RESET"), ("SW2", "BOOT")]:
    P[r] = {"value": v, "Footprint": FP[r]}
for i, v in enumerate("12V VIN_BUCK 8V 3V3 VREF GND GND SIN COS SPEED CAN_TX CAN_RX UART_RX UART_TX".split(), 1):
    P[f"TP{i}"] = {"value": v, "Footprint": "TestPoint:TestPoint_Pad_D1.5mm"}
for i in range(1, 5):
    P[f"H{i}"] = {"value": "M3", "Footprint": "MountingHole:MountingHole_3.2mm_M3"}
for r, (l, m) in LCSC.items():
    P[r] |= {"LCSC": l, "MPN": m}

ROOTU = uid("root")
SU = {n: uid("sheet", n) for n in ("power", "sensor", "can", "mcu")}
mk = lambda n, t, pg: Sheet(f"{n}.kicad_sch", t, "A4", ROOTU, SU[n], pg, P)
TP = dict(bom=False)


def tp(s, ref, at, rot=0):
    s.sym(ref, "Connector:TestPoint", at, rot, "1", txt=((0, -6.6 if rot == 0 else 6.6, None), (0, -4.9 if rot == 0 else 4.9, None)), **TP)


def vert(s, ref, lib, at, rot=0, gnd=True, **k):
    """two-pin part hanging from a point, optionally to GND"""
    a = "2" if lib == "Device:LED" else "1"
    p = s.sym(ref, lib, at, rot, a, **k)
    if gnd:
        s.pwr("GND", (at[0], at[1] + 3))
    return p


RES, CAP, TVS, ZEN, SCH = "Device:R", "Device:C", "Device:D_TVS", "Device:D_Zener", "Device:D_Schottky"
IC = ((-7.62, -9.5, "left"), (2.5, -9.5, "left"))

# ------------------------------------------------------------------ power
s = mk("power", "Power: input protection, 3.3 V and 8 V supplies", 2)
s.text("NMEA 2000 INPUT AND PROTECTION", (9, 9), 2, True)
s.text("F1 resets itself after a fault. D1 clamps surges to 29 V.\nQ1 blocks a reversed supply with almost no voltage drop.", (9, 10.5))
j = s.sym("J1", "Connector:Screw_Terminal_01x05", (13, 20), 0, "1", "y", txt=((0, -8.5, None), (0, 8.5, None)))
s.w((13, 20), (19, 20)); s.lab("N2K_12V", (14, 20))
s.w((13, 21), (14, 21)); s.pwr("GND", (14, 21), 90)
s.glab("CAN_H", (13, 22)); s.glab("CAN_L", (13, 23)); s.nc(j, 5)
s.sym("F1", "Device:Polyfuse", (19, 20), 90, "1", txt=((0, -3.6, None), (0, 3.2, None)))
s.w((22, 20), (28, 20)); s.lab("12V_FUSED", (22.5, 20))
vert(s, "D1", TVS, (24, 20), 270)
q = s.sym("Q1", "Transistor_FET:Q_PMOS_GSD", (28, 20), 90, "3", txt=((0, -7.4, None), (0, -5.6, None)))
s.w((32, 20), (48, 20)); s.w((30, 23), (34, 23)); s.lab("Q1_G", (30, 23))
s.sym("D4", ZEN, (34, 20), 270, "1")
s.w((32, 23), (32, 24)); vert(s, "R1", RES, (32, 24))
s.pwr("+12V", (40, 20)); s.pwr("PWR_FLAG", (37, 20)); tp(s, "TP1", (43, 20))
vert(s, "C1", "Device:C_Polarized", (39.5, 20)); vert(s, "C2", CAP, (44.5, 20))
s.sym("D2", SCH, (48, 20), 180, "2", txt=((0, -5, None), (0, -3.2, None)))

s.text("USB INPUT", (39, 28), 2, True)
s.text("D2 and D3 keep each source out of the other.\nR2 bleeds diode leakage so an unplugged USB socket stays near 0 V.", (39, 37))
s.glab("VBUS", (40, 32), 180, "input"); s.w((40, 32), (48, 32)); s.pwr("PWR_FLAG", (46, 32)); vert(s, "R2", RES, (42, 32))
s.sym("D3", SCH, (48, 32), 180, "2", txt=((0, -5, None), (0, -3.2, None))); s.w((51, 32), (53, 32), (53, 20))

s.text("3.3 V SUPPLY (BUCK)", (54, 9), 2, True)
s.text("Vout = 0.8 V x (1 + 150k / 47k) = 3.35 V. Runs from 12 V or from USB.", (54, 10.5))
s.w((51, 20), (66, 20)); s.pwr("PWR_FLAG", (53, 20)); s.lab("VIN_BUCK", (60.5, 20))
vert(s, "C3", CAP, (54.5, 20)); vert(s, "C4", CAP, (60, 20)); tp(s, "TP2", (57.5, 20))
u = s.sym("U1", "Regulator_Switching:AP63200WU", (66, 20), 0, "3", txt=((-7.62, -6.6, "left"), (1.5, -6.6, "left")))
s.w((66, 22), (65.5, 22), (65.5, 20)); s.pwr("GND", (70, 24))
s.w((74, 20), (79, 20)); s.lab("SW", (74.5, 20))
s.w((74, 21), (75, 21), (75, 23), (77, 23)); s.sym("C5", CAP, (77, 23), 180, "1"); s.lab("BST", (75, 23))
s.sym("L1", "Device:L", (79, 20), 90, "1")
s.w((82, 20), (104, 20)); s.w((74, 22), (74, 27), (85, 27)); s.lab("BUCK_FB", (76, 27))
s.sym("R3", RES, (85, 20), 0, "1"); s.w((85, 23), (85, 27)); vert(s, "R4", RES, (85, 27))
s.sym("C8", CAP, (89, 20), 0, "1"); s.w((89, 23), (85, 23))
vert(s, "C6", CAP, (93, 20)); vert(s, "C7", CAP, (98.5, 20))
s.pwr("+3V3", (87, 20)); s.pwr("PWR_FLAG", (96, 20)); tp(s, "TP4", (91, 20))
s.sym("R7", RES, (104, 20), 0, "1"); s.w((104, 23), (104, 24)); s.lab("PWR_LED", (104, 23.5)); vert(s, "D6", "Device:LED", (104, 24), 90)

s.text("8 V MASTHEAD SUPPLY (LDO)", (9, 40), 2, True)
s.text("Vout = 1.185 V x (1 + 27k / 4.7k) = 8.0 V. Regulates down to about 8.5 V in, so it works at the 9 V N2K minimum.\n"
       "D5 discharges the output safely at power-down. Off when only USB is connected.", (9, 41.5))
s.pwr("+12V", (18, 50)); s.w((18, 50), (30, 50)); vert(s, "C9", CAP, (20, 50))
s.sym("U2", "windpcb:TPS7A4901", (30, 50), 0, "8", txt=((-7.62, -11.4, "left"), (1.5, -11.4, "left")))
s.w((30, 52), (28.5, 52), (28.5, 50)); s.w((30, 54), (27, 54)); s.lab("LDO_NR", (27, 54)); vert(s, "C11", CAP, (27, 54), txt=((-2.3, -1.27, "right"), (-2.3, 1.27, "right")))
s.w((33, 57), (33, 58), (35, 58), (35, 57)); s.pwr("GND", (34, 58))
s.w((38, 50), (62, 50)); s.w((38, 52), (40, 52), (40, 54), (47, 54)); s.lab("LDO_FB", (41.5, 54))
s.sym("D5", SCH, (32.5, 45), 0, "1"); s.w((32.5, 45), (26, 45), (26, 50)); s.w((35.5, 45), (39, 45), (39, 50))
s.sym("C12", CAP, (42, 50), 0, "1"); s.w((42, 53), (42, 54))
s.sym("R5", RES, (47, 50), 0, "1"); s.w((47, 53), (47, 54)); vert(s, "R6", RES, (47, 54))
vert(s, "C10", CAP, (51.5, 50)); s.pwr("+8V", (55, 50)); tp(s, "TP3", (58, 50))
s.sym("FB1", "Device:FerriteBead", (62, 50), 90, "1", txt=((0, -5, None), (0, -3.2, None)))
s.w((65, 50), (78, 50)); vert(s, "D7", ZEN, (67, 50), 270); vert(s, "C13", CAP, (72.5, 50)); s.glab("8V_MAST", (78, 50), 0, "output")
s.w((10, 66), (18, 66)); s.pwr("PWR_FLAG", (10, 66)); s.pwr("GND", (10, 66)); tp(s, "TP6", (14, 66)); tp(s, "TP7", (18, 66))
s.save()

# ------------------------------------------------------------------ sensor
s = mk("sensor", "Masthead sensor inputs and ADC", 3)
s.text("MASTHEAD CONNECTOR", (9, 9), 2, True)
s.sym("J2", "Connector:Screw_Terminal_01x05", (13, 16), 0, "1", "y", txt=((0, -8.5, None), (0, 8.5, None)))
s.w((13, 16), (14, 16)); s.pwr("GND", (14, 16), 90); s.glab("8V_MAST", (13, 17), 0, "input")
for i, n in enumerate(("SPEED_IN", "SIN_IN", "COS_IN")):
    s.w((13, 18 + i), (22, 18 + i)); s.lab(n, (22, 18 + i), 180)
s.text("Every input: clamp and 1 nF at the connector,\\nthen a divider and filter.", (9, 22.5))

s.text("VANE ANGLE", (9, 29), 2, True)
s.text("x 12k / (20k + 12k) = x 0.375, filter 96 Hz. Sensor 2 to 6 V becomes 0.75 to 2.25 V.", (9, 30.5))
for (y, sig, d, c, ra, rb, cf, t, out) in [(36, "SIN", "D9", "C15", "R8", "R9", "C17", "TP8", 36), (47, "COS", "D10", "C16", "R10", "R11", "C18", "TP9", 37)]:
    s.lab(f"{sig}_IN", (10, y)); s.w((10, y), (24, y)); vert(s, d, ZEN, (15, y), 270); vert(s, c, CAP, (20, y))
    s.sym(ra, RES, (24, y), 90, "1")
    vert(s, rb, RES, (29, y)); vert(s, cf, CAP, (34, y)); tp(s, t, (31.5, y))
    if y == 36: s.w((27, y), (47, y))
    else: s.w((27, y), (43, y), (43, 37), (47, 37))
    s.lab(f"{sig}_ADC", (36.5, y))
u = s.sym("U3", "Analog_ADC:MCP3204", (47, 36), 0, "1", txt=((-12.7, 12, "left"), (-12.7, 14, "left")))
s.w((47, 38), (45.5, 38), (45.5, 41)); s.w((47, 39), (45.5, 39)); s.pwr("GND", (45.5, 41))
s.w((52, 42), (52, 43), (53, 43), (53, 42)); s.pwr("GND", (53, 43))
for i, (n, sh) in enumerate([("ADC_SCK", "input"), ("ADC_MISO", "output"), ("ADC_MOSI", "input"), ("ADC_CS", "input")]):
    s.glab(n, (59, 36 + i), 0, sh)
s.text("ADC REFERENCE AND SUPPLY", (32, 9), 2, True)
s.text("VREF = 8 V x 1.2k / (2k + 1.2k) = 3.0 V: the same ratio as the inputs, so the reading is\n"
       "sensor voltage / sensor supply. If the sensor does not follow its supply, move R14 to R16 (3.3 V reference).", (32, 10.5))
s.pwr("+8V", (33, 17)); s.sym("R13", RES, (33, 17), 0, "1"); s.w((33, 20), (33, 21)); vert(s, "R15", RES, (33, 21)); s.lab("VREF_DIV", (33, 21)); s.w((33, 21), (38, 21))
s.sym("R14", RES, (38, 21), 90, "1"); s.w((41, 21), (56, 21)); vert(s, "C21", CAP, (42, 21)); vert(s, "C22", CAP, (47.5, 21))
tp(s, "TP5", (45, 21)); s.pwr("PWR_FLAG", (50, 21)); s.lab("VREF", (52.5, 21)); s.w((52, 21), (52, 33))
s.sym("R16", RES, (56, 21), 270, "2"); s.w((59, 21), (60, 21), (60, 28)); s.w((53, 33), (53, 28), (74, 28)); s.lab("3V3_ADC", (54, 28))
vert(s, "C20", CAP, (62, 28)); vert(s, "C19", CAP, (67.5, 28)); s.pwr("PWR_FLAG", (70, 28))
s.sym("R12", RES, (74, 28), 270, "2"); s.w((77, 28), (79, 28)); s.pwr("+3V3", (79, 28))

s.text("WIND SPEED", (9, 55), 2, True)
s.text("8 V x 10k / (4.7k + 10k + 10k) = 3.2 V high level, then a Schmitt buffer for clean edges.", (9, 56.5))
s.lab("SPEED_IN", (10, 65)); s.w((10, 65), (29, 65)); vert(s, "D8", ZEN, (15, 65), 270); vert(s, "C14", CAP, (20, 65))
s.pwr("+8V", (25, 61)); s.sym("R17", RES, (25, 61), 0, "1"); s.w((25, 64), (25, 65))
s.sym("R18", RES, (29, 65), 90, "1"); s.w((32, 65), (44, 65)); vert(s, "R19", RES, (34, 65)); vert(s, "C23", CAP, (38.5, 65)); s.lab("SPEED_F", (40.5, 65))
s.sym("U4", "74xGxx:74LVC1G17", (44, 65), 0, "2", txt=((2.5, -7.6, "left"), (2.5, 7.6, "left")))
s.pwr("+3V3", (47, 59)); s.w((47, 59), (47, 61)); s.w((47, 59), (56, 59)); vert(s, "C24", CAP, (56, 59)); s.pwr("GND", (47, 69))
s.w((53, 65), (59, 65)); tp(s, "TP10", (56, 65), 180); s.glab("SPEED", (59, 65), 0, "output")

s.text("8 V MONITOR", (74, 35), 2, True)
s.text("8 V x 33k / 133k = 1.98 V.\\nLets the firmware tell an unpowered\\nmasthead from a real reading.", (74, 36.5))
s.pwr("+8V", (78, 43)); s.sym("R20", RES, (78, 43), 0, "1"); s.w((78, 46), (78, 47)); vert(s, "R21", RES, (78, 47))
s.w((78, 47), (87, 47)); vert(s, "C25", CAP, (83, 47)); s.glab("V8_MON", (87, 47), 0, "output")
s.save()

# ------------------------------------------------------------------ can
s = mk("can", "CAN interface (NMEA 2000)", 4)
s.text("CAN TRANSCEIVER", (9, 9), 2, True)
s.text("TCAN3413 runs from 3.3 V and its bus pins survive +/-58 V, so 12 V wired to CAN by mistake does no damage.\n"
       "Close JP1 only on a bench with two nodes: a boat's backbone already has its two terminators.", (9, 10.5))
s.glab("CAN_TX", (14, 30), 180, "input"); s.glab("CAN_RX", (14, 31), 180, "output")
s.w((14, 30), (28, 30)); s.w((14, 31), (28, 31)); tp(s, "TP11", (18, 30)); tp(s, "TP12", (18, 31), 180)
s.sym("U5", "windpcb:TCAN3413", (28, 30), 0, "1", txt=((4.5, -11.4, "left"), (4.5, 11.8, "left")))
s.w((28, 33), (26, 33), (26, 35)); s.pwr("GND", (26, 35)); s.pwr("GND", (32, 36))
s.w((31, 26), (31, 22)); s.w((33, 26), (33, 22)); s.w((25, 22), (44, 22)); s.pwr("+3V3", (32, 22))
vert(s, "C28", CAP, (25, 22)); vert(s, "C26", CAP, (38, 22)); vert(s, "C27", CAP, (44, 22))
s.w((36, 30), (66, 30)); s.w((36, 32), (40, 32), (40, 38), (66, 38))
s.sym("R22", RES, (48, 30), 0, "1"); s.w((48, 33), (48, 34)); s.lab("CAN_TERM", (48, 33.5))
s.sym("JP1", "Jumper:SolderJumper_2_Open", (48, 34), 270, "1", bom=False, txt=((2.3, -1.27, "left"), (2.3, 1.27, "left"))); s.w((48, 37), (48, 38))
d = s.sym("D11", "Power_Protection:NUP2105L", (57, 42), 0, "1", txt=((5, -1.27, "left"), (5, 1.27, "left")))
s.w((57, 42), (57, 30)); s.w((59, 42), (59, 38)); s.pwr("GND", (58, 46))
s.glab("CAN_H", (66, 30)); s.glab("CAN_L", (66, 38))
s.save()

# ------------------------------------------------------------------ mcu
s = mk("mcu", "Processor and USB", 5)
s.text("USB-C", (9, 9), 2, True)
j = s.sym("J3", "Connector:USB_C_Receptacle_USB2.0_16P", (18, 16), 0, "A4", txt=((-10.16, -19.3, "left"), (0, -19.3, "left")))
s.w((18, 16), (34, 16)); s.glab("VBUS", (34, 16), 0, "output")
s.lab("CC1", (20, 18), 180); s.lab("CC2", (20, 19), 180); s.w((18, 18), (20, 18)); s.w((18, 19), (20, 19))
s.w((18, 21), (28, 21)); s.w((18, 22), (19, 22), (19, 21)); s.lab("USB_DN_J", (20, 21))
s.w((18, 23), (27, 23), (27, 22), (28, 22)); s.w((18, 24), (19, 24), (19, 23)); s.lab("USB_DP_J", (20, 23))
s.nc(j, "A8"); s.nc(j, "B8")
s.w((12, 31), (12, 32), (9, 32), (9, 31)); s.pwr("GND", (12, 32))
s.sym("U7", "Power_Protection:USBLC6-2SC6", (28, 21), 0, "1", txt=((4, 4.5, "left"), (4, 6.5, "left")))
s.w((30, 19), (30, 16)); s.pwr("GND", (30, 24))
s.w((32, 21), (37, 21)); s.lab("USB_DN_C", (32.5, 21)); s.w((32, 22), (33, 22), (33, 25), (37, 25)); s.lab("USB_DP_C", (33, 25))
s.sym("R30", RES, (37, 21), 270, "2"); s.sym("R31", RES, (37, 25), 270, "2")
s.w((40, 21), (44, 21)); s.w((40, 25), (44, 25)); s.lab("USB_DN", (44, 21), 180); s.lab("USB_DP", (44, 25), 180)
s.text("5.1k on each CC pin asks the host for 5 V.", (9, 36.5))
s.lab("CC1", (10, 40)); s.w((10, 40), (13, 40)); vert(s, "R28", RES, (13, 40)); s.lab("CC2", (20, 40)); s.w((20, 40), (23, 40)); vert(s, "R29", RES, (23, 40))

s.text("PROCESSOR", (50, 9), 2, True)
cx, cy = 60, 36
s.sym("U6", "RF_Module:ESP32-C3-WROOM-02", (cx, cy), 0, None, txt=((2.5, -21.8, "left"), (2.5, 22, "left")))
L = cx - 6
for dy, n, sh in [(-5, "V8_MON", "input"), (-4, "SPEED", "input"), (-2, "CAN_RX", "input"), (-1, "ADC_SCK", "output"), (0, "ADC_MISO", "input"),
                  (1, "ADC_MOSI", "output"), (2, "ADC_CS", "output"), (5, "CAN_TX", "output")]:
    s.glab(n, (L, cy + dy), 180, sh)
for dy, n in [(-7, "EN"), (-3, "GPIO2"), (3, "LED"), (4, "BOOT"), (6, "USB_DN"), (7, "USB_DP")]:
    s.w((L, cy + dy), (L - 8.5, cy + dy)); s.lab(n, (L - 8.5, cy + dy))
s.pwr("GND", (cx, cy + 9)); s.w((cx, cy - 9), (cx, cy - 12), (cx + 10.5, cy - 12)); s.pwr("+3V3", (cx, cy - 12))
vert(s, "C30", CAP, (cx + 5, cy - 12)); vert(s, "C29", CAP, (cx + 10.5, cy - 12))
s.w((66, 29), (76, 29)); s.w((66, 30), (76, 30)); s.lab("UART_RX", (66.5, 29)); s.lab("UART_TX", (66.5, 30)); tp(s, "TP13", (76, 29)); tp(s, "TP14", (76, 30), 180)
s.text("GPIO21 (UART_TX) prints boot messages,\\nso it goes to a test pad and never to CAN.", (66, 38))

s.text("RESET, BOOT AND STRAPS", (80, 9), 2, True)
s.text("Hold BOOT, tap RESET: USB download mode.", (80, 10.5))
def pull(y, r, net, x=84, glob=False):
    s.pwr("+3V3", (x, y)); s.sym(r, RES, (x, y), 0, "1"); s.w((x - 4, y + 3), (x, y + 3))
    (s.glab(net, (x - 4, y + 3), 180, "input") if glob else s.lab(net, (x - 4, y + 3)))
pull(15, "R23", "EN"); s.w((84, 18), (95, 18)); vert(s, "C31", CAP, (89, 18)); s.sym("SW1", "Switch:SW_Push", (95, 18), 270, "1", txt=((3.5, -1.27, "left"), (3.5, 1.27, "left"))); s.pwr("GND", (95, 22))
pull(28, "R24", "BOOT"); s.w((84, 31), (90, 31)); s.sym("SW2", "Switch:SW_Push", (90, 31), 270, "1", txt=((3.5, -1.27, "left"), (3.5, 1.27, "left"))); s.pwr("GND", (90, 35))
pull(28, "R27", "GPIO2", 103)
pull(48, "R25", "LED"); s.w((84, 51), (90, 51)); s.sym("D12", "Device:LED", (90, 48), 90, "2"); s.w((90, 47), (90, 48)); s.lab("LED_A", (90, 47.5))
s.sym("R26", RES, (90, 44), 0, "1"); s.pwr("+3V3", (90, 44))
pull(48, "R32", "ADC_CS", 103, True)
s.save()

# ------------------------------------------------------------------ root
s = Sheet("WindPCB.kicad_sch", "N2K Wind board v3.0", "A4", ROOTU, None, 1, P)
s.text("N2K WIND BOARD v3.0", (12, 10), 3.5, True)
s.text("Reads a Raymarine ST50/ST60 masthead and sends wind data to NMEA 2000. See DESIGN.md for the reasons behind each choice.", (12, 13))
for i, (n, t, d) in enumerate([("power", "Power", "12 V input protection\\n3.3 V supply (N2K or USB)\\n8 V masthead supply"),
                               ("sensor", "Sensor", "Masthead connector\\nSIN / COS / SPEED inputs\\nADC and its reference"),
                               ("can", "CAN", "Transceiver\\nBus protection\\nBench terminator"), ("mcu", "Processor", "ESP32-C3 module\\nUSB-C\\nButtons and LED")]):
    s.box(t, f"{n}.kicad_sch", (12 + 24 * i, 22), (20, 12), SU[n], i + 2, ROOTU); s.text(d, (13 + 24 * i, 24), 1.5)
s.text("MOUNTING HOLES", (12, 44), 2, True)
for i in range(4):
    s.sym(f"H{i+1}", "Mechanical:MountingHole", (14 + 8 * i, 50), txt=((0, -3.6, None), (0, 3.6, None)), bom=False)
s.save()
