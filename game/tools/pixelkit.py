"""Small pixel art toolkit used by make_art.py. Shapes are boolean masks; every painted region gets a
three-tone bevel, and the finished sprite gets a one pixel ink outline, so everything shares one look."""
import math

import numpy as np
from PIL import Image


def Hex(value):
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


# name : (dark, base, light)
RAMPS = {k: tuple(Hex(c) for c in v.split()) for k, v in {
    "ink":    "0c0b1c 14132b 1f2a4d",
    "navy":   "14132b 1f2a4d 2f4a78",
    "blue":   "1f2a4d 2f5d8c 4f94b8",
    "teal":   "1d4a6b 1f7a8c 3fb5a8",
    "aqua":   "1f7a8c 3fb5a8 a8e6cf",
    "foam":   "3fb5a8 a8e6cf fff3d6",
    "cream":  "e8c48a fff3d6 ffffff",
    "sand":   "c98a4b e8c48a fff3d6",
    "ochre":  "7a4a3a c98a4b e8c48a",
    "brown":  "4a2b35 7a4a3a c98a4b",
    "umber":  "2a1a2b 4a2b35 7a4a3a",
    "red":    "7a2a44 d9484a f4785c",
    "coral":  "d9484a f4785c ffb08a",
    "peach":  "f4785c ffb08a fff3d6",
    "yellow": "e89a2c ffd35c fff3d6",
    "gold":   "a85a2c e89a2c ffd35c",
    "plum":   "3a2350 6b3a6e 9b5fa8",
    "violet": "6b3a6e 9b5fa8 ee9ac0",
    "pink":   "9b5fa8 ee9ac0 fff3d6",
    "slate":  "2c3350 5a6580 93a3b5",
    "grey":   "5a6580 93a3b5 cfdbe0",
    "white":  "93a3b5 cfdbe0 ffffff",
    "green":  "2c5a50 5fa84f a8cf5a",
    "lime":   "5fa84f a8cf5a fff3d6",
    "glow":   "ffd35c fff3d6 ffffff",
}.items()}
INK = RAMPS["ink"][1]


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3), np.uint8)
        self.a = np.zeros((h, w), bool)
        self.Y, self.X = np.mgrid[0:h, 0:w].astype(float)
        self.X += .5
        self.Y += .5

    # ---- masks
    def Ellipse(self, cx, cy, rx, ry, rot=0):
        x, y = self.X - cx, self.Y - cy
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        return ((x * c + y * s) / rx) ** 2 + ((-x * s + y * c) / ry) ** 2 <= 1

    def Rect(self, x, y, w, h):
        return (self.X >= x) & (self.X < x + w) & (self.Y >= y) & (self.Y < y + h)

    def Poly(self, *pts):
        inside = np.zeros((self.h, self.w), bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                cross = (self.X < (xj - xi) * (self.Y - yi) / (yj - yi) + xi) & ((yi > self.Y) != (yj > self.Y))
                inside ^= cross
            j = i
        return inside

    def Curve(self, pts, r0, r1):
        """Thick tapered curve through a bezier of any degree."""
        mask = np.zeros((self.h, self.w), bool)
        steps = 48
        for i in range(steps + 1):
            t = i / steps
            p = [tuple(q) for q in pts]
            while len(p) > 1:
                p = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(p, p[1:])]
            r = r0 + (r1 - r0) * t
            mask |= (self.X - p[0][0]) ** 2 + (self.Y - p[0][1]) ** 2 <= max(r, .55) ** 2
        return mask

    # ---- painting
    def Paint(self, mask, ramp, bevel=1, edge=False):
        """bevel is how many pixels deep the shading goes. 0 is flat."""
        dark, base, light = RAMPS[ramp] if isinstance(ramp, str) else ramp
        self.rgb[mask] = base
        if bevel:
            def Shift(dx, dy):
                out = np.zeros_like(mask)
                h, w = mask.shape
                out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
                    mask[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
                return out
            self.rgb[mask & ~Shift(-bevel // 2 if bevel > 1 else 0, -bevel)] = dark
            self.rgb[mask & ~Shift(bevel // 2 if bevel > 1 else 0, bevel)] = light
        if edge:
            grown = self._Grow(mask) & ~mask & self.a
            self.rgb[grown] = dark
        self.a |= mask

    def Flat(self, mask, color):
        self.rgb[mask] = RAMPS[color][1] if isinstance(color, str) else color
        self.a |= mask

    def On(self, mask, color):
        """Only paints where something is already painted. For patterns."""
        self.Flat(mask & self.a, color)

    def Dot(self, x, y, color, r=0):
        if r:
            self.Flat(self.Ellipse(x + .5, y + .5, r, r), color)
        elif 0 <= int(x) < self.w and 0 <= int(y) < self.h:
            self.rgb[int(y), int(x)] = RAMPS[color][1] if isinstance(color, str) else color
            self.a[int(y), int(x)] = True

    def Erase(self, mask):
        self.a &= ~mask

    def Eye(self, x, y, r=1.6, look=0, white="cream", angry=False):
        self.Flat(self.Ellipse(x, y, r + .9, r + .9), INK)
        self.Flat(self.Ellipse(x, y, r, r), white)
        self.Flat(self.Ellipse(x + look, y, max(r * .5, .6), max(r * .55, .6)), INK)
        if angry:
            self.Flat(self.Curve([(x - r - 1, y - r - (1 if angry > 0 else -1)), (x + r + 1, y - r + (1 if angry > 0 else -1))], .9, .9), INK)

    # ---- finishing
    @staticmethod
    def _Grow(m):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        return g

    def Wiggle(self, amp, phase, freq=.35, pivot=1.0, start=1.0):
        """Shifts columns up and down, more towards the left (the tail)."""
        rgb, a = np.zeros_like(self.rgb), np.zeros_like(self.a)
        for x in range(self.w):
            weight = max(0, pivot - x / self.w) / pivot
            d = int(round(amp * weight * math.sin(phase + x * freq)))
            rgb[:, x] = np.roll(self.rgb[:, x], d, 0)
            a[:, x] = np.roll(self.a[:, x], d, 0)
        self.rgb, self.a = rgb, a

    def Image(self, outline=INK):
        rgb, a = self.rgb.copy(), self.a.copy()
        if outline is not None:
            ring = self._Grow(self.a) & ~self.a
            rgb[ring] = outline
            a |= ring
        return Image.fromarray(np.dstack([rgb, a.astype(np.uint8) * 255]), "RGBA")


def Sheet(frames, path):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (i * w, 0))
    out.save(path)
    return out
