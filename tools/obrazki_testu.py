"""Generuje obrazki kroków testu maszyny (widok Belta z góry, podświetlona część).
Użycie: python3 tools/obrazki_testu.py <katalog_wyjściowy>"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 3                      # nadpróbkowanie (wygładzanie)
W, H = 440, 300
LINE, DIM, TXT = (110, 116, 124, 255), (58, 63, 69, 255), (154, 160, 168, 255)
HI, HEAT = (62, 214, 99, 255), (255, 138, 61, 255)
FONT = Path(__file__).resolve().parents[1] / "fonts" / "BarlowSemiCondensed-SemiBold.ttf"


def f(size):
    return ImageFont.truetype(str(FONT), size * S)


class C:
    def __init__(self):
        self.im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def rect(self, x0, y0, x1, y1, col=LINE, w=2, fill=None, r=4):
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, outline=col, width=w * S, fill=fill)

    def line(self, pts, col=LINE, w=2):
        self.d.line([(x * S, y * S) for x, y in pts], fill=col, width=w * S, joint="curve")

    def circ(self, x, y, r, col=LINE, w=2, fill=None):
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=col, width=w * S, fill=fill)

    def text(self, x, y, t, col=TXT, size=13, anchor="mm"):
        self.d.text((x * S, y * S), t, fill=col, font=f(size), anchor=anchor)

    def arrow(self, x0, y0, x1, y1, col=HI, w=4):
        self.line([(x0, y0), (x1, y1)], col, w)
        a = math.atan2(y1 - y0, x1 - x0)
        h = 12
        p = [(x1, y1), (x1 - h * math.cos(a - 0.45), y1 - h * math.sin(a - 0.45)),
             (x1 - h * math.cos(a + 0.45), y1 - h * math.sin(a + 0.45))]
        self.d.polygon([(x * S, y * S) for x, y in p], fill=col)

    def save(self, path):
        self.im.resize((W, H), Image.LANCZOS).save(path)


# Geometria (widok z góry): rama, pas wzdłuż Y wychodzący z przodu, brama w poprzek
MODEL = "belt"
FR = (70, 30, 370, 250)
BELT = (150, 22, 290, 290)
GY = 120
TH = (200, 104, 240, 136)
MOT = {"x": (84, 36), "y": (356, 36)}                                   # silniki A/B (CoreXY), tył
ZM = {"z": (56, 236), "z1": (56, 44), "z2": (384, 44), "z3": (384, 236)}  # Z: PL, TL, TP, PP


def base(hi=()):
    c = C()
    c.text(220, 12, "BACK", DIM, 11)
    c.text(220, 293, "FRONT", DIM, 11)
    c.rect(*FR, col=DIM, w=3, r=6)
    bc = HI if "belt" in hi else (HEAT if "bedheat" in hi else LINE)
    if MODEL == "stol":   # sztywny stół w ramie
        c.rect(92, 48, 348, 236, col=bc, w=3 if bc != LINE else 2, r=8,
               fill=(bc[0], bc[1], bc[2], 40) if bc != LINE else None)
    else:
        c.rect(*BELT, col=bc, w=3 if bc != LINE else 2, r=10,
               fill=(bc[0], bc[1], bc[2], 40) if bc != LINE else None)
        for yy in (BELT[1] + 10, BELT[3] - 10):
            c.line([(BELT[0] + 4, yy), (BELT[2] - 4, yy)], bc if bc != LINE else DIM, 2)
    gc = HI if "gantry" in hi else LINE
    c.line([(FR[0], GY), (FR[2], GY)], gc, 6 if gc == HI else 4)
    tc = HEAT if "nozzleheat" in hi else (HI if "head" in hi else LINE)
    c.rect(*TH, col=tc, w=3, fill=(tc[0], tc[1], tc[2], 60) if tc != LINE else (30, 33, 37, 255), r=5)
    for k, (x, y) in MOT.items():
        col = HI if f"m{k}" in hi else LINE
        c.rect(x - 12, y - 12, x + 12, y + 12, col, 3 if col == HI else 2, fill=(col[0], col[1], col[2], 70) if col == HI else None)
        c.text(x, y, "A" if k == "x" else "B", col, 12)
    for k, (x, y) in ZM.items():
        col = HI if f"m{k}" in hi or "allz" in hi else LINE
        c.rect(x - 11, y - 11, x + 11, y + 11, col, 3 if col == HI else 2, fill=(col[0], col[1], col[2], 70) if col == HI else None)
        c.text(x, y, k.upper(), col, 10)
    return c


def endstop(c, ax):
    x, y = (FR[2] - 6, GY) if ax == "x" else (220, FR[1] + 6)
    c.circ(x, y, 9, HI, 3, fill=(62, 214, 99, 90))
    c.text(x - (30 if ax == "x" else 0), y + (-18 if ax == "x" else 22), "ENDSTOP " + ax.upper(), HI, 11)


def fan(c, x, y, col=HI):
    c.circ(x, y, 18, col, 3)
    for k in range(3):
        a = k * 2.094
        c.line([(x, y), (x + 14 * math.cos(a), y + 14 * math.sin(a))], col, 4)


def therm(c, x, y, col):
    c.circ(x, y + 10, 6, col, 2, fill=col)
    c.rect(x - 3, y - 14, x + 3, y + 6, col, 2, r=3)


def build(key):
    if key.startswith("motor_"):
        m = key[6:]
        c = base({"head"} if m == "e" else {f"m{m}"})
        if m == "e":
            c.circ(220, 120, 8, HI, 3, fill=HI)
            c.text(220, 152, "EXTRUDER", HI, 12)
        elif m in ZM:
            x, y = ZM[m]
            c.circ(x, y, 22, HI, 2)
        else:
            x, y = MOT[m]
            c.circ(x, y, 24, HI, 2)
        return c
    if key == "intro":
        c = base({"head", "gantry", "allz", "mx", "my"})
        c.text(220, 200, "FULL TEST", HI, 16)
        return c
    if key == "conn":
        c = base({"head"})
        c.rect(84, 180, 136, 220, HI, 3, fill=(62, 214, 99, 50))
        c.text(110, 200, "MCU", HI, 12)
        c.line([(136, 200), (180, 200), (180, 136), (200, 128)], HI, 3)
        c.text(178, 216, "CAN", HI, 11)
        return c
    if key == "temps":
        c = base()
        therm(c, 252, 92, HI)
        therm(c, 220, 200, HI)
        c.text(272, 92, "°C", HI, 14, "lm")
        c.text(240, 200, "°C", HI, 14, "lm")
        return c
    if key == "belt":
        c = base({"belt"})
        c.arrow(320, 120, 320, 230)
        c.text(338, 175, "BELT", HI, 13, "lm")
        return c
    if key.startswith("endstop_"):
        c = base()
        endstop(c, key[-1])
        return c
    if key == "home":
        c = base({"head"})
        c.arrow(244, 112, 352, 112)
        c.arrow(220, 100, 220, 50)
        c.text(220, 172, "HOMING", HI, 12)
        return c
    if key == "move_x":
        c = base({"head"})
        c.arrow(244, 120, 330, 120)
        c.text(288, 104, "X +50", HI, 14)
        return c
    if key == "move_y":
        c = base({"head", "gantry"})
        c.arrow(220, 100, 220, 50)
        c.text(250, 72, "Y +50", HI, 14, "lm")
        return c
    if key == "move_z":
        c = base({"gantry", "allz"})
        c.text(220, 170, "GANTRY ↑ Z +20", HI, 15)
        return c
    if key == "qgl":
        c = base({"gantry", "allz"})
        for x, y in ZM.values():
            c.circ(x, y, 20, HI, 2)
        c.text(220, 170, "LEVELING", HI, 13)
        return c
    if key == "probe":
        c = base({"head"})
        for r in (10, 18, 26):
            c.circ(244, 140, r, HI, 2)
        c.text(220, 182, "PROBE", HI, 13)
        return c
    if key == "heat_nozzle":
        c = base({"nozzleheat"})
        therm(c, 260, 104, HEAT)
        c.text(280, 104, "200°C", HEAT, 15, "lm")
        return c
    if key == "heat_bed":
        c = base({"bedheat"})
        therm(c, 220, 200, HEAT)
        c.text(240, 200, "60°C", HEAT, 15, "lm")
        return c
    if key == "fan_part":
        c = base({"head"})
        fan(c, 272, 152)
        c.text(272, 186, "PART FAN", HI, 12)
        return c
    if key == "fan_hotend":
        c = base({"head"})
        fan(c, 172, 92)
        c.text(172, 60, "HOTEND", HI, 12)
        return c
    if key == "extrude":
        c = base({"head"})
        c.line([(220, 40), (220, 104)], HI, 3)
        c.circ(220, 120, 7, HI, 3, fill=HI)
        c.text(250, 60, "50 mm", HI, 14, "lm")
        return c
    if key == "filament_sensor":
        c = base()
        c.line([(220, 0), (220, 104)], HI, 3)
        c.rect(206, 50, 234, 74, HI, 3, fill=(62, 214, 99, 70))
        c.text(244, 62, "SENSOR", HI, 12, "lm")
        return c
    if key == "light":
        c = base()
        c.rect(FR[0] + 4, FR[1] + 4, FR[2] - 4, FR[3] - 4, HI, 3, r=6)
        for x in (110, 330):
            for k in range(6):
                a = k * 1.047
                c.line([(x + 9 * math.cos(a), 200 + 9 * math.sin(a)), (x + 18 * math.cos(a), 200 + 18 * math.sin(a))], HI, 2)
            c.circ(x, 200, 6, HI, 2, fill=HI)
        return c
    if key == "orbita":
        c = base({"head", "gantry", "allz", "mx", "my"})
        for r in (88, 64, 40):
            c.d.ellipse([(220 - r) * S, (140 - r * 0.62) * S, (220 + r) * S, (140 + r * 0.62) * S], outline=HI, width=2 * S)
        c.circ(220 + 88, 140, 5, HI, 2, fill=HI)
        c.text(220, 274, "ORBITA", HI, 14)
        return c
    if key == "temp_motors":
        c = base({"allz", "mx", "my"})
        for x, y in list(ZM.values()) + list(MOT.values()):
            c.circ(x, y, 22, HEAT, 2)
        c.text(220, 200, "MOTORS WARM,\nNOT HOT", HEAT, 15)
        return c
    if key == "touch":
        c = C()
        c.rect(150, 30, 290, 270, LINE, 3, r=10)
        for x, y in ((166, 46), (274, 46), (166, 254), (274, 254)):
            c.circ(x, y, 12, HI, 3, fill=(62, 214, 99, 80))
        c.text(220, 150, "TOUCH\n4 CORNERS", HI, 16)
        return c
    raise KeyError(key)


KEYS = ["intro", "conn", "temps", "motor_x", "motor_y", "motor_z", "motor_z1", "motor_z2", "motor_z3", "motor_e",
        "belt", "endstop_x", "endstop_y", "home", "move_x", "move_y", "move_z", "qgl", "probe",
        "heat_nozzle", "heat_bed", "fan_part", "fan_hotend", "extrude", "filament_sensor", "light", "touch", "orbita", "temp_motors"]

if __name__ == "__main__":
    base_out = Path(sys.argv[1] if len(sys.argv) > 1 else "web/test")
    for MODEL, out in (("belt", base_out), ("stol", base_out / "stol")):
        globals()["MODEL"] = MODEL
        out.mkdir(parents=True, exist_ok=True)
        for k in KEYS:
            if MODEL == "stol" and k == "belt":
                continue
            build(k).save(out / f"{k}.png")
        print(f"{MODEL}: obrazki → {out}")
