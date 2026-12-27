"""Draws every picture in game/art. Run from the repo root: python game/tools/make_art.py
Needs numpy, scipy and Pillow, which the game itself does not."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

sys.path.insert(0, os.getcwd())
from game.holes import HOLES, TILE, COLUMNS, ROWS

OUT = "game/art/"
MARGIN = 8              # Extra pixels around each map, so that screen shake never shows an edge
WIDTH, HEIGHT = COLUMNS * TILE + MARGIN * 2, ROWS * TILE + MARGIN * 2

INK = (24, 26, 42)
CREAM = (246, 234, 204)
GOLD = (244, 190, 72)
BLUE = ((30, 52, 120), (52, 98, 200), (92, 158, 244), (186, 224, 255))     # Dark to light
RED = ((112, 28, 44), (200, 62, 48), (244, 122, 74), (255, 212, 170))
NEUTRAL = ((96, 88, 92), (172, 160, 148), (230, 220, 196), (255, 250, 236))
TEAMS = {"blue": BLUE, "red": RED}


def Hex(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))

def Noise(shape, scale, seed):
    rng = np.random.default_rng(seed)
    field = gaussian_filter(rng.standard_normal(shape), scale, mode="wrap")
    field -= field.min()
    return field / field.max()


class Canvas:
    """Draws shapes 8 times too big, then shrinks them to crisp pixels with a dark outline."""
    S = 8
    def __init__(self, w, h, angle=0.0):
        self.w, self.h = w, h
        self.image = Image.new("RGBA", (w * self.S, h * self.S), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)
        self.c, self.s = math.cos(angle), math.sin(angle)

    def P(self, x, y):      # Rotates around the middle of the canvas, for shapes drawn relative to it
        return ((x * self.c - y * self.s + self.w / 2) * self.S, (x * self.s + y * self.c + self.h / 2) * self.S)

    def Oval(self, x, y, rx, ry, color, tilt=0.0):
        points = []
        for i in range(28):
            a = i / 28 * math.tau
            px, py = math.cos(a) * rx, math.sin(a) * ry
            points.append(self.P(x + px * math.cos(tilt) - py * math.sin(tilt), y + px * math.sin(tilt) + py * math.cos(tilt)))
        self.draw.polygon(points, fill=color)

    def Poly(self, points, color):
        self.draw.polygon([self.P(*p) for p in points], fill=color)

    def Line(self, points, width, color):
        points = [self.P(*p) for p in points]
        self.draw.line(points, fill=color, width=int(width * self.S), joint="curve")
        r = width * self.S / 2
        for x, y in (points[0], points[-1]):
            self.draw.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def Finish(self, outline=INK, palette=None):
        data = np.asarray(self.image).astype(float)
        data = data.reshape(self.h, self.S, self.w, self.S, 4).transpose(0, 2, 1, 3, 4).reshape(self.h, self.w, -1, 4)
        alpha = data[..., 3:4] / 255
        cover = alpha.mean(axis=2)
        rgb = (data[..., :3] * alpha).sum(axis=2) / np.maximum(alpha.sum(axis=2), 1e-6)
        solid = cover[..., 0] >= 0.45
        if palette is not None:
            table = np.array(palette, float)
            rgb = table[((rgb[:, :, None] - table) ** 2).sum(-1).argmin(-1)]
        out = np.zeros((self.h, self.w, 4), np.uint8)
        out[..., :3] = rgb.clip(0, 255)
        out[..., 3] = solid * 255
        if outline:
            near = np.zeros_like(solid)
            near[1:] |= solid[:-1]; near[:-1] |= solid[1:]; near[:, 1:] |= solid[:, :-1]; near[:, :-1] |= solid[:, 1:]
            edge = near & ~solid
            out[edge] = (*outline, 255)
        return Image.fromarray(out)


def Sheet(images, columns, path):
    w, h = images[0].size
    rows = (len(images) + columns - 1) // columns
    sheet = Image.new("RGBA", (w * columns, h * rows))
    for i, image in enumerate(images):
        sheet.paste(image, (i % columns * w, i // columns * h))
    sheet.save(OUT + path)


# ---------------------------------------------------------------- Beetles

def Beetle(shade, angle, frame, size=17, scale=1.0, driver=False):
    """Seen from above, facing right at angle 0. Frames 0 and 1 walk, frame 2 bites."""
    dark, mid, light, glint = shade
    c = Canvas(size, size, angle)
    k = scale
    swing = (0.9, -0.9, 0)[frame] * k
    for side in (-1, 1):
        for i, x in enumerate((2.2, -0.4, -3.0)):
            step = swing * (1 if (i + (side > 0)) % 2 else -1)
            c.Line([(x * k, side * 2 * k), ((x + 0.4) * k + step, side * 4.6 * k), ((x - 0.4) * k + step * 1.4, side * 6 * k)], 0.95 * k, (52, 40, 58))
    reach = 1.2 if frame == 2 else 0
    spread = 2.6 if frame == 2 else 1.7
    jaw = 3.0 if driver else 1.7
    for side in (-1, 1):
        c.Line([(4.4 * k, side * 1.0 * k), ((5.4 + reach) * k, side * spread * k), ((4.6 + jaw + reach) * k, side * (0.5 + (frame == 2)) * k)],
               1.1 * k, (90, 62, 62) if not driver else GOLD)
    c.Oval(4.0 * k, 0, 1.9 * k, 2.1 * k, (58, 46, 66))
    c.Oval(-1.6 * k, 0, 4.9 * k, 3.9 * k, dark)
    c.Oval(-1.4 * k, -0.2 * k, 4.4 * k, 3.4 * k, mid)
    # The light always comes from the top left, however the beetle is turned
    lx, ly = -0.7 * c.c - 0.7 * c.s, 0.7 * c.s - 0.7 * c.c
    c.Oval((-1.4 + lx * 1.2) * k, ly * 1.2 * k, 2.6 * k, 1.9 * k, light)
    c.Line([(-6 * k, 0), (2 * k, 0)], 0.6 * k, dark)
    c.Oval((-1.4 + lx * 2.0) * k, ly * 2.0 * k, 0.9 * k, 0.8 * k, glint)
    if driver:
        c.Oval(2.4 * k, 0, 1.3 * k, 3.0 * k, GOLD)
    return c.Finish(palette=[dark, mid, light, glint, (52, 40, 58), (58, 46, 66), (90, 62, 62), GOLD])


def MakeBeetles():
    for team, shade in TEAMS.items():
        frames = [Beetle(shade, turn / 16 * math.tau, frame) for frame in range(3) for turn in range(16)]
        Sheet(frames, 16, f"beetle_{team}.png")
        frames = [Beetle(shade, turn / 16 * math.tau, frame, 27, 1.55, True) for frame in range(3) for turn in range(16)]
        Sheet(frames, 16, f"driver_{team}.png")
        Queen(shade).save(OUT + f"queen_{team}.png")

def Queen(shade):
    dark, mid, light, glint = shade
    frames = []
    for frame in range(2):
        c = Canvas(30, 30)
        bob = frame * 0.9
        for side in (-1, 1):
            c.Line([(side * 6, 3), (side * 11, 1 + bob), (side * 12, 6 + bob)], 1.6, (52, 40, 58))
            c.Line([(side * 6, 7), (side * 10, 8), (side * 11, 12)], 1.6, (52, 40, 58))
            c.Line([(side * 2.5, -5 + bob), (side * 6, -10 + bob), (side * 9, -9 + bob)], 1.1, (52, 40, 58))
        c.Oval(0, 5 + bob * 0.4, 9, 8, dark)
        c.Oval(0, 4.4 + bob * 0.4, 8.2, 7.2, mid)
        c.Oval(-3, 2 + bob * 0.4, 3.4, 3.2, light)
        c.Oval(-4, 0.6 + bob * 0.4, 1.2, 1.2, glint)
        c.Line([(0, 0 + bob * 0.4), (0, 12)], 0.8, dark)
        for x, y in ((4, 3), (5, 7), (-5, 8)):
            c.Oval(x, y + bob * 0.4, 1.4, 1.4, dark)
        c.Oval(0, -4 + bob, 5.4, 4.4, (70, 54, 78))
        for side in (-1, 1):
            c.Oval(side * 2.4, -4 + bob, 1.6, 1.9, CREAM)
            c.Oval(side * 2.2, -3.6 + bob, 0.8, 1.1, INK)
        c.Poly([(-4, -8 + bob), (-4.6, -13 + bob), (-1.8, -10.4 + bob), (0, -13.8 + bob), (1.8, -10.4 + bob), (4.6, -13 + bob), (4, -8 + bob)], GOLD)
        frames.append(c.Finish(palette=[dark, mid, light, glint, (52, 40, 58), (70, 54, 78), CREAM, INK, GOLD]))
    sheet = Image.new("RGBA", (60, 30))
    sheet.paste(frames[0], (0, 0)); sheet.paste(frames[1], (30, 0))
    return sheet


# ---------------------------------------------------------------- Things on the course

def Flag(shade, frame, w=22, h=32):
    dark, mid, light, _ = shade
    c = Canvas(w, h)
    c.Oval(-3, 12.4, 6.6, 2.9, (54, 38, 44))
    c.Oval(-3, 12.9, 5.4, 2.0, (16, 14, 26))
    c.Line([(-3, 12), (-3, -13)], 1.2, CREAM)
    wave = [math.sin(frame / 4 * math.tau + i * 1.3) for i in range(4)]
    top = [(-2.4 + i * 3.6, -13 + wave[i] * i * 0.35 + i * 0.9) for i in range(4)]
    low = [(-2.4 + i * 3.6, -5 + wave[i] * i * 0.35 - i * 0.9) for i in range(4)]
    c.Poly(top + low[::-1], mid)
    c.Poly(top + [(x, y + 2.4) for x, y in top[::-1]], light)
    return c.Finish(palette=[dark, mid, light, CREAM, (54, 38, 44), (16, 14, 26)])

def MakeThings():
    for name, shade in (("blue", BLUE), ("red", RED), ("none", NEUTRAL)):
        Sheet([Flag(shade, f) for f in range(4)], 4, f"flag_{name}.png")

    for team, shade in TEAMS.items():
        dark, mid, light, _ = shade
        # Nest: a round burrow with a woven rim
        c = Canvas(52, 44)
        c.Oval(0, 4, 24, 16.5, (62, 44, 48))
        c.Oval(0, 2, 22.5, 14.8, (128, 90, 66))
        c.Oval(-3, 0, 18.5, 12, (164, 120, 80))
        for i in range(18):
            a = i / 18 * math.tau
            c.Line([(math.cos(a) * 21, 2 + math.sin(a) * 13.6), (math.cos(a + 0.5) * 14, 1 + math.sin(a + 0.5) * 8.4)], 1.0, (96, 66, 56))
        c.Oval(0, 1, 14, 8.6, (74, 50, 52))
        c.Oval(0, 2, 12.6, 7.4, (30, 22, 36))
        for side in (-1, 1):
            c.Line([(side * 20, 6), (side * 20, -14)], 1.4, (96, 66, 56))
            c.Poly([(side * 20, -15), (side * 12, -12.5), (side * 20, -7)], mid)
            c.Poly([(side * 20, -15), (side * 12, -12.5), (side * 20, -11.5)], light)
        c.Finish(palette=[(62, 44, 48), (128, 90, 66), (164, 120, 80), (96, 66, 56), (74, 50, 52), (30, 22, 36), dark, mid, light]).save(OUT + f"nest_{team}.png")

        # Tee: where a runner ball came to rest
        c = Canvas(15, 19)
        c.Oval(-1, 6.6, 4.4, 1.8, (44, 60, 44))
        c.Poly([(-4, 0), (2, 0), (0.2, 2.4), (-0.4, 7.4), (-1.6, 7.4), (-2.2, 2.4)], CREAM)
        c.Line([(3.4, 7), (3.4, -7.4)], 1.0, (96, 66, 56))
        c.Poly([(3.4, -8.2), (-3.4, -5.6), (3.4, -3)], mid)
        c.Poly([(3.4, -8.2), (-3.4, -5.6), (3.4, -5.6)], light)
        c.Finish(palette=[CREAM, (44, 60, 44), (96, 66, 56), mid, light]).save(OUT + f"tee_{team}.png")

        # Spitter plant, resting and spitting
        frames = []
        for spit in (0, 1):
            c = Canvas(23, 27)
            for a in (-2.6, -0.5, 0.35, 2.8):
                c.Oval(math.cos(a) * 5.4, 9 + math.sin(a) * 1.8, 4.8, 1.9, (44, 112, 64), a * 0.3)
            c.Line([(0, 9), (-1.4, 3), (0, -2 + spit)], 2.2, (60, 140, 72))
            c.Oval(0, -4.6 + spit * 1.5, 7.2, 6.2 - spit * 0.8, dark)
            c.Oval(-0.4, -5.2 + spit * 1.5, 6.4, 5.4 - spit * 0.8, mid)
            c.Oval(-2.2, -7 + spit * 1.5, 2.6, 1.9, light)
            c.Oval(0, -2.6 + spit * 1.2, 3.4 + spit, 1.9 + spit * 1.3, (36, 20, 36))
            for x in (-3, 0, 3):
                c.Poly([(x - 1, -4 + spit * 0.4), (x + 1, -4 + spit * 0.4), (x, -2.2 + spit * 0.4)], CREAM)
            for side in (-1, 1):
                c.Line([(side * 4, -9 + spit), (side * 6.4, -11.6 + spit)], 1.1, (60, 140, 72))
            frames.append(c.Finish(palette=[(44, 112, 64), (60, 140, 72), dark, mid, light, (36, 20, 36), CREAM]))
        Sheet(frames, 2, f"spitter_{team}.png")

    # Balls, four frames of rolling each. The 16 pixel ones are for the interface.
    kinds = {"runner": (CREAM, (196, 184, 176), (255, 255, 250)), "brood": ((168, 222, 120), (92, 156, 88), (226, 255, 184)),
             "spitter": ((214, 132, 226), (142, 74, 168), (248, 200, 255)), "thunder": ((255, 176, 60), (206, 96, 48), (255, 236, 150))}
    small, big = [], []
    for base, shadow, shine in kinds.values():
        for frame in range(4):
            c = Canvas(9, 9)
            c.Oval(0, 0, 3.1, 3.1, shadow)
            c.Oval(-0.4, -0.5, 2.5, 2.5, base)
            a = frame / 4 * math.tau
            c.Oval(math.cos(a) * 1.4, math.sin(a) * 1.4, 0.75, 0.75, shadow)
            c.Oval(-1.2, -1.3, 0.8, 0.8, shine)
            small.append(c.Finish(palette=[base, shadow, shine]))
    Sheet(small, 4, "balls.png")
    for name, (base, shadow, shine) in kinds.items():
        c = Canvas(20, 20)
        c.Oval(0, 0, 8.2, 8.2, shadow)
        c.Oval(-0.8, -0.9, 7.1, 7.1, base)
        c.Oval(-3.6, -4, 2.1, 1.7, shine)
        if name == "runner":
            for x, y in ((0.5, -3), (3.6, -0.6), (-1.6, 0.6), (1.6, 2.4), (-4, 2.4), (-0.8, 4.8)):
                c.Oval(x, y, 0.95, 0.95, shadow)
        elif name == "brood":
            c.Oval(0.4, 1.4, 3.6, 2.9, INK)
            c.Line([(-4.4, -0.6), (5, 4)], 0.9, INK); c.Line([(-4.4, 3.6), (5, -0.8)], 0.9, INK)
            c.Oval(0.4, 1.2, 1.5, 1.4, shine)
        elif name == "spitter":
            c.Line([(0, 6), (0, 0)], 1.4, (44, 112, 64))
            c.Oval(0, -0.8, 3.7, 3.2, INK)
            c.Poly([(-3, -1.6), (3, -1.6), (0, 1.2)], shine)
        else:
            c.Poly([(1.6, -5.6), (-3.4, 1), (-0.4, 1), (-1.6, 5.8), (3.8, -1), (0.6, -1)], INK)
        big.append(c.Finish(palette=[base, shadow, shine, INK, (44, 112, 64)]))
    Sheet(big, 4, "icons.png")

    boulders = []
    for seed in range(3):
        rng = np.random.default_rng(seed + 4)
        c = Canvas(28, 26)
        c.Oval(1.5, 6.5, 11.5, 5.5, (26, 50, 44))
        def Ring(rx, ry, ox, oy):
            return [(ox + math.cos(i / 9 * math.tau) * rx * k, oy + math.sin(i / 9 * math.tau) * ry * k) for i, k in enumerate(jag)]
        jag = rng.uniform(0.86, 1.08, 9)
        c.Poly(Ring(11, 9.6, 0, 0), (84, 84, 104))
        c.Poly(Ring(9.6, 7.6, -0.8, -1.8), (128, 130, 146))
        c.Poly(Ring(6, 4.4, -2.4, -3.8), (176, 180, 186))
        c.Line([(3, -5), (4.6, -1), (3.2, 3)], 0.8, (84, 84, 104))
        c.Oval(-6, 4.4, 3.4, 1.6, (84, 140, 84)); c.Oval(5, 5.4, 2.6, 1.2, (84, 140, 84))
        boulders.append(c.Finish(palette=[(26, 50, 44), (84, 84, 104), (128, 130, 146), (176, 180, 186), (84, 140, 84)]))
    Sheet(boulders, 3, "boulders.png")

    caps = []
    for squash in (0, 1):
        c = Canvas(26, 26)
        c.Oval(1, 8, 9, 3.6, (26, 50, 44))
        c.Oval(0, 6 , 4.2, 4.6 - squash, (226, 208, 184))
        c.Oval(0, -1 + squash * 2, 11 + squash, 8.6 - squash * 1.6, (128, 52, 120))
        c.Oval(-0.6, -2 + squash * 2, 10 + squash, 7.2 - squash * 1.6, (204, 92, 168))
        for x, y, r in ((-5, -3, 2), (1, -5, 1.7), (5.4, -1, 1.9), (-1, 0.6, 1.5)):
            c.Oval(x, y + squash * 2, r, r * 0.8, (255, 224, 240))
        caps.append(c.Finish(palette=[(26, 50, 44), (226, 208, 184), (128, 52, 120), (204, 92, 168), (255, 224, 240)]))
    Sheet(caps, 2, "mushroom.png")

    # The old mower, driving down the screen
    frames = []
    for frame in range(2):
        c = Canvas(58, 56)
        for side in (-1, 1):
            for y in (-14, 14):
                c.Oval(side * 23, y, 4.2, 8, (38, 36, 50))
                for i in range(4):
                    c.Line([(side * 23 - 3, y - 6 + i * 4 + frame * 2), (side * 23 + 3, y - 6 + i * 4 + frame * 2)], 0.8, (84, 80, 96))
        c.Poly([(-20, -20), (20, -20), (22, 20), (-22, 20)], (150, 48, 44))
        c.Poly([(-18, -20), (18, -20), (19, 14), (-19, 14)], (206, 74, 54))
        c.Poly([(-12, -14), (12, -14), (12, 2), (-12, 2)], (92, 92, 108))
        for i in range(4):
            c.Line([(-9, -11 + i * 3.6), (9, -11 + i * 3.6)], 1.2, (52, 50, 66))
        c.Oval(0, 8, 5, 3, (244, 190, 72))
        for side in (-1, 1):
            c.Oval(side * 13, 10, 3, 2.6, (255, 240, 180))
            c.Line([(side * 10, -20), (side * 14, -27)], 1.8, (92, 92, 108))
        for i in range(8):
            c.Poly([(-23 + i * 6 - frame * 2, 20), (-18 + i * 6 - frame * 2, 20), (-21 + i * 6 - frame * 2, 25.5)], (206, 210, 220))
        frames.append(c.Finish())
    Sheet(frames, 2, "mower.png")


# ---------------------------------------------------------------- Courses

ROUGH = [Hex(h) for h in ("143a34", "1b4a3a", "245c3f", "327143", "4a8a49")]
MOWN = {"blue": [Hex(h) for h in ("4aa39b", "5bb8a8", "77ccb4")],
        "red": [Hex(h) for h in ("b0893f", "c49d48", "d8b45a")],
        "none": [Hex(h) for h in ("5f9d4a", "70ae52", "86c05e")]}
SAND = [Hex(h) for h in ("a98a62", "d9bf86", "ead49c", "f6e6b8")]
WATER = [Hex(h) for h in ("1d3b5c", "245a7e", "2f7a9c", "57a9b8", "b9e4dc")]

def TileMask(hole, symbols):
    mask = np.zeros((HEIGHT, WIDTH), float)
    for y, row in enumerate(hole.rows):
        for x, char in enumerate(row):
            if char in symbols:
                mask[MARGIN + y * TILE:MARGIN + (y + 1) * TILE, MARGIN + x * TILE:MARGIN + (x + 1) * TILE] = 1
    return mask

def Blob(hole, symbols, seed):
    mask = gaussian_filter(TileMask(hole, symbols), 5) + (Noise((HEIGHT, WIDTH), 5, seed) - 0.5) * 0.22
    return mask > 0.5

def Pick(palette, level):
    return np.array(palette, np.uint8)[np.clip(level.astype(int), 0, len(palette) - 1)]

def Edge(mask, dx, dy):     # Pixels of the mask whose neighbour that way is outside it
    return mask & ~np.roll(mask, (dy, dx), (0, 1))

def PaintCourse(hole, index):
    rng = np.random.default_rng(index + 50)
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    water, sand = Blob(hole, "w", index), Blob(hole, "s", index + 9)
    sand &= ~water
    grass = ~(water | sand)

    # Long grass
    broad, fine = Noise((HEIGHT, WIDTH), 14, index + 20), Noise((HEIGHT, WIDTH), 1.2, index + 30)
    level = 0.6 + broad * 2.0 + (fine - 0.5) * 2.2
    edge = np.minimum.reduce([yy, HEIGHT - 1 - yy, xx, WIDTH - 1 - xx])
    level -= np.clip((20 - edge) / 14, 0, 1.3)
    image = Pick(ROUGH, level)
    # Tufts, drawn from the top down so that nearer ones overlap
    tufts = rng.uniform((2, 4), (WIDTH - 3, HEIGHT - 2), (5200, 2)).astype(int)
    for x, y in tufts[tufts[:, 1].argsort()]:
        tone = int(np.clip(level[y, x] + rng.integers(0, 3), 0, 4))
        image[y, x] = ROUGH[max(tone - 2, 0)]
        for dx, dy in ((-1, 1), (-1, 2), (1, 1), (1, 2), (0, 1)) if rng.random() < 0.6 else ((0, 1), (0, 2), (0, 3), (1, 1)):
            image[y - dy, x + dx] = ROUGH[tone]
    for _ in range(70):         # Flowers
        x, y = rng.integers(8, WIDTH - 8), rng.integers(8, HEIGHT - 8)
        petal = [(240, 236, 220), (226, 190, 92), (188, 160, 226)][rng.integers(0, 3)]
        for _ in range(rng.integers(1, 4)):
            fx, fy = x + rng.integers(-6, 7), y + rng.integers(-5, 6)
            image[fy, fx] = petal
            image[fy - 1, fx] = image[fy, fx - 1] = image[fy, fx + 1] = [int(v * 0.88) for v in petal]
            image[fy, fx] = (222, 150, 70)

    # Mown grass: broad stripes
    mown = {}
    for team, palette in MOWN.items():
        stripe = ((xx + yy // 1) // 12) % 2
        tone = 0.55 + stripe * 1.0 + (fine - 0.5) * 1.5 + (broad - 0.5) * 0.8
        mown[team] = Pick(palette, tone)

    # Slopes: chevrons over any kind of grass
    chevron = np.zeros((HEIGHT, WIDTH), bool)
    slope = np.zeros((HEIGHT, WIDTH), bool)
    for y, row in enumerate(hole.rows):
        for x, char in enumerate(row):
            if char not in "<>^v":
                continue
            u, v = xx - MARGIN - x * TILE, yy - MARGIN - y * TILE
            inside = (u >= 0) & (u < TILE) & (v >= 0) & (v < TILE)
            slope |= inside
            along, across = {">": (u, v), "<": (15 - u, v), "v": (v, u), "^": (15 - v, u)}[char]
            tip = along + np.abs(across - 7.5)
            chevron |= inside & (tip >= 11) & (tip < 13.5) & (np.abs(across - 7.5) < 5)
    def Slopes(picture):
        picture = picture.astype(float)
        picture[slope] = picture[slope] * 1.06 + 4
        picture[chevron] = picture[chevron] * 0.6 + np.array((250, 246, 200)) * 0.4
        return picture.clip(0, 255).astype(np.uint8)
    image = Slopes(image)

    # Sand
    depth = distance_transform_edt(sand)
    tone = 1.7 + (Noise((HEIGHT, WIDTH), 3, index + 40) - 0.5) * 1.6 + (np.sin(depth * 1.1) > 0.75) * 0.7
    image[sand] = Pick(SAND, tone)[sand]
    image[sand & (rng.random((HEIGHT, WIDTH)) < 0.03)] = SAND[0]
    for k in range(3):
        image[sand & ~np.roll(sand, k + 1, 0)] = [SAND[0], SAND[0], SAND[1]][k]
    image[Edge(sand, 0, -1)] = SAND[3]
    lip = grass & (np.roll(sand, -1, 0) | np.roll(sand, 1, 1) | np.roll(sand, -1, 1) | np.roll(sand, 1, 0))
    image[lip] = ROUGH[0]

    # Water
    depth = distance_transform_edt(water)
    ripple = np.sin(yy * 0.9 + np.sin(xx * 0.12) * 2.2 + broad * 8)
    image[water] = Pick(WATER, np.clip(3.2 - depth / 5, 0.6, 3) + (ripple > 0.93) * 0.8)[water]
    for k in range(4):
        image[water & ~np.roll(water, k + 1, 0)] = [(58, 40, 46), (92, 64, 56), (92, 64, 56), WATER[4]][k]
    image[Edge(water, 0, -1) | Edge(water, 1, 0) | Edge(water, -1, 0)] = WATER[4]
    bank = grass & (np.roll(water, -1, 0) | np.roll(water, 1, 1) | np.roll(water, -1, 1) | np.roll(water, 1, 0))
    image[bank] = ROUGH[4]

    Image.fromarray(image).save(OUT + f"course_{hole.key}.png")
    for team, picture in mown.items():
        alpha = np.where(grass & ~bank & ~lip, 255, 0).astype(np.uint8)
        Image.fromarray(np.dstack([Slopes(picture), alpha])).save(OUT + f"course_{hole.key}_{team}.png")

    # What the game reads: one pixel per 4x4 of the course. 0 grass, 1 sand, 2 water
    kind = (sand * 1 + water * 2).astype(np.uint8)[MARGIN + 2:HEIGHT - MARGIN:4, MARGIN + 2:WIDTH - MARGIN:4]
    Image.fromarray(kind * 100).save(OUT + f"course_{hole.key}_ground.png")

    # A picture for the scorecard, with everything on it
    preview = Image.fromarray(image).convert("RGBA")
    boulders, cap = Image.open(OUT + "boulders.png").crop((0, 0, 28, 26)), Image.open(OUT + "mushroom.png").crop((0, 0, 26, 26))
    items = [(boulders, p, 0) for p in hole.Find("R")] + [(cap, p, 0) for p in hole.Find("M")]
    items += [(Image.open(OUT + "flag_none.png").crop((0, 0, 22, 32)), p, 12) for p in hole.Find("c")]
    items += [(Image.open(OUT + "nest_blue.png"), p, 0) for p in hole.Find("A")] + [(Image.open(OUT + "nest_red.png"), p, 0) for p in hole.Find("B")]
    for sprite, (x, y), lift in items:
        preview.alpha_composite(sprite, (int(x + MARGIN - sprite.width / 2), int(y + MARGIN - sprite.height / 2 - lift)))
    preview.crop((MARGIN, MARGIN, WIDTH - MARGIN, HEIGHT - MARGIN)).resize((280, 126), Image.LANCZOS).convert("RGB").save(OUT + f"preview_{hole.key}.png")


# ---------------------------------------------------------------- Title and interface

def Dither(value):
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    h, w = value.shape
    return np.floor(value + np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w] + 0.5)

def MakeTitle():
    w, h = 640, 360
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    sky = [Hex(c) for c in ("2b2a56", "4a3a6e", "7d4c7c", "b9627a", "e78a6c", "f7b56a", "fbd98c")]
    sun = np.hypot(xx - 452, (yy - 196) * 1.1)
    image = Pick(sky, Dither(yy / 215 * 5.4 + np.clip(1.6 - sun / 130, 0, 1.6) - 0.2))
    image[sun < 40] = (255, 240, 190)
    clouds = gaussian_filter(np.random.default_rng(3).standard_normal((h, w)), (3, 26))
    clouds = (clouds / clouds.std() > 1.05) & (yy < 175)
    image[clouds] = (image[clouds] * 0.82 + np.array((255, 190, 150)) * 0.18).astype(np.uint8)
    # Hills, each nearer and darker
    for i, (base, amp, colors) in enumerate((
            (206, 9, ("6b5276", "7b5c7c")), (226, 12, ("3f5a62", "4c6c66")), (252, 10, ("2c5a4c", "397057")), (290, 8, ("1c463d", "255a45")))):
        ridge = base + np.sin(xx[0] * 0.011 * (1 + i * 0.3) + i * 2.1) * amp + np.sin(xx[0] * 0.031 + i) * amp * 0.3
        mask = yy > ridge
        tone = Dither((np.sin((xx + yy * (1.5 + i)) * 0.05 / (1 + i * 0.2)) + 1) * 0.55 - 0.1)
        image[mask] = Pick([Hex(c) for c in colors], tone)[mask]
        if i == 2:              # A mown fairway winding away to a flag
            centre = 430 + np.sin(yy * 0.05) * 26 - (yy - 252) * 1.6
            fairway = mask & (np.abs(xx - centre) < (yy - 236) * 0.9)
            band = ((yy - 200) ** 1.15 // 11) % 2
            image[fairway] = Pick([Hex("6fae6a"), Hex("8cc476")], band)[fairway]
    picture = Image.fromarray(image).convert("RGBA")
    flag = Flag(RED, 1).resize((22, 32), Image.NEAREST)
    picture.alpha_composite(flag, (430, 226))

    # The hero: a stag beetle and its ball, seen from the side
    c = Canvas(210, 150)
    dark, mid, light, glint = BLUE
    c.Oval(48, 58, 52, 7, (18, 40, 40)); c.Oval(-50, 60, 50, 6, (18, 40, 40))
    c.Oval(48, 12, 45, 45, (170, 156, 168)); c.Oval(45, 9, 42, 42, (224, 214, 204)); c.Oval(40, 3, 35, 35, CREAM); c.Oval(28, -10, 12, 10, (255, 255, 250))
    for i in range(7):
        for j in range(7):
            x, y = 12 + i * 11.5 + (j % 2) * 5.7, -24 + j * 11
            if math.hypot(x - 46, y - 11) < 39:
                c.Oval(x, y, 2.6, 2.4, (190, 178, 180))
    for x0, x1, x2, front in ((-66, -80, -84, 0), (-46, -52, -58, 0), (-28, -20, -14, 1)):
        c.Line([(x0, 34), (x1, 40), (x2, 58)], 5, (44, 34, 54))
    c.Oval(-56, 18, 36, 27, dark); c.Oval(-57, 15, 33, 23, mid); c.Oval(-62, 6, 19, 10, light); c.Oval(-70, 1, 6, 3.4, glint)
    c.Line([(-88, 24), (-52, 16), (-24, 18)], 2, dark)
    c.Oval(-20, 18, 13, 17, (62, 48, 74)); c.Oval(-22, 14, 9, 11, (84, 66, 98))
    c.Oval(-7, 16, 11, 11, (62, 48, 74)); c.Oval(-3, 12, 4.4, 5, CREAM); c.Oval(-1.6, 12.6, 2.2, 3, INK)
    c.Line([(-10, 24), (4, 34), (12, 32)], 5, (44, 34, 54)); c.Line([(-16, 28), (-6, 44), (8, 48)], 5, (44, 34, 54))
    c.Line([(-2, 7), (8, -6), (6, -20), (16, -30)], 4.6, GOLD); c.Line([(8, -8), (17, -12)], 3.4, GOLD)
    c.Line([(-10, 6), (-14, -4), (-8, -14)], 1.6, (44, 34, 54))
    hero = c.Finish()
    picture.alpha_composite(hero, (0, 196))

    # Long grass in front of everything
    front = np.asarray(picture).copy()
    rng = np.random.default_rng(8)
    for layer, (count, color, low, high) in enumerate(((420, "173c36", 26, 60), (460, "112e30", 12, 40), (420, "0d2229", 4, 24))):
        rgb = Hex(color)
        for _ in range(count):
            x, tall, lean = rng.uniform(-10, w + 10), rng.uniform(low, high), rng.uniform(-0.35, 0.35)
            if layer == 0 and x < 230:
                tall *= 0.35
            for t in range(int(tall)):
                k = t / tall
                px, py = x + lean * t * (0.3 + k), h - 1 - t
                half = 1.6 * (1 - k)
                a, b = int(max(px - half, 0)), int(min(px + half + 1, w))
                if a < b:
                    front[py, a:b, :3] = rgb
    Image.fromarray(front).save(OUT + "title.png")

def MakeLogo():
    """The game's name in its own font, thickened, with grass growing up the first word."""
    from PIL import ImageFont
    font = ImageFont.truetype(OUT + "thistle.ttf", 50)
    def Word(text, top, bottom, seed):
        mask = Image.new("L", (int(font.getlength(text)) + 20, 74))
        draw = ImageDraw.Draw(mask)
        draw.fontmode = "1"
        for dx, dy in ((0, 0), (2, 0), (0, 2), (2, 2)):
            draw.text((8 + dx, 8 + dy), text, fill=255, font=font)
        m = np.asarray(mask) > 128
        h, w = m.shape
        out = np.zeros((h, w, 4), np.uint8)
        thick = m.copy()
        for k in range(1, 5):
            thick |= np.roll(m, k, 0)
        grown = distance_transform_edt(~thick) <= 3
        out[grown] = (*INK, 255)
        out[thick] = (*bottom, 255)
        yy = np.mgrid[0:h, 0:w][0]
        out[m] = (*top, 255)
        out[m & ~np.roll(m, 2, 0)] = (255, 255, 246, 255)
        return out
    a, b = Word("ROUGH", (246, 234, 204), (196, 160, 120), 1), Word("COUNTRY", (246, 206, 96), (190, 116, 52), 2)
    rng = np.random.default_rng(5)
    letters = a[..., 0] > 100
    for x in range(8, a.shape[1] - 6):
        column = np.nonzero(letters[:, x])[0]
        if len(column) and rng.random() < 0.8:
            foot = column.max()
            tone = [(54, 122, 72), (84, 160, 84), (128, 196, 100)][rng.integers(0, 3)]
            tall = rng.integers(4, 17)
            a[foot - tall:foot + 1, x, :3] = tone
    logo = Image.new("RGBA", (max(a.shape[1], b.shape[1]), 118))
    logo.alpha_composite(Image.fromarray(a), (0, 0))
    logo.alpha_composite(Image.fromarray(b), (0, 50))
    logo.crop(logo.getbbox()).save(OUT + "logo.png")

def MakeInterface():
    def Frame(size, fill, rim, light, dark, path):
        image = Image.new("RGBA", (size, size))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((0, 0, size - 1, size - 1), 3, fill=INK)
        draw.rounded_rectangle((1, 1, size - 2, size - 2), 2, fill=rim)
        draw.rectangle((3, 3, size - 4, size - 4), fill=fill)
        draw.line((3, 2, size - 4, 2), fill=light)
        draw.line((3, size - 3, size - 4, size - 3), fill=dark)
        image.save(OUT + path)
    Frame(24, (40, 42, 64), (96, 88, 112), (140, 130, 150), (64, 58, 84), "panel.png")
    Frame(24, (244, 228, 190), (170, 124, 84), (214, 170, 116), (124, 84, 66), "paper.png")
    Frame(24, (58, 104, 84), (38, 72, 66), (112, 168, 116), (28, 54, 54), "button.png")
    Frame(24, (74, 72, 88), (52, 50, 66), (104, 100, 118), (40, 38, 54), "button_off.png")
    c = Canvas(13, 13)
    c.Oval(0, 1.6, 3.6, 3.6, (86, 176, 232)); c.Poly([(-3, 0), (0, -5.6), (3, 0)], (86, 176, 232)); c.Oval(-1.2, 1.4, 1.1, 1.4, (222, 246, 255))
    c.Finish(palette=[(86, 176, 232), (222, 246, 255)]).save(OUT + "dew.png")


os.makedirs(OUT, exist_ok=True)
MakeBeetles()
MakeThings()
for i, hole in enumerate(HOLES):
    PaintCourse(hole, i)
MakeTitle()
MakeLogo()
MakeInterface()
