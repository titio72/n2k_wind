#!/usr/bin/env python3
"""Draw where pin 1 of every polarised part will sit, from the placement file and JLCPCB's own drawings.
Usage: orientation.py <top render.png>. Writes fabrication/WindPCB_orientation.png, to hold next to JLCPCB's preview."""
import csv, pathlib, sys
from PIL import Image, ImageDraw, ImageFont
from check_fab import ROOT, FAB, turned

LEFT, RIGHT = 100, 174  # board edges in mm
RED, BLUE = (255, 40, 40), (60, 170, 255)
img = Image.open(sys.argv[1]).convert("RGBA"); solid = img.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()  # the board
white = Image.new("RGBA", img.size, "white"); white.alpha_composite(img); img = white.convert("RGB")
mm = (solid[2] - solid[0]) / (RIGHT - LEFT); top = solid[1] - 60 * mm; left = solid[0] - LEFT * mm
img = img.crop((solid[0], solid[1], solid[2], solid[3])); left -= solid[0]; top -= solid[1]
d = ImageDraw.Draw(img); font = ImageFont.load_default(size=1.25 * mm)
shape = (solid[2] - solid[0]) / (solid[3] - solid[1])
if abs(shape - 74 / 54) > .01: sys.exit(f"FAIL: board not found in the picture ({solid})")
place = {r["Designator"]: r for r in csv.DictReader((FAB / "WindPCB_CPL_JLCPCB.csv").open())}
for row in csv.DictReader((ROOT / "tools/jlc_drawings.csv").open()):
    for ref in row["Designators"].split(","):
        two = ref[0] == "D" and ref != "D11"; led = ref in ("D6", "D12")  # on the LEDs JLCPCB calls the anode pin 1
        if ref == "J3" or row["Our pad"] not in ("1", "2"): continue
        r = place[ref]; dx, dy = turned(float(row["X"]), float(row["Y"]), float(r["Rotation"]))
        cx, cy = float(r["Mid X"][:-2]), -float(r["Mid Y"][:-2]); x, y = (cx + dx) * mm + left, (cy + dy) * mm + top
        if row["Our pad"] == ("2" if led else "1"):
            s = .42 * mm; d.ellipse((x - s, y - s, x + s, y + s), fill=RED, outline="white", width=3)
        if two and row["Our pad"] == "1":  # the cathode: a bar on the outer end of the pad
            ux, uy = (round(dx / max(abs(dx), abs(dy))), round(dy / max(abs(dx), abs(dy)))); bx, by = x + ux * .95 * mm, y + uy * .95 * mm
            d.line((bx - uy * .8 * mm, by - ux * .8 * mm, bx + uy * .8 * mm, by + ux * .8 * mm), fill=BLUE, width=int(.35 * mm))
        if row["Our pad"] == "1":
            d.text((cx * mm + left, cy * mm + top), ref, font=font, anchor="mm", fill="white", stroke_width=4, stroke_fill="black")
key = "RED DOT: pin 1 in JLCPCB's preview     BLUE BAR: cathode (stripe)     C1: pin 1 is plus"
page = Image.new("RGB", (img.width, img.height + int(3.5 * mm)), "white"); page.paste(img, (0, 0))
ImageDraw.Draw(page).text((page.width / 2, img.height + 1.75 * mm), key, font=ImageFont.load_default(size=1.35 * mm), anchor="mm", fill="black")
page.save(FAB / "WindPCB_orientation.png", optimize=True)
