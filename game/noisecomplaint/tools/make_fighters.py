"""Draws every fighter from one posable skeleton. Run from the repo root: python game/noisecomplaint/tools/make_fighters.py
Shapes are drawn at 4x, then point sampled, so edges stay hard like hand-placed pixels."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "art" / "fighters"
W, H = 168, 132
ANCHOR = (74, 126)      # Where the point between the feet is, in the frame
SS = 4
INK = (27, 18, 38)

# hip, lean (degrees forward), hands relative to the shoulders, feet relative to the ground. F is the near side, B the far side.
POSES = {
    "idle0": dict(hip=(0, 33), lean=6, hF=(11, -7), hB=(21, -3), fF=(-11, 0), fB=(12, 0)),
    "idle1": dict(hip=(0, 32), lean=7, hF=(11, -8), hB=(21, -5), fF=(-11, 0), fB=(12, 0)),
    "idle2": dict(hip=(1, 30.5), lean=9, hF=(12, -9), hB=(22, -6), fF=(-11, 0), fB=(12, 0)),
    "idle3": dict(hip=(0, 32), lean=7, hF=(11, -8), hB=(21, -4), fF=(-11, 0), fB=(12, 0)),
    "walk0": dict(hip=(0, 33), lean=8, hF=(12, -7), hB=(20, -4), fF=(-13, 0), fB=(14, 0)),
    "walk1": dict(hip=(0, 34), lean=8, hF=(13, -6), hB=(19, -5), fF=(-4, 6), fB=(7, 0)),
    "walk2": dict(hip=(0, 33), lean=8, hF=(14, -5), hB=(18, -6), fF=(11, 0), fB=(-10, 0)),
    "walk3": dict(hip=(0, 34), lean=8, hF=(13, -6), hB=(19, -5), fF=(6, 0), fB=(-2, 6)),
    "punchA0": dict(hip=(7, 31), lean=16, hF=(4, -9), hB=(35, 1), fF=(-15, 0), fB=(17, 0), face="angry"),
    "punchA1": dict(hip=(4, 32), lean=11, hF=(8, -8), hB=(27, -2), fF=(-13, 0), fB=(15, 0), face="angry"),
    "punchB0": dict(hip=(9, 30), lean=24, hF=(36, 3), hB=(2, -8), fF=(-17, 0), fB=(17, 0), face="angry"),
    "punchB1": dict(hip=(5, 32), lean=14, hF=(24, -2), hB=(12, -6), fF=(-13, 0), fB=(15, 0), face="angry"),
    "kick0": dict(hip=(3, 34), lean=-8, hF=(2, -10), hB=(16, -2), fF=(14, 16), fB=(4, 0), face="angry"),
    "kick1": dict(hip=(7, 33), lean=-20, hF=(-8, -12), hB=(14, 0), fF=(42, 17), fB=(2, 0), face="angry"),
    "kick2": dict(hip=(4, 34), lean=-6, hF=(4, -10), hB=(18, -2), fF=(20, 12), fB=(4, 0), face="angry"),
    "duck": dict(hip=(-3, 15), lean=30, hF=(15, 8), hB=(20, 6), fF=(-17, 0), fB=(15, 0), face="squint"),
    "hop": dict(hip=(0, 37), lean=12, hF=(-8, 10), hB=(18, 10), fF=(-12, 17), fB=(11, 20)),
    "guard": dict(hip=(-3, 31), lean=-5, hF=(14, 4), hB=(18, 8), fF=(-15, 0), fB=(11, 0), face="squint"),
    "parry": dict(hip=(4, 31), lean=10, hF=(18, -4), hB=(29, 12), fF=(-15, 0), fB=(16, 0), face="angry"),
    "hurtH": dict(hip=(-5, 33), lean=-26, hF=(8, -16), hB=(20, -8), fF=(-12, 0), fB=(15, 3), face="hurt"),
    "hurtL": dict(hip=(-9, 30), lean=36, hF=(16, -14), hB=(22, -10), fF=(-13, 0), fB=(11, 0), face="hurt"),
    "ko0": dict(hip=(-14, 22), lean=-62, hF=(10, 18), hB=(20, 14), fF=(8, 12), fB=(20, 18), face="hurt"),
    "ko1": dict(hip=(-6, 8), lean=-86, hF=(-16, -4), hB=(8, 12), fF=(25, 3), fB=(27, 9), face="out"),
    "win0": dict(hip=(0, 34), lean=0, hF=(-10, 26), hB=(12, 28), fF=(-10, 0), fB=(11, 0), face="happy"),
    "win1": dict(hip=(0, 31), lean=2, hF=(-14, 20), hB=(16, 22), fF=(-10, 0), fB=(11, 0), face="happy"),
    "dizzy0": dict(hip=(-2, 31), lean=-10, hF=(-2, -25), hB=(8, -24), fF=(-10, 0), fB=(9, 0), face="out"),
    "dizzy1": dict(hip=(3, 31), lean=12, hF=(8, -25), hB=(14, -22), fF=(-10, 0), fB=(9, 0), face="out"),
    "tired0": dict(hip=(-4, 28), lean=34, hF=(4, -24), hB=(10, -23), fF=(-12, 0), fB=(11, 0), face="squint"),
    "tired1": dict(hip=(-4, 26.5), lean=39, hF=(4, -23), hB=(10, -22), fF=(-12, 0), fB=(11, 0), face="hurt"),
    "windH": dict(hip=(-8, 32), lean=-18, hF=(-21, 13), hB=(18, 4), fF=(-15, 0), fB=(14, 0), face="angry"),
    "strikeH": dict(hip=(12, 30), lean=24, hF=(37, 5), hB=(-4, -8), fF=(-16, 0), fB=(23, 0), face="angry"),
    "windL": dict(hip=(-8, 23), lean=14, hF=(-25, -13), hB=(18, -3), fF=(-17, 0), fB=(13, 0), face="angry"),
    "strikeL": dict(hip=(8, 21), lean=36, hF=(32, -27), hB=(-6, 6), fF=(-17, 0), fB=(22, 0), face="angry"),
    "windG": dict(hip=(-5, 36), lean=-12, hF=(-7, 29), hB=(10, 31), fF=(-13, 0), fB=(12, 5), face="angry"),
    "strikeG": dict(hip=(13, 26), lean=42, hF=(30, -14), hB=(34, -6), fF=(-15, 0), fB=(25, 0), face="angry"),
    "windW": dict(hip=(-5, 31), lean=-14, hF=(4, -8), hB=(10, -4), fF=(-14, 0), fB=(12, 0), face="squint"),
    "strikeW": dict(hip=(5, 32), lean=10, hF=(29, 8), hB=(33, 2), fF=(-15, 0), fB=(16, 0), face="shout"),
    "guardHigh": dict(hip=(-3, 32), lean=-4, hF=(16, 10), hB=(20, 14), fF=(-13, 0), fB=(11, 0), face="squint"),
    "guardLow": dict(hip=(-4, 23), lean=16, hF=(18, -15), hB=(22, -20), fF=(-16, 0), fB=(13, 0), face="squint"),
}


def Shade(color, f):
    return tuple(int(max(0, min(255, c * f))) for c in color)


class Figure:
    """One frame being drawn. Coordinates are in sprite pixels: x forward, y up, from between the feet."""
    def __init__(self, pose, body, zoom=1.0, size=(W, H), anchor=ANCHOR):
        self.pose, self.body, self.zoom, self.size, self.anchor = pose, body, zoom, size, anchor
        self.rgb = np.zeros((size[1] * SS, size[0] * SS, 4), np.uint8)
        yy, xx = np.mgrid[0:size[1] * SS, 0:size[0] * SS]
        self.gx, self.gy = xx // SS, yy // SS
        self.Solve()

    # --- Skeleton ---
    def Solve(self):
        p, b = self.pose, self.body
        k = b.get("height", 1.0)
        hip = (p["hip"][0], p["hip"][1] * k)
        a = math.radians(p["lean"] + b.get("hunch", 0))
        up, fwd = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        torso = b.get("torso", 25)
        shoulders = (hip[0] + up[0] * torso, hip[1] + up[1] * torso)
        neck = b.get("neck", 13)
        headAngle = a * 0.6
        self.up, self.fwd, self.angle = up, fwd, a
        self.hip, self.shoulders = hip, shoulders
        self.head = (shoulders[0] + math.sin(headAngle) * neck + b.get("headForward", 2), shoulders[1] + math.cos(headAngle) * neck)
        self.headAngle = headAngle * 0.8
        sw = b.get("shoulder", 6)
        self.shF = (shoulders[0] - fwd[0] * sw * 0.7, shoulders[1] - fwd[1] * sw * 0.7 - 2)
        self.shB = (shoulders[0] + fwd[0] * sw * 0.9, shoulders[1] + fwd[1] * sw * 0.9 - 2)
        arm = b.get("arm", 17)
        if "low" in b:      # Round bodies: arms come from the sides, below the face
            self.shF = (hip[0] + up[0] * b["low"] - fwd[0] * sw, hip[1] + up[1] * b["low"] - fwd[1] * sw)
            self.shB = (hip[0] + up[0] * b["low"] + fwd[0] * sw, hip[1] + up[1] * b["low"] - fwd[1] * sw)
        out = b.get("handOut", 0)
        p = dict(p, hF=(p["hF"][0] + (out if p["hF"][0] > 0 else -out * 0.6), p["hF"][1] - (4 if out else 0)), hB=(p["hB"][0] + out, p["hB"][1] - (4 if out else 0)))
        self.haF = self.Reach(self.shF, (shoulders[0] + p["hF"][0], shoulders[1] + p["hF"][1]), arm * 2)
        self.haB = self.Reach(self.shB, (shoulders[0] + p["hB"][0], shoulders[1] + p["hB"][1]), arm * 2)
        self.elF, self.elB = self.Bend(self.shF, self.haF, arm, -1), self.Bend(self.shB, self.haB, arm, -1)
        leg = b.get("leg", 17.5) * k
        self.foF, self.foB = (p["fF"][0], p["fF"][1] + 3), (p["fB"][0], p["fB"][1] + 3)
        hF, hB = (hip[0] - 3, hip[1]), (hip[0] + 3, hip[1])
        self.hipF, self.hipB = hF, hB
        self.foF, self.foB = self.Reach(hF, self.foF, leg * 2), self.Reach(hB, self.foB, leg * 2)
        self.knF, self.knB = self.Bend(hF, self.foF, leg, 1), self.Bend(hB, self.foB, leg, 1)

    @staticmethod
    def Reach(a, b, limit):
        d = math.dist(a, b)
        if d <= limit:
            return b
        return a[0] + (b[0] - a[0]) * limit / d, a[1] + (b[1] - a[1]) * limit / d

    @staticmethod
    def Bend(a, b, length, side):
        d = max(0.01, math.dist(a, b))
        h = math.sqrt(max(0, length ** 2 - (d / 2) ** 2))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
        return mx + nx * h * side, my + ny * h * side

    def On(self, origin, angle, x, y):
        """A point at (x forward, y up) in a frame rotated by angle (forward lean)."""
        return origin[0] + math.cos(angle) * x + math.sin(angle) * y, origin[1] - math.sin(angle) * x + math.cos(angle) * y

    # --- Painting ---
    def Px(self, p):
        return (p[0] * self.zoom + self.anchor[0]) * SS, (self.anchor[1] - p[1] * self.zoom) * SS

    def Mask(self, draw):
        image = Image.new("L", (self.size[0] * SS, self.size[1] * SS))
        draw(ImageDraw.Draw(image))
        return image

    def Paint(self, image, color, shade=0.72, outline=True, pattern=None, light=True):
        box = image.getbbox()
        if not box:
            return
        pad = SS * 2 + 2
        x0, y0 = max(0, box[0] - pad), max(0, box[1] - pad)
        x1, y1 = min(image.width, box[2] + pad), min(image.height, box[3] + pad)
        image = image.crop((x0, y0, x1, y1))
        rgb = self.rgb[y0:y1, x0:x1]       # Views, so writes land in the frame
        gx, gy = self.gx[y0:y1, x0:x1], self.gy[y0:y1, x0:x1]
        mask = np.asarray(image) > 127
        if outline:
            grown = np.asarray(image.filter(ImageFilter.MaxFilter(SS * 2 + 1))) > 127
            rgb[grown] = (*INK, 255)
        rgb[mask] = (*color, 255)
        if pattern:
            other, test = pattern
            rgb[mask & test(gx, gy)] = (*other, 255)
        if shade:
            s = int(2.6 * SS * min(1.5, self.zoom))
            h = s // 2
            inner = np.zeros_like(mask)
            inner[:-s, :-h] = mask[s:, h:]
            rim = mask & ~inner
            rgb[rim, :3] = (rgb[rim, :3] * np.array([shade, shade * 0.95, min(1, shade * 1.12)])).astype(np.uint8)
            if light:
                s = int(1.2 * SS * min(1.5, self.zoom))
                h = s // 2
                inner = np.zeros_like(mask)
                inner[s:, h:] = mask[:-s, :-h]
                rim = mask & ~inner
                rgb[rim, :3] = np.minimum(255, rgb[rim, :3] * 1.12 + 14).astype(np.uint8)

    def Limb(self, points, radii, color, **kw):
        def Draw(d):
            for (p, q), (r0, r1) in zip(zip(points, points[1:]), zip(radii, radii[1:])):
                a, b = self.Px(p), self.Px(q)
                r0, r1 = r0 * SS * self.zoom, r1 * SS * self.zoom
                n = max(2, int(math.dist(a, b) / 3))
                for i in range(n + 1):
                    t = i / n
                    x, y, r = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r0 + (r1 - r0) * t
                    d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        self.Paint(self.Mask(Draw), color, **kw)

    def Poly(self, points, color, **kw):
        self.Paint(self.Mask(lambda d: d.polygon([self.Px(p) for p in points], fill=255)), color, **kw)

    def Oval(self, center, rx, ry, color, angle=0.0, **kw):
        pts = [self.On(center, angle, rx * math.cos(i / 20 * math.pi), ry * math.sin(i / 20 * math.pi)) for i in range(40)]
        self.Poly(pts, color, **kw)

    def Line(self, p, q, color, width=1.0):
        def Draw(d):
            d.line((*self.Px(p), *self.Px(q)), fill=255, width=max(SS, int(width * SS * self.zoom)))
        self.Paint(self.Mask(Draw), color, shade=0, outline=False)

    def Finish(self):
        return Image.fromarray(self.rgb[SS // 2::SS, SS // 2::SS], "RGBA")

    # --- Shared pieces ---
    def Leg(self, near, color, r=(6, 5, 4), pattern=None, dark=1.0):
        a, b, c = (self.hipF, self.knF, self.foF) if near else (self.hipB, self.knB, self.foB)
        self.Limb([a, b, c], r, Shade(color, 1 if near else 0.78), pattern=pattern)

    def Arm(self, near, color, r=(5, 4.4, 4), pattern=None):
        a, b, c = (self.shF, self.elF, self.haF) if near else (self.shB, self.elB, self.haB)
        self.Limb([a, b, c], r, Shade(color, 1 if near else 0.8), pattern=pattern)

    def Fist(self, near, color, r=5.2):
        self.Oval(self.haF if near else self.haB, r, r, Shade(color, 1 if near else 0.85))

    def FootAngle(self, near):
        k, f = (self.knF, self.foF) if near else (self.knB, self.foB)
        a = math.atan2(f[0] - k[0], k[1] - f[1])     # 0 when the shin is upright
        return -a * 0.8 if f[1] > 5 else 0

    def Shoe(self, near, color, length=8, height=4.2):
        f, a = (self.foF, self.FootAngle(True)) if near else (self.foB, self.FootAngle(False))
        c = self.On(f, a, 3, 0)
        self.Oval(c, length, height, Shade(color, 1 if near else 0.8), a)
        return c, a

    def Eyes(self, c, a, kind, gap=8, size=2.6, white=(250, 248, 240), forward=3):
        """Two big cartoon eyes looking forward."""
        for i, x in enumerate((forward - gap / 2, forward + gap / 2)):
            p = self.On(c, a, x, 0)
            if kind in ("hurt", "out"):
                s = size * 0.9
                if kind == "out":
                    self.Line(self.On(p, a, -s, -s), self.On(p, a, s, s), INK, 1.3)
                    self.Line(self.On(p, a, -s, s), self.On(p, a, s, -s), INK, 1.3)
                else:
                    flip = 1 if i == 0 else -1
                    self.Line(self.On(p, a, -s * flip, s), self.On(p, a, s * flip, 0), INK, 1.3)
                    self.Line(self.On(p, a, s * flip, 0), self.On(p, a, -s * flip, -s), INK, 1.3)
            elif kind == "happy":
                self.Line(self.On(p, a, -size, -0.5), self.On(p, a, 0, size * 0.8), INK, 1.4)
                self.Line(self.On(p, a, 0, size * 0.8), self.On(p, a, size, -0.5), INK, 1.4)
            elif kind == "squint":
                self.Line(self.On(p, a, -size, 0), self.On(p, a, size, 0), INK, 1.7)
            else:
                self.Oval(p, size, size * 1.15, white, a, shade=0, outline=True)
                self.Oval(self.On(p, a, 0.9, -0.2), 1.1, 1.4, INK, a, shade=0, outline=False)
                if kind == "angry":
                    s = 1 if i == 0 else -1
                    self.Line(self.On(p, a, -size * 1.2, size * (1.0 + 0.8 * s)), self.On(p, a, size * 1.2, size * (1.0 - 0.8 * s) + 1.2), INK, 1.8)

    def Mouth(self, c, a, kind, w=3.5):
        if kind in ("shout", "hurt", "angry"):
            self.Oval(c, w, w * (1.1 if kind == "shout" else 0.7), (92, 24, 40), a, shade=0, outline=True)
            if kind == "angry":
                self.Line(self.On(c, a, -w * 0.7, w * 0.3), self.On(c, a, w * 0.7, w * 0.3), (250, 248, 240), 1.2)
        elif kind == "happy":
            self.Line(self.On(c, a, -w, 1), self.On(c, a, 0, -1), INK, 1.4)
            self.Line(self.On(c, a, 0, -1), self.On(c, a, w, 1), INK, 1.4)
        else:
            self.Line(self.On(c, a, -w * 0.8, 0), self.On(c, a, w * 0.8, 0), INK, 1.4)


def Bands(size, offset=0):
    return lambda x, y: ((y + offset) // size) % 2 == 0


def Dots(n=5):
    return lambda x, y: ((x % n) < 2) & (((y + (x // n % 2) * (n // 2 + 1)) % n) < 2)


# ------------------------------------------------------------------ Fighters
def Nod(f):
    """Wilma Nodd, flat 1A. Has work in the morning."""
    face = f.pose.get("face", "sleepy")
    pj, stripe, skin = (118, 178, 226), (226, 240, 250), (246, 200, 164)
    pattern = (stripe, lambda x, y: (y % 5) < 2)
    slipper = (244, 150, 178)

    def Bunny(near):
        c, a = f.Shoe(near, slipper, 8.5, 4.8)
        for x in (1.5, 4.5):
            f.Limb([f.On(c, a, x, 3), f.On(c, a, x - 3, 9)], (1.6, 1.8), Shade(slipper, 1.08 if near else 0.88), shade=0)
        f.Oval(f.On(c, a, 5.5, 1), 0.9, 0.9, INK, shade=0, outline=False)

    f.Arm(False, pj, (5, 4.8, 4.6), pattern)
    f.Fist(False, skin)
    f.Leg(False, pj, (6.5, 5.6, 5.4), pattern)
    Bunny(False)
    f.Leg(True, pj, (6.8, 5.8, 5.6), pattern)
    Bunny(True)
    f.Limb([f.hip, f.On(f.hip, f.angle, 0, 12), f.shoulders], (9, 9.5, 8.5), pj, pattern=pattern)
    for y in (8, 15, 22):
        f.Oval(f.On(f.hip, f.angle, 7, y), 1.1, 1.1, (250, 214, 92), shade=0, outline=False)
    h, a = f.head, f.headAngle
    f.Limb([f.On(h, a, -9, -5), f.On(h, a, -12, -14)], (6, 3), (122, 62, 48))      # Hair down the back
    f.Oval(h, 13.5, 13, skin, a)
    f.Limb([f.On(h, a, -8, 6), f.On(h, a, 3, 8.5), f.On(h, a, 11, 6)], (5, 5, 3), (122, 62, 48))
    f.Oval(f.On(h, a, 12.5, -2.5), 2.6, 2.2, Shade(skin, 0.96), a, shade=0)                 # Nose
    if face == "sleepy":
        for x in (1.5, 9):
            p = f.On(h, a, x, -0.5)
            f.Oval(p, 2.9, 3.0, (250, 248, 240), a, shade=0)
            f.Oval(f.On(p, a, 0.9, -1), 1.1, 1.4, INK, a, shade=0, outline=False)
            f.Poly([f.On(p, a, -3.4, 3.6), f.On(p, a, 3.4, 3.6), f.On(p, a, 3.4, 0.6), f.On(p, a, -3.4, 0.6)], Shade(skin, 0.86), shade=0, outline=False)
            f.Line(f.On(p, a, -2.4, -4.4), f.On(p, a, 2.0, -4.6), (190, 130, 150), 1.2)
    else:
        f.Eyes(f.On(h, a, 0, -0.5), a, face, 7.5, 2.8, forward=5)
    f.Mouth(f.On(h, a, 6.5, -8), a, face, 2.8)
    # Nightcap
    cap, trim = (86, 92, 186), (244, 240, 250)
    tip = f.On(h, a, -19, 9)
    f.Limb([f.On(h, a, 0, 13), f.On(h, a, -8, 19), f.On(h, a, -16, 17), tip], (10, 7, 4.5, 2.5), cap)
    f.Limb([f.On(h, a, -10.5, 8), f.On(h, a, 0, 11.5), f.On(h, a, 10, 9)], (2.8, 2.8, 2.6), trim)
    f.Oval(f.On(tip, 0, -1, -3), 3.8, 3.8, trim)
    f.Arm(True, pj, (5.4, 5, 4.8), pattern)
    f.Fist(True, skin, 5.4)


def Gertrude(f):
    face = f.pose.get("face", "normal")
    dress, dot, skin, hair = (134, 84, 160), (232, 190, 226), (240, 200, 178), (232, 232, 240)
    pattern = (dot, Dots(6))
    bag = (206, 52, 62)
    f.Arm(False, dress, (4.6, 4.2, 3.8), pattern)
    f.Fist(False, skin, 4.4)
    for near in (False, True):
        f.Leg(near, (214, 178, 160), (5, 4.2, 3.6))
        f.Shoe(near, (92, 58, 52), 7.5, 4)
    kF, kB = f.knF, f.knB
    low = min(kF[1], kB[1]) - 6
    if f.pose["lean"] < -50:     # Lying down
        f.Limb([f.hip, f.knB], (11, 9), dress, pattern=pattern)
    else:
        f.Poly([f.On(f.hip, f.angle, -9, 6), f.On(f.hip, f.angle, 9, 6), (max(kF[0], kB[0], f.hip[0]) + 8, low), (min(kF[0], kB[0], f.hip[0]) - 8, low)], dress, pattern=pattern)
    f.Limb([f.hip, f.shoulders], (9.5, 9), dress, pattern=pattern)
    # Shawl
    f.Limb([f.On(f.shoulders, f.angle, -8, -3), f.On(f.shoulders, f.angle, 6, -4)], (6, 5.5), (96, 156, 148))
    h, a = f.head, f.headAngle
    f.Oval(f.On(h, a, -11, 9), 7, 6.5, hair)
    f.Oval(h, 12.5, 12, skin, a)
    f.Limb([f.On(h, a, -10, 1), f.On(h, a, -6, 9), f.On(h, a, 3, 10.5), f.On(h, a, 9, 7)], (4, 5, 4.5, 2.5), hair)
    f.Oval(f.On(h, a, 12, -3), 3, 2.4, Shade(skin, 0.94), a, shade=0)
    f.Mouth(f.On(h, a, 6, -8), a, face, 2.6)
    if face in ("hurt", "out", "squint", "happy"):
        f.Eyes(h, a, face, 9, 2.6, forward=5)
    else:
        f.Eyes(h, a, face, 9, 3.8, (214, 236, 250), forward=5)     # Enormous glasses
    f.Line(f.On(h, a, -8, 1), f.On(h, a, -3, 1), (226, 178, 74), 1.2)
    for x in (-3, 1, 5):
        f.Oval(f.On(f.shoulders, f.angle, x + 2, -1 - abs(x - 1) * 0.0), 1.6, 1.6, (252, 250, 240), shade=0)
    f.Arm(True, dress, (5, 4.6, 4), pattern)
    p = f.haF
    f.Fist(True, skin, 4.6)
    away = 1 if f.pose["hF"][0] > 0 else -1
    c = (p[0] + 3 * away, p[1] - 9) if f.pose["hF"][0] in range(0, 20) else (p[0] + 9 * away, p[1] - 2)
    f.Line(p, (c[0] - 3, c[1] + 6), INK, 1.6)
    f.Line(p, (c[0] + 3, c[1] + 6), INK, 1.6)
    f.Poly([(c[0] - 8, c[1] - 7), (c[0] + 8, c[1] - 7), (c[0] + 6, c[1] + 6), (c[0] - 6, c[1] + 6)], bag)
    f.Oval((c[0], c[1] + 3), 1.8, 1.8, (250, 210, 90), shade=0)


def Kevin(f):
    face = f.pose.get("face", "normal")
    hoodie, skin, trousers, neon = (46, 52, 74), (196, 142, 108), (74, 78, 104), (88, 240, 180)
    pattern = (neon, lambda x, y: (y % 13) < 2)

    def Vinyl(p, near):
        f.Oval(p, 9.5, 9.5, (34, 32, 44), light=False, shade=0)
        f.Oval(p, 6.5, 6.5, (58, 56, 74), shade=0, outline=False)
        f.Oval(p, 5.5, 5.5, (34, 32, 44), shade=0, outline=False)
        f.Oval(p, 3.2, 3.2, (246, 120, 90) if near else neon, shade=0, outline=False)
        f.Oval(p, 0.9, 0.9, INK, shade=0, outline=False)

    f.Arm(False, hoodie, (5, 5, 5), pattern)
    Vinyl(f.haB, False)
    for near in (False, True):
        f.Leg(near, trousers, (6.5, 6.5, 6.5))
        f.Shoe(near, (238, 238, 244), 9, 4.6)
    f.Limb([f.hip, f.shoulders], (9, 9.5), hoodie)
    f.Limb([f.On(f.hip, f.angle, 6, 7), f.On(f.hip, f.angle, 6, 17)], (2, 2), neon, shade=0, outline=False)
    f.Limb([f.On(f.shoulders, f.angle, -8, 1), f.On(f.shoulders, f.angle, 5, 1)], (5, 4), Shade(hoodie, 1.35))
    h, a = f.head, f.headAngle
    f.Oval(h, 11.5, 12.5, skin, a)
    cap = (240, 96, 88)
    f.Poly([f.On(h, a, 11.5 * math.cos(math.radians(t)), 4 + 10.5 * math.sin(math.radians(t))) for t in range(0, 181, 15)], cap)
    f.Limb([f.On(h, a, -10, 4), f.On(h, a, -19, 2)], (2.6, 1.8), cap)         # On backwards, obviously
    if face in ("hurt", "out"):
        f.Eyes(f.On(h, a, 0, -1), a, face, 8, 2.8, forward=5)
    else:
        f.Poly([f.On(h, a, -1, 2.5), f.On(h, a, 12.5, 2.5), f.On(h, a, 11.5, -3.5), f.On(h, a, 6.5, -3.5), f.On(h, a, 5.5, -0.5), f.On(h, a, 4.5, -3.5), f.On(h, a, 0, -3.5)], (40, 36, 52), shade=0)
        f.Line(f.On(h, a, 1, 0.6), f.On(h, a, 4, 0.6), neon, 1.4)
        f.Line(f.On(h, a, 7.5, 0.6), f.On(h, a, 10.5, 0.6), neon, 1.4)
    f.Mouth(f.On(h, a, 6, -8), a, face, 3)
    f.Limb([f.On(h, a, 0, 15), f.On(h, a, -5, 13), f.On(h, a, -6, 2)], (1.6, 1.8, 1.8), (250, 176, 60))
    f.Oval(f.On(h, a, -5, -1), 5, 6.2, (250, 176, 60), a)
    f.Oval(f.On(h, a, -4.5, -1), 2.4, 3.4, (92, 60, 60), a, shade=0, outline=False)
    f.Arm(True, hoodie, (5.4, 5.2, 5), pattern)
    f.Fist(True, skin, 4.8)
    Vinyl(f.haF, True)


def Bill(f):
    face = f.pose.get("face", "normal")
    skin, vest, jeans = (236, 178, 138), (240, 236, 224), (74, 104, 158)
    f.Arm(False, skin, (6.4, 6, 5.6))
    # Drill in the far hand
    p = f.haB
    f.Limb([(p[0] - 1, p[1] + 5), (p[0] + 9, p[1] + 5)], (4.2, 3.6), (76, 186, 148))
    f.Line((p[0] + 12, p[1] + 5), (p[0] + 21, p[1] + 5), (206, 210, 222), 2)
    f.Fist(False, skin, 5.8)
    for near in (False, True):
        f.Leg(near, jeans, (8, 7, 6))
        f.Shoe(near, (150, 98, 54), 9.5, 5.2)
    belly = f.On(f.hip, f.angle, 5, 9)
    f.Limb([f.hip, belly, f.shoulders], (12, 14, 12), vest)
    f.Limb([f.On(f.hip, f.angle, -11, 0), f.On(f.hip, f.angle, 12, -1)], (3, 3), (112, 70, 44))
    f.Oval(f.On(f.hip, f.angle, 11, -1), 2.6, 2.4, (244, 206, 96), shade=0)
    h, a = f.head, f.headAngle
    f.Oval(h, 12.5, 11.5, skin, a)
    f.Eyes(f.On(h, a, 0, 0.5), a, face, 7.5, 2.4, forward=5)
    f.Oval(f.On(h, a, 11.5, -2.5), 3.4, 3, (244, 150, 124), a, shade=0)
    if face in ("shout", "hurt"):
        f.Mouth(f.On(h, a, 6, -10), a, face, 3)
    f.Limb([f.On(h, a, 0, -7), f.On(h, a, 6, -5.2), f.On(h, a, 13, -7.5)], (2.4, 3.4, 2.2), (142, 78, 40))   # Moustache
    hat = (252, 200, 56)
    f.Poly([f.On(h, a, 12.5 * math.cos(math.radians(t)), 5 + 10.5 * math.sin(math.radians(t))) for t in range(0, 181, 15)], hat)
    f.Limb([f.On(h, a, -13, 5), f.On(h, a, 16, 5)], (2, 2), hat)
    f.Limb([f.On(h, a, 0, 9), f.On(h, a, 0, 15)], (1.6, 1.8), Shade(hat, 1.1), shade=0)
    f.Arm(True, skin, (7, 6.4, 6))
    # Hammer: pointed away from the shoulder
    p, e = f.haF, f.elF
    d = math.atan2(p[1] - e[1], p[0] - e[0]) + (0.9 if f.pose["hF"][1] > -10 else 0.35)
    if 0 < f.pose["hF"][0] < 20 and f.pose["hF"][1] < 12:
        d = 0.45
    u = (math.cos(d), math.sin(d))
    tip = (p[0] + u[0] * 17, p[1] + u[1] * 17)
    f.Limb([(p[0] - u[0] * 4, p[1] - u[1] * 4), tip], (2, 2), (190, 130, 76))
    n = (-u[1], u[0])
    f.Limb([(tip[0] - n[0] * 7, tip[1] - n[1] * 7), (tip[0] + n[0] * 6, tip[1] + n[1] * 6)], (4.8, 3.6), (156, 164, 186))
    f.Fist(True, skin, 6)


def Vibrato(f):
    face = f.pose.get("face", "normal")
    gown, trim, skin, hair, gold = (186, 40, 72), (248, 206, 104), (250, 212, 188), (250, 206, 92), (236, 190, 88)
    f.Arm(False, skin, (5.6, 5, 4.4))
    f.Limb([f.elB, f.haB], (4.8, 4.8), (242, 236, 246))
    f.Fist(False, (242, 236, 246), 4.8)
    if f.pose["lean"] < -50:
        for near in (False, True):
            f.Shoe(near, (70, 36, 70), 7.5, 4)
        f.Limb([f.hip, ((f.foF[0] + f.hip[0]) / 2 + 4, 10)], (13, 14), gown)
    else:
        for near in (False, True):
            if (f.foF if near else f.foB)[1] > 8:
                f.Leg(near, (242, 236, 246), (6, 5, 4))
            f.Shoe(near, (70, 36, 70), 7.5, 4)
        left, right = min(f.foF[0], f.foB[0], f.hip[0] - 12) - 7, max(f.foB[0] if f.foB[1] < 9 else 8, f.hip[0] + 8) + 8
        bottom = 3
        f.Poly([f.On(f.hip, f.angle, -9, 8), f.On(f.hip, f.angle, 10, 8), (f.hip[0] + 17, f.hip[1] * 0.55), (right, bottom), (left, bottom), (f.hip[0] - 18, f.hip[1] * 0.55)], gown)
        count = 7
        for i in range(count):
            f.Oval((left + (right - left) * (i + 0.5) / count, bottom + 1), (right - left) / count / 2 + 0.6, 3.4, trim, shade=0)
    f.Limb([f.On(f.hip, f.angle, 0, 5), f.On(f.shoulders, f.angle, 1, -2)], (10, 12.5), gown)
    f.Limb([f.On(f.shoulders, f.angle, -8, 0), f.On(f.shoulders, f.angle, 9, 0)], (5, 5), skin)
    f.Oval(f.On(f.shoulders, f.angle, 7, -9), 4, 3.6, gold)
    h, a = f.head, f.headAngle
    f.Limb([f.On(h, a, -9, 0), f.On(h, a, -13, -10), f.On(h, a, -11, -22)], (5, 4.4, 3), hair)
    f.Oval(h, 13, 12.5, skin, a)
    f.Limb([f.On(h, a, -9, 5), f.On(h, a, 0, 8), f.On(h, a, 10, 6)], (4, 4, 3), hair)
    f.Eyes(h, a, face, 8, 2.8, forward=5)
    f.Oval(f.On(h, a, 0, -5), 2.6, 1.6, (246, 150, 150), a, shade=0, outline=False)
    f.Mouth(f.On(h, a, 7, -8), a, "shout" if face in ("angry", "shout") else face, 4.4 if face == "shout" else 3.2)
    f.Poly([f.On(h, a, 12.5 * math.cos(math.radians(t)), 6 + 10 * math.sin(math.radians(t))) for t in range(0, 181, 15)], (170, 178, 200))
    f.Limb([f.On(h, a, -12, 6), f.On(h, a, 12, 6)], (1.9, 1.9), gold)
    for s in (-1, 1):
        f.Limb([f.On(h, a, 9 * s, 11), f.On(h, a, 16 * s, 14), f.On(h, a, 18 * s, 23)], (3.4, 3, 1), (250, 244, 224))
    f.Arm(True, skin, (6, 5.4, 4.6))
    f.Limb([f.elF, f.haF], (5.2, 5), (242, 236, 246))
    f.Fist(True, (242, 236, 246), 5.2)


def Clock(f):
    face = f.pose.get("face", "normal")
    red, cream, brass, glove = (224, 58, 60), (252, 244, 222), (246, 190, 74), (250, 250, 252)
    c = f.On(f.hip, f.angle, 0, 24)
    a = f.angle * 0.8
    f.Limb([f.shB, f.elB, f.haB], (3, 3, 3), (60, 44, 66))
    f.Fist(False, glove, 6.4)
    for near in (False, True):
        f.Leg(near, (60, 44, 66), (3.4, 3.2, 3))
        f.Shoe(near, (90, 60, 170), 9, 5.4)
    # Bells and hammer
    f.Limb([f.On(c, a, 0, 24), f.On(c, a, 0, 36)], (1.6, 1.6), brass)
    f.Limb([f.On(c, a, -5, 36), f.On(c, a, 5, 36)], (2.6, 2.6), (170, 178, 200))
    for s in (-1, 1):
        b = f.On(c, a, 14 * s, 27)
        f.Line(f.On(c, a, 11 * s, 20), b, INK, 3)
        t0 = a + s * 0.5
        f.Poly([f.On(b, t0, 11 * math.cos(math.radians(t)), 9.5 * math.sin(math.radians(t))) for t in range(0, 181, 15)], brass)
        f.Oval(f.On(b, t0, 0, 10), 1.8, 1.8, brass, shade=0)
    f.Oval(c, 25.5, 25, red, a)
    f.Oval(f.On(c, a, 2, 0), 20, 20, cream, a, shade=0.86)
    for i in range(12):
        t = i * math.pi / 6
        r0 = 16.5 if i % 3 else 14.5
        m = f.On(c, a, 2, 0)
        f.Line(f.On(m, a, math.sin(t) * r0, math.cos(t) * r0), f.On(m, a, math.sin(t) * 18.5, math.cos(t) * 18.5), INK, 1.5)
    m = f.On(c, a, 5, 0)
    f.Eyes(f.On(c, a, 2, 5), a, face, 12, 3.8, forward=3)
    # Seven o'clock: the hands make the nose and a very stern moustache
    f.Line(m, f.On(m, a, 0, 11) if face not in ("hurt", "out") else f.On(m, a, 7, 9), INK, 2)
    f.Line(m, f.On(m, a, -5, -8), INK, 2.6)
    f.Oval(m, 2.6, 2.6, red, shade=0)
    f.Mouth(f.On(c, a, 7, -10), a, face if face != "normal" else "angry", 5)
    f.Limb([f.shF, f.elF, f.haF], (3.2, 3.2, 3.2), (60, 44, 66))
    f.Fist(True, glove, 7)


def Pillow(f):
    face = f.pose.get("face", "normal")
    white, blue = (240, 240, 248), (150, 176, 222)
    f.Limb([f.shB, f.elB, f.haB], (3, 3, 3), (214, 120, 110))
    f.Fist(False, (230, 140, 124), 5)
    for near in (False, True):
        f.Leg(near, (214, 120, 110), (3.6, 3.6, 3.6))
        f.Shoe(near, (230, 140, 124), 7.5, 4.4)
    a = f.angle * 0.9
    c = f.On(f.hip, f.angle, 0, 20)
    pts = []
    for i in range(48):
        t = i / 48 * 2 * math.pi
        x, y = math.cos(t), math.sin(t)
        r = 1 / max(abs(x), abs(y)) ** 0.82 * (1 + 0.10 * math.cos(4 * (t - math.pi / 4)))
        pts.append(f.On(c, a, x * r * 21, y * r * 25))
    f.Poly(pts, white, pattern=(blue, lambda x, y: (x % 9) < 1))
    # Drawn on with a marker pen
    f.Eyes(f.On(c, a, 2, 5), a, face, 14, 3.4, forward=3)
    f.Line(f.On(c, a, 2, -8), f.On(c, a, 9, -6), INK, 1.8)
    f.Line(f.On(c, a, 9, -6), f.On(c, a, 14, -9), INK, 1.8)
    f.Limb([f.shF, f.elF, f.haF], (3.2, 3.2, 3.2), (214, 120, 110))
    f.Fist(True, (230, 140, 124), 5.4)


FIGHTERS = {
    "nod": (Nod, dict(torso=24, neck=13, arm=16)),
    "pillow": (Pillow, dict(torso=26, height=0.8, arm=20, shoulder=17, low=12, handOut=14)),
    "gertrude": (Gertrude, dict(torso=22, neck=12, height=0.88, hunch=10, arm=16)),
    "kevin": (Kevin, dict(torso=28, neck=15, height=1.12, arm=17.5)),
    "bill": (Bill, dict(torso=27, neck=14, height=1.0, shoulder=9, arm=18, headForward=4)),
    "vibrato": (Vibrato, dict(torso=29, neck=16, height=1.1, arm=17.5)),
    "clock": (Clock, dict(torso=27, neck=12, height=1.0, shoulder=20, arm=22, low=12, handOut=17)),
}


def Portrait(draw, body):
    """Head and shoulders, drawn bigger rather than scaled up."""
    pose = dict(POSES["idle0"], hF=(4, -24), hB=(8, -24))
    f = Figure(pose, body, 1.55, (84, 72), (40, 0))
    target = f.head if draw not in (Clock, Pillow) else f.On(f.hip, f.angle, 0, 22)
    f.anchor = (40 - target[0] * f.zoom, 36 + target[1] * f.zoom)
    if draw in (Clock,):
        f.zoom = 1.15
        f.anchor = (42 - target[0] * f.zoom, 42 + target[1] * f.zoom)
    draw(f)
    return f.Finish()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = list(POSES)
    columns = 8
    for name, (draw, body) in FIGHTERS.items():
        sheet = Image.new("RGBA", (W * columns, H * math.ceil(len(names) / columns)))
        for i, poseName in enumerate(names):
            figure = Figure(POSES[poseName], body)
            draw(figure)
            sheet.paste(figure.Finish(), (i % columns * W, i // columns * H))
        sheet.save(OUT / f"{name}.png", optimize=True)
        Portrait(draw, body).save(OUT / f"{name}_portrait.png", optimize=True)
        print(name)
    (OUT / "frames.json").write_text(json.dumps({"width": W, "height": H, "anchor": ANCHOR, "columns": columns, "frames": names}))
