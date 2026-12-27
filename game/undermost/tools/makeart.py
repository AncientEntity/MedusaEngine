"""Draws every sprite into game/undermost/art/atlas.png + atlas_map, plus the sky and the logo. Run: python game/undermost/tools/makeart.py"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

random.seed(11)
rng = np.random.default_rng(11)
OUT = "game/undermost/art/"
K = (22, 16, 28)
sprites = {}


def hexc(h, a=255):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), a)


def new(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def art(name, rows, pal, w=None):
    rows = [r for r in rows.strip("\n").split("\n")]
    w = w or max(len(r) for r in rows)
    img, _ = new(w, len(rows))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in pal:
                img.putpixel((x, y), hexc(pal[c]))
    sprites[name] = img
    return img


# ---------------------------------------------------------------- rock
STRATA = [  # dark, base, light, accent
    ("#38232f", "#573946", "#7d5058", "#b5583a"),   # cinder
    ("#22364c", "#35536c", "#527d92", "#7fb3b8"),   # slate
    ("#47341f", "#6d5232", "#977747", "#7d9a4c"),   # ironroot
]


def wrapnoise(size, cells):
    g = rng.random((cells, cells))
    out = np.zeros((size, size))
    for y in range(size):
        for x in range(size):
            fx, fy = x / size * cells, y / size * cells
            ix, iy = int(fx), int(fy)
            tx, ty = fx - ix, fy - iy
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = g[iy % cells, ix % cells] * (1 - tx) + g[iy % cells, (ix + 1) % cells] * tx
            b = g[(iy + 1) % cells, ix % cells] * (1 - tx) + g[(iy + 1) % cells, (ix + 1) % cells] * tx
            out[y, x] = a * (1 - ty) + b * ty
    return out


def cobble(size, n, seed):
    """Wrapped worley cells: gives chunky rocks with dark seams."""
    r = random.Random(seed)
    pts = [(r.random() * size, r.random() * size, r.random()) for _ in range(n)]
    d1 = np.zeros((size, size)); d2 = np.zeros((size, size)); idv = np.zeros((size, size)); ny = np.zeros((size, size))
    for y in range(size):
        for x in range(size):
            best = []
            for px, py, v in pts:
                dx = (x - px + size / 2) % size - size / 2
                dy = (y - py + size / 2) % size - size / 2
                best.append((math.hypot(dx, dy * 1.25), v, dy))
            best.sort()
            d1[y, x], d2[y, x], idv[y, x], ny[y, x] = best[0][0], best[1][0], best[0][1], best[0][2]
    return d1, d2, idv, ny


for s, (dark, base, light, accent) in enumerate(STRATA):
    size = 64
    d1, d2, idv, ny = cobble(size, (34, 26, 22)[s], 5 + s)
    n = wrapnoise(size, 16)
    for kind in ("rock", "back"):
        img, d = new(size, size)
        cd, cb, cl, ca = (np.array(hexc(c)[:3], float) for c in (dark, base, light, accent))
        for y in range(size):
            for x in range(size):
                seam = d2[y, x] - d1[y, x]
                shade = 0.45 + idv[y, x] * 0.35 - ny[y, x] * 0.05 + (n[y, x] - 0.5) * 0.35
                shade = round(shade * 5) / 5
                if seam < 1.1:
                    c = cd * 0.85
                elif shade < 0.45:
                    c = cd * 0.4 + cb * 0.6
                elif shade < 0.75:
                    c = cb
                else:
                    c = cb * 0.55 + cl * 0.45
                if kind == "back":
                    c = c * 0.36 + np.array([10, 8, 20]) * 0.7
                img.putpixel((x, y), (int(c[0]), int(c[1]), int(c[2]), 255))
        # flecks
        r = random.Random(s)
        for _ in range(26):
            x, y = r.randrange(size), r.randrange(size)
            c = hexc(accent)
            if kind == "back":
                c = tuple(int(v * 0.3) for v in c[:3]) + (255,)
            img.putpixel((x, y), c)
            if s == 2:   # roots
                for k in range(r.randint(2, 6)):
                    img.putpixel(((x + k // 2) % size, (y + k) % size), c if kind == "back" else hexc("#a98d55"))
            elif s == 1:
                img.putpixel(((x + 1) % size, y), c)
        sprites[f"{kind}{s}"] = img
    # edges facing open air
    lite, drk = hexc(light), hexc(dark)
    glow = tuple(min(255, int(v * 1.25)) for v in lite[:3]) + (255,)
    img, d = new(16, 16)
    for x in range(16):
        h = 2 + (x * 7 % 5 == 0) + (x * 3 % 7 < 2)
        d.line((x, 0, x, h), fill=lite)
        img.putpixel((x, 0), glow if s != 2 else hexc("#9cbf5a"))
        if s == 2:
            img.putpixel((x, 1), hexc("#7d9a4c"))
            if x * 5 % 7 < 3:
                img.putpixel((x, 2), hexc("#5f7a3c"))
    sprites[f"edge{s}_t"] = img
    img, d = new(16, 16)
    for x in range(16):
        d.line((x, 15 - 1 - (x * 5 % 4 == 0), x, 15), fill=K + (255,))
        if s == 2 and x in (3, 8, 13):
            d.line((x, 11, x, 15), fill=hexc("#a98d55"))
    sprites[f"edge{s}_b"] = img
    for side, flip in (("l", False), ("r", True)):
        img, d = new(16, 16)
        for y in range(16):
            w = 1 + (y * 7 % 5 == 0)
            d.line((0, y, w, y), fill=drk if flip else lite)
            img.putpixel((0, y), K + (255,))
        sprites[f"edge{s}_{side}"] = img.transpose(Image.FLIP_LEFT_RIGHT) if flip else img


# ---------------------------------------------------------------- ores and special tiles
def gems(name, spots, cols):
    img, d = new(16, 16)
    for x, y, r in spots:
        d.polygon([(x - r, y), (x, y - r), (x + r, y), (x, y + r)], fill=hexc(cols[1]), outline=K + (255,))
        d.line((x - r + 1, y, x, y - r + 1), fill=hexc(cols[2]))
        img.putpixel((x, y - 1), hexc(cols[3]))
        d.line((x + 1, y + r - 2, x + r - 1, y), fill=hexc(cols[0]))
    sprites[name] = img


def nuggets(name, spots):
    img, d = new(16, 16)
    for x, y, w, h in spots:
        d.rounded_rectangle((x, y, x + w, y + h), 2, fill=hexc("#d9823b"), outline=K + (255,))
        d.line((x + 1, y + 1, x + w - 2, y + 1), fill=hexc("#ffd08a"))
        img.putpixel((x + 1, y + 2), hexc("#ffd08a"))
        d.line((x + 2, y + h - 1, x + w - 1, y + h - 1), fill=hexc("#94501f"))
    sprites[name] = img


nuggets("iron0", [(1, 2, 6, 5), (8, 7, 6, 6), (3, 10, 4, 4), (10, 1, 4, 4)])
nuggets("iron1", [(2, 7, 7, 6), (8, 2, 6, 5), (2, 1, 4, 4), (11, 10, 4, 4)])
CR = ["#7a3fb8", "#c07cff", "#ecc4ff", "#ffffff"]
gems("glow0", [(5, 5, 4), (11, 10, 4), (12, 3, 2), (4, 12, 2)], CR)
gems("glow1", [(10, 5, 4), (4, 10, 3), (12, 12, 3), (3, 3, 2)], CR)

img, d = new(16, 16)
for x, y, r in ((5, 6, 4), (11, 10, 4), (12, 3, 2), (3, 13, 2)):
    d.ellipse((x - r, y - r, x + r, y + r), fill=hexc("#5f9e2e"), outline=hexc("#24400f"))
    d.ellipse((x - r + 1, y - r + 1, x + r - 2, y + r - 2), fill=hexc("#a8e04a"))
    img.putpixel((x - 1, y - 1), hexc("#f2ffc0"))
sprites["gas"] = img

img, d = new(16, 16)
d.ellipse((0, 0, 15, 15), fill=hexc("#6f6a78"), outline=K + (255,))
d.ellipse((2, 1, 11, 10), fill=hexc("#8f8a98"))
d.ellipse((3, 2, 8, 6), fill=hexc("#b5b0bd"))
d.line((8, 5, 10, 9, 8, 12), fill=hexc("#4a4654"))
d.line((10, 9, 13, 10), fill=hexc("#4a4654"))
sprites["boulder"] = img

img, d = new(16, 16)   # chest
d.rounded_rectangle((1, 4, 14, 14), 2, fill=hexc("#8a5a33"), outline=K + (255,))
d.rectangle((2, 5, 13, 7), fill=hexc("#b57b45"))
d.line((1, 8, 14, 8), fill=K + (255,))
d.rectangle((4, 5, 5, 13), fill=hexc("#f2b33d")); d.rectangle((10, 5, 11, 13), fill=hexc("#f2b33d"))
d.rectangle((7, 7, 8, 10), fill=hexc("#fff6d0"))
sprites["chest"] = img

img, d = new(16, 16)   # scaffold: plank on trestles
d.rectangle((0, 0, 15, 2), fill=hexc("#c79355")); d.line((0, 0, 15, 0), fill=hexc("#ecc07e")); d.line((0, 3, 15, 3), fill=K + (255,))
for a, b in ((1, 14), (14, 1)):
    d.line((a, 4, b, 15), fill=hexc("#6b4526"), width=1)
d.line((1, 4, 1, 15), fill=hexc("#94652f")); d.line((14, 4, 14, 15), fill=hexc("#94652f"))
d.line((2, 4, 2, 15), fill=K + (255,)); d.line((13, 4, 13, 15), fill=K + (255,))
d.line((1, 9, 14, 9), fill=hexc("#94652f"))
sprites["scaffold"] = img

for i in range(3):   # digging cracks
    img, d = new(16, 16)
    r = random.Random(40)
    for k in range(3 + i * 3):
        a = r.random() * 6.28
        x, y = 8, 8
        for _ in range(2 + i):
            nx, ny2 = x + math.cos(a) * 3.2, y + math.sin(a) * 3.2
            d.line((x, y, nx, ny2), fill=K + (255,))
            x, y = nx, ny2
            a += r.uniform(-0.8, 0.8)
    sprites[f"crack{i}"] = img

img, d = new(16, 16)   # border stone
d.rectangle((0, 0, 15, 15), fill=hexc("#1d1726"))
for y in (0, 8):
    for x in range(-8, 16, 16):
        ox = x + (8 if y else 0)
        d.rectangle((ox, y, ox + 14, y + 6), fill=hexc("#2a2236"))
        d.line((ox, y, ox + 14, y), fill=hexc("#3a3049"))
sprites["bedrock"] = img

# seal: ancient bulkhead, 32x32 repeating
img, d = new(32, 32)
d.rectangle((0, 0, 31, 31), fill=hexc("#3f5a5a"))
d.rectangle((0, 0, 31, 3), fill=hexc("#c9a24b")); d.line((0, 0, 31, 0), fill=hexc("#ffe19a")); d.line((0, 4, 31, 4), fill=K + (255,))
d.rectangle((0, 28, 31, 31), fill=hexc("#a07a32")); d.line((0, 27, 31, 27), fill=K + (255,)); d.line((0, 31, 31, 31), fill=hexc("#5a431c"))
d.rectangle((2, 7, 29, 24), fill=hexc("#4f7270"), outline=hexc("#2a4040"))
d.line((3, 8, 28, 8), fill=hexc("#7fa39c"))
d.ellipse((9, 9, 22, 22), fill=hexc("#2a4040"), outline=hexc("#c9a24b"))
d.line((15, 12, 15, 19), fill=hexc("#8fd6c4")); d.line((16, 12, 16, 19), fill=hexc("#8fd6c4"))
d.line((12, 15, 19, 15), fill=hexc("#8fd6c4"))
for x in (4, 27):
    for y in (10, 21):
        img.putpixel((x, y), hexc("#ffe19a"))
sprites["seal"] = img
img, d = new(48, 32)   # half of the door
d.rectangle((0, 0, 47, 31), fill=hexc("#8a6a2e"), outline=K + (255,))
d.rectangle((2, 2, 45, 29), fill=hexc("#c9a24b")); d.line((2, 2, 45, 2), fill=hexc("#ffe19a"))
d.rectangle((5, 5, 42, 26), fill=hexc("#5a431c"))
for i in range(4):
    x = 9 + i * 9
    d.rectangle((x, 7, x + 4, 24), fill=hexc("#2a4040")); d.line((x + 2, 9, x + 2, 22), fill=hexc("#5fb0a0"))
sprites["door"] = img

img, d = new(32, 32)   # survivors' capsule
d.rounded_rectangle((1, 5, 30, 30), 9, fill=hexc("#8a8fa0"), outline=K + (255,))
d.rounded_rectangle((3, 7, 28, 17), 6, fill=hexc("#b9bdca"))
d.rectangle((2, 18, 29, 21), fill=hexc("#d8483e")); d.line((2, 22, 29, 22), fill=hexc("#8f2a2e"))
d.ellipse((9, 9, 22, 22), fill=K + (255,)); d.ellipse((10, 10, 21, 21), fill=hexc("#ffd873")); d.ellipse((11, 11, 17, 16), fill=hexc("#fff6d0"))
d.rectangle((14, 14, 17, 21), fill=hexc("#6b4526")); d.rectangle((14, 13, 17, 15), fill=hexc("#f0b48a"))
d.rectangle((13, 1, 18, 5), fill=hexc("#5a5f72"), outline=K + (255,))
sprites["pod"] = img


# ---------------------------------------------------------------- buildings, 32x32, flat roofs so they stack
def shell(wall, walld, roof="#b9793f", roofl="#eab36b"):
    img, d = new(32, 32)
    d.rectangle((1, 3, 30, 29), fill=hexc(wall))
    for i in range(40):
        x, y = random.randrange(2, 30), random.randrange(6, 28)
        d.line((x, y, x + 1, y), fill=hexc(walld))
    d.line((1, 27, 30, 27), fill=hexc(walld)); d.line((1, 28, 30, 28), fill=hexc(walld))
    d.line((1, 5, 30, 5), fill=hexc(walld))
    d.rectangle((0, 0, 31, 4), fill=hexc(roof)); d.line((0, 0, 31, 0), fill=hexc(roofl)); d.line((0, 4, 31, 4), fill=K + (255,))
    for x in range(4, 32, 8):
        d.line((x, 1, x, 3), fill=hexc("#7a4a25"))
    d.rectangle((0, 29, 31, 31), fill=hexc("#5a3a22")); d.line((0, 29, 31, 29), fill=K + (255,))
    d.line((0, 5, 0, 31), fill=K + (255,)); d.line((31, 5, 31, 31), fill=K + (255,))
    return img, d


def window(d, x, y, r=3, c="#ffc84f"):
    d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=hexc("#5a3a22"))
    d.ellipse((x - r, y - r, x + r, y + r), fill=hexc(c))
    d.line((x, y - r, x, y + r), fill=hexc("#8a5a33"))
    d.point((x - 1, y - 1), fill=hexc("#fff6d0"))


img, d = shell("#d9a27c", "#b57d5e")   # burrow
d.rounded_rectangle((12, 14, 20, 29), 4, fill=hexc("#5a3a22")); d.rounded_rectangle((13, 15, 19, 29), 3, fill=hexc("#a8483c"))
d.point((18, 22), fill=hexc("#ffe19a"))
window(d, 6, 13); window(d, 26, 13)
d.rectangle((3, 21, 9, 23), fill=hexc("#7a4a25")); d.point([(4, 20), (6, 20), (8, 20)], fill=hexc("#6fbf73")); d.point([(5, 19), (7, 19)], fill=hexc("#ff7a6b"))
d.rectangle((23, 21, 29, 23), fill=hexc("#7a4a25")); d.point([(24, 20), (26, 20), (28, 20)], fill=hexc("#6fbf73")); d.point([(25, 19), (27, 19)], fill=hexc("#ffd873"))
d.line((10, 9, 22, 9), fill=hexc("#b57d5e")); d.rectangle((15, 8, 17, 11), fill=hexc("#ffd873"))
sprites["house0"] = img

for f in range(2):   # cap farm
    img, d = shell("#3f5a4a", "#2c4236")
    d.rectangle((2, 23, 29, 28), fill=hexc("#4a3328")); d.line((2, 23, 29, 23), fill=hexc("#6b4a34"))
    for x, h, c, cl in ((6, 9, "#5fd6b0", "#c4ffe6"), (13, 13, "#4fc09c", "#a8f5d8"), (20, 8, "#5fd6b0", "#c4ffe6"), (26, 12, "#4fc09c", "#a8f5d8")):
        yy = 23 - h + (f if x in (6, 26) else 1 - f)
        d.rectangle((x - 1, yy, x, 22), fill=hexc("#e8e0c8"))
        d.pieslice((x - 4, yy - 4, x + 3, yy + 5), 180, 360, fill=hexc(c), outline=K + (255,))
        d.point([(x - 2, yy - 1), (x + 1, yy - 2)], fill=hexc(cl))
    sprites[f"farm{f}"] = img

for f in range(2):   # forge
    img, d = shell("#6a5560", "#4a3945", "#7a7484", "#b5b0bd")
    d.rounded_rectangle((3, 10, 16, 29), 5, fill=hexc("#3a2c38"))
    d.rounded_rectangle((5, 14, 14, 29), 4, fill=hexc("#e0531f"))
    d.polygon([(6, 28), (8, 18 - f), (10, 23), (12, 17 + f), (14, 28)], fill=hexc("#ffb03a"))
    d.polygon([(8, 28), (10, 22 + f), (12, 28)], fill=hexc("#fff0a8"))
    d.rectangle((19, 21, 28, 23), fill=hexc("#9aa0b0")); d.line((19, 21, 28, 21), fill=hexc("#dfe3ec")); d.rectangle((22, 24, 25, 28), fill=hexc("#5a5f72")); d.line((20, 28, 27, 28), fill=hexc("#5a5f72"))
    hy = 12 if f else 17
    d.rectangle((21, hy, 26, hy + 3), fill=hexc("#c9cdd8"), outline=K + (255,)); d.line((27, hy + 1, 29, hy - 1), fill=hexc("#8a5a33"))
    if not f:
        d.point([(19, 18), (28, 17), (20, 15)], fill=hexc("#ffe19a"))
    sprites[f"forge{f}"] = img

for f in range(2):   # mole hall
    img, d = shell("#7d6a4a", "#5c4c33")
    d.ellipse((4, 9, 27, 34), fill=hexc("#2a1d18")); d.arc((4, 9, 27, 34), 180, 360, fill=hexc("#c79355"), width=2)
    d.rectangle((0, 29, 31, 31), fill=hexc("#5a3a22")); d.line((0, 29, 31, 29), fill=K + (255,))
    y = 17 + f
    d.ellipse((9, y, 22, y + 13), fill=hexc("#6a5a70")); d.ellipse((11, y + 5, 20, y + 12), fill=hexc("#8f7d96"))
    d.ellipse((13, y + 5, 18, y + 9), fill=hexc("#ff9a9a")); d.point((14, y + 6), fill=hexc("#ffd8d8"))
    d.point([(12, y + 4), (19, y + 4)], fill=hexc("#fff6d0"))
    d.rectangle((10, y - 1, 21, y + 1), fill=hexc("#f2b33d")); d.rectangle((14, y - 2, 17, y), fill=hexc("#fff6d0"))
    d.rectangle((0, 29, 31, 31), fill=hexc("#5a3a22")); d.line((0, 29, 31, 29), fill=K + (255,))
    sprites[f"moles{f}"] = img

for f in range(2):   # chiller
    img, d = shell("#4c6f8c", "#365069", "#6f9ab0", "#c4ecf5")
    d.ellipse((5, 7, 26, 28), fill=hexc("#203447"), outline=hexc("#b9d6e0"))
    for k in range(3):
        a = k * math.pi / 3 + (math.pi / 6 if f else 0)
        dx, dy = math.cos(a) * 8, math.sin(a) * 8
        d.line((15.5 - dx, 17.5 - dy, 15.5 + dx, 17.5 + dy), fill=hexc("#8fe8f5"), width=2)
    d.ellipse((13, 15, 18, 20), fill=hexc("#ffffff"))
    d.point([(3, 26), (28, 26), (3, 8), (28, 8)], fill=hexc("#ffffff"))
    sprites[f"chiller{f}"] = img

img, d = new(16, 16)   # lantern
d.line((8, 0, 8, 3), fill=hexc("#8a5a33")); d.line((5, 0, 11, 0), fill=hexc("#c79355"))
d.rounded_rectangle((3, 3, 12, 14), 3, fill=hexc("#c07a28"), outline=K + (255,)); d.rounded_rectangle((5, 5, 10, 12), 2, fill=hexc("#ffd873"))
d.rectangle((7, 6, 8, 11), fill=hexc("#ffffff"))
sprites["lantern"] = img

img, d = new(32, 32)   # broken overlay
for pts in (((6, 5), (11, 12), (8, 18), (14, 27)), ((25, 5), (20, 11), (24, 19), (19, 28)), ((11, 12), (20, 11)), ((24, 19), (30, 22))):
    d.line(pts, fill=K + (255,), width=2)
sprites["broken"] = img

# ---------------------------------------------------------------- characters
PAL = {'k': '#16101c', 'y': '#f2b33d', 'Y': '#c07a28', 'w': '#fff6d0', 's': '#f0b48a', 'S': '#c98562', 'b': '#3f8d9c', 'B': '#2a5a6b',
       'g': '#9aa0b0', 'G': '#5a5f72', 'r': '#d8483e', 'n': '#5a3a2c'}
BODY = """
................
.....kkkkk......
....kyyyyyk.....
...kyyyyyywk....
...kYyyyyywwk...
...kYYYYYYYk....
....ksssksk.....
.kkkksssssk.....
kggkrrrrrk......
kgGkbbbbbk......
kgGkbbbbbkk.....
kgGkBbbbssk.....
"""
LEGS = {"idle0": ".kkkBBbbbk\n...kBBkbbk\n...knnknnk\n...kkkkkkk", "run0": ".kkkBBbbbk\n..kBBk.kbbk\n..knnk.knnk\n..kkk...kkk",
        "run1": ".kkkBBbbbk\n....kBbbk\n....knnnk\n....kkkkk", "run2": ".kkkBBbbbk\n..kbbk.kBBk\n.knnk..knnk\n.kkk...kkk",
        "fly0": ".kkkBBbbbk\n..kBBkbbk\n..knkknnk\n...k..kk"}
for n, legs in LEGS.items():
    art("player_" + n, BODY.strip("\n") + "\n" + legs, PAL, 16)
im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); im.paste(sprites["player_idle0"].crop((0, 0, 16, 12)), (0, 1)); im.paste(sprites["player_idle0"].crop((0, 13, 16, 16)), (0, 13)); sprites["player_idle1"] = im

art("drill0", """
.kkkk.........
kGggkkkkkk....
kGggkgwgwgkkk.
kGggkGgGgGgwwk
kGggkgwgwgkkk.
kGggkkkkkk....
.kkkk.........
""", PAL)
art("drill1", """
.kkkk.........
kGggkkkkkk....
kGggkwgwggkkk.
kGggkgGgGgwgwk
kGggkwgwggkkk.
kGggkkkkkk....
.kkkk.........
""", PAL)

COATS = [("#c75b4a", "#f2d08a"), ("#6f9c52", "#8a5a33"), ("#8a6fc0", "#f2b33d"), ("#d8944a", "#4a3a5c")]
for i, (c, h) in enumerate(COATS):
    p = {'k': '#16101c', 'h': h, 's': '#f0b48a', 'c': c, 'n': '#4a3328'}
    top = ".kkkk.\nkhhhhk\nkhsssk\nksskkk\n.kcck.\nkcccck\nkcccck\n"
    art(f"cit{i}_0", top + ".knnk.", p, 6)
    art(f"cit{i}_1", top + "kn..nk", p, 6)

# ---------------------------------------------------------------- icons
def icon(name, rows, pal):
    art("ic_" + name, rows, pal)

icon("stone", """
..kkkkk...
.kwwggGk..
kwggggGGk.
kggggGGGGk
kggGGGGddk
kGGGGddddk
.kGGddddk.
..kkkkkk..
""", {'k': '#16101c', 'w': '#e0dde8', 'g': '#a9a4b5', 'G': '#837e90', 'd': '#5c5768'})
icon("iron", """
...kkkk...
.kkwyyok..
kwyyyyook.
kyyyyoooOk
kyyyoooOOk
koooooOOOk
.kooOOOOk.
..kkkkkk..
""", {'k': '#16101c', 'w': '#ffe8c0', 'y': '#ffb866', 'o': '#d9823b', 'O': '#94501f'})
icon("glow", """
....kk....
...kwpk...
..kwppvk..
.kwpppvvk.
.kppppvvk.
.kpppvvVk.
..kpvvVk..
...kvVk...
....kk....
""", {'k': '#16101c', 'w': '#ffffff', 'p': '#dfa8ff', 'v': '#b06cf0', 'V': '#7a3fb8'})
icon("hand", """
..kkkk....
.khhhhk...
.khsssk...
.ksskkk...
..kcck....
.kcccck...
kcccccck..
kccccccck.
.kkkkkkk..
""", {'k': '#16101c', 'h': '#f2d08a', 's': '#f0b48a', 'c': '#c75b4a'})
icon("food", """
..kkkkkk..
.kmmwmmMk.
kmwmmmwmMk
kmmmmmmmMk
.kkkeekkk.
...kedk...
...kedk...
...kkkk...
""", {'k': '#16101c', 'm': '#5fd6b0', 'w': '#e4fff5', 'M': '#3a9a7c', 'e': '#f5eed8', 'd': '#c4b896'})
icon("bed", """
kk........
kwk.......
kwkkkkkkk.
kwssrrrrrk
kwssrrrrRk
kwkkkkkkwk
kwk....kwk
kk......kk
""", {'k': '#16101c', 'w': '#b9793f', 's': '#fff6d0', 'r': '#d8483e', 'R': '#8f2a2e'})
icon("drill", """
kkkk......
kggkkkkk..
kggkgwgwkk
kGgkwgwgwk
kGGkgwgwkk
kGGkkkkk..
kkkk......
""", {'k': '#16101c', 'g': '#c9cdd8', 'G': '#5a5f72', 'w': '#fff6d0'})
icon("heart", """
.kk.kk.
kprkrrk
kwrrrrk
krrrrRk
.krrRk.
..kRk..
...k...
""", {'k': '#16101c', 'w': '#ffd0c8', 'p': '#ff9a8c', 'r': '#e0483e', 'R': '#9a2a30'})
icon("heart0", """
.kk.kk.
kggkggk
kgggggk
kgggggk
.kgggk.
..kgk..
...k...
""", {'k': '#16101c', 'g': '#3a3049'})
icon("nostaff", """
.kkkkkkkk.
kwwwwwwwwk
kwwkkkkwwk
kwwkwwkwwk
kwwwwkkwwk
kwwwkkwwwk
kwwwwwwwwk
kwwwkkwwwk
kwwwwwwwwk
.kkkkkkkk.
""", {'k': '#16101c', 'w': '#ffd873'})
icon("repair", """
.kkkkkkkk.
krrrkkrrrk
krrrkkrrrk
krrrkkrrrk
krrrkkrrrk
krrrkkrrrk
krrrrrrrrk
krrrkkrrrk
krrrrrrrrk
.kkkkkkkk.
""", {'k': '#16101c', 'r': '#ff7a5c'})

# mote used for lights
for r, n in ((64, "light"),):
    a = np.zeros((r * 2, r * 2, 4), np.uint8)
    yy, xx = np.mgrid[0:r * 2, 0:r * 2]
    dist = np.hypot(xx - r + 0.5, yy - r + 0.5) / r
    v = np.clip(1 - dist, 0, 1) ** 1.25 * 1.35
    a[..., :3] = (np.clip(v, 0, 1) * 255)[..., None]
    a[..., 3] = 255
    Image.fromarray(a).convert("RGB").save(OUT + "light.png")


# ---------------------------------------------------------------- pack atlas
def pack():
    W = 256
    items = sorted(sprites.items(), key=lambda kv: (-kv[1].height, -kv[1].width, kv[0]))
    x = y = rowh = 0
    pos = []
    for n, im in items:
        if x + im.width > W:
            x, y, rowh = 0, y + rowh + 1, 0
        pos.append((n, x, y, im)); rowh = max(rowh, im.height); x += im.width + 1
    sheet = Image.new("RGBA", (W, y + rowh), (0, 0, 0, 0))
    for n, x, y, im in pos:
        sheet.paste(im, (x, y))
    sheet.save(OUT + "atlas.png")
    open(OUT + "atlas_map", "w").write("\n".join(f"{n} {x} {y} {im.width} {im.height}" for n, x, y, im in pos))

pack()

# ---------------------------------------------------------------- dawn sky
W, H = 512, 192
stops = [(0, "#2b2a5c"), (0.35, "#7a4a86"), (0.6, "#e07a72"), (0.8, "#ffc07a"), (1, "#ffe9b0")]
sky = Image.new("RGB", (W, H))
bay = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
for y in range(H):
    for x in range(W):
        t = min(1, max(0, (y + bay[y % 4][x % 4] * 0.7 - 5) / H * 1.15))
        t = round(t * 12) / 12
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if t <= b:
                k = (t - a) / (b - a)
                c = tuple(int(p + (q - p) * k) for p, q in zip(hexc(ca)[:3], hexc(cb)[:3]))
                break
        sky.putpixel((x, y), c)
d = ImageDraw.Draw(sky)
d.ellipse((226, 96, 286, 156), fill=hexc("#fff6d0")[:3])
for layer, (col, amp, base) in enumerate((("#b0586e", 22, 136), ("#74405f", 16, 156), ("#3d2c4a", 9, 174))):
    ph = layer * 2.1
    for x in range(W):
        h = base - amp * (0.5 + 0.3 * math.sin(x * 0.021 + ph) + 0.2 * math.sin(x * 0.063 + ph * 2)) - (x * 7919 % 3 if layer else 0)
        d.line((x, h, x, H), fill=hexc(col)[:3])
for cx, cy, s in ((70, 40, 1), (180, 62, .7), (390, 34, 1.2), (460, 78, .7), (300, 24, .6)):
    for k in range(6):
        w = 26 * s
        d.ellipse((cx + (k - 3) * 9 * s - w / 2, cy - abs(k % 3 - 1) * 4 * s, cx + (k - 3) * 9 * s + w / 2, cy + 8 * s), fill=hexc("#f5a58a")[:3])
sky.save(OUT + "sky.png")

# ---------------------------------------------------------------- logo
L = {'U': "##..##|##..##|##..##|##..##|##..##|##..##|.####.", 'N': "##..##|###.##|###.##|######|##.###|##.###|##..##", 'D': "#####.|##..##|##..##|##..##|##..##|##..##|#####.",
     'E': "######|##....|##....|#####.|##....|##....|######", 'R': "#####.|##..##|##..##|#####.|####..|##.##.|##..##", 'M': "##...##|###.###|#######|##.#.##|##...##|##...##|##...##",
     'O': ".####.|##..##|##..##|##..##|##..##|##..##|.####.", 'S': ".#####|##....|##....|.####.|....##|....##|#####.", 'T': "######|..##..|..##..|..##..|..##..|..##..|..##.."}
S = 5
word = "UNDERMOST"
w = sum(len(L[c].split("|")[0]) * S + S for c in word) + 8
logo, d = new(w, 7 * S + 12)
mask = Image.new("L", logo.size, 0); md = ImageDraw.Draw(mask)
x = 4
for i, c in enumerate(word):
    for ry, row in enumerate(L[c].split("|")):
        for rx, ch in enumerate(row):
            if ch == '#':
                md.rectangle((x + rx * S, 3 + ry * S, x + rx * S + S - 1, 3 + ry * S + S - 1), fill=255)
    x += len(L[c].split("|")[0]) * S + S
m = np.array(mask) > 0
r = random.Random(3)
chip = np.zeros_like(m)
for _ in range(90):
    chip[r.randrange(m.shape[0]), r.randrange(m.shape[1])] = True
px = np.zeros((*m.shape, 4), np.uint8)
for dy in range(-2, 6):
    for dx in range(-2, 3):
        px[np.roll(np.roll(m, dy, 0), dx, 1)] = (*K, 255)
for dy in range(1, 4):
    px[np.roll(m, dy, 0)] = hexc("#7a2a1e")
grad = [hexc(c) for c in ("#fff0b8", "#ffe19a", "#ffc84f", "#ffa83a", "#ff8a30", "#ee6428", "#d04a26")]
for yy in range(m.shape[0]):
    c = grad[min(6, max(0, (yy - 3) // S))]
    px[yy][m[yy]] = c
top = m & ~np.roll(m, 1, 0)
px[top] = hexc("#ffffff")
px[chip & m] = hexc("#c0552a")
Image.fromarray(px).save(OUT + "logo.png")
print("ok", len(sprites))
