"""Draws the course tiles, cliff walls and backgrounds into game/jellylinks/art. Needs numpy and Pillow.

    python game/jellylinks/tools/make_tiles.py [theme ...]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import BAYER, Color  # noqa: E402

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")
TAU = np.pi * 2

# Has to match coursemap.py: corners are NW, NE, SE, SW
SHAPES = [(0, 0, 0, 0), (1, 1, 0, 0), (0, 0, 1, 1), (1, 0, 0, 1), (0, 1, 1, 0),
          (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (0, 1, 1, 1), (1, 0, 1, 1), (1, 1, 0, 1), (1, 1, 1, 0)]
CELL = (64, 52)
LEVEL_PIXELS = 20

# Row order, which has to match coursebaker.py
ROWS = [("grass", 0, 0), ("grass", 0, 1), ("sand", 0, 0), ("ice", 0, 0), ("spring", 0, 0)]
ROWS += [("hazard", frame, 0) for frame in range(4)]
for kind in ("current", "boost"):
    for direction in "nswe":
        ROWS += [(kind + "_" + direction, frame, 0) for frame in range(4)]

THEMES = {
    "coral": {
        "grass": ("#86dca4", "#67c892"), "edge": "#c4f7cf", "dark": "#3f9d7c", "sand": ("#ffe2a0", "#f2c57a"),
        "hazard": ("#1f6fd0", "#3f9bee", "#8fd8ff"), "wall": ("#f08a8a", "#c75d78"), "wallDark": "#8d3f68", "band": "#ffc2a6",
        "sky": ("#0b2f5c", "#1377a0", "#46c6c4"), "hills": ("#0f5a86", "#0c4470", "#0a3158"), "rays": "#c8fff2",
    },
    "glacier": {
        "grass": ("#e2f2ff", "#c2dcf8"), "edge": "#ffffff", "dark": "#86a8dc", "sand": ("#d8cdf0", "#b9a9de"),
        "hazard": ("#20308c", "#3a55c4", "#8fb0ff"), "wall": ("#8898e8", "#5f6cc6"), "wallDark": "#3b3f92", "band": "#c6d4ff",
        "sky": ("#120f3a", "#2a2d7c", "#5a6fc8"), "hills": ("#2b2f80", "#201f62", "#161447"), "rays": "#9ff5e0",
    },
    "ember": {
        "grass": ("#a884a8", "#8f6b94"), "edge": "#d8b4cc", "dark": "#5c406c", "sand": ("#c9986a", "#a87650"),
        "hazard": ("#d8341c", "#ff7a22", "#ffe066"), "wall": ("#7a4660", "#57304e"), "wallDark": "#351c38", "band": "#ff8a3c",
        "sky": ("#1a0a1e", "#4a1430", "#a83428"), "hills": ("#5c1c30", "#3f1228", "#280b1e"), "rays": "#ffb060",
    },
}


def Hash(x, y, seed=0):
    value = np.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453
    return value - np.floor(value)


def Noise(x, y, seed=0):
    """Smooth noise from 0 to 1."""
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    top = Hash(ix, iy, seed) * (1 - fx) + Hash(ix + 1, iy, seed) * fx
    bottom = Hash(ix, iy + 1, seed) * (1 - fx) + Hash(ix + 1, iy + 1, seed) * fx
    return top * (1 - fy) + bottom * fy


def Surface(theme, kind, frame, checker, x, y):
    """Colour of the points x, y on a tile's top."""
    colors = THEMES[theme]
    base = np.zeros(x.shape + (3,))
    base[:] = Color(colors["grass"][checker])
    cx, cy = np.floor(x * 32) / 32, np.floor(y * 32) / 32
    speck = Hash(cx, cy, checker + 3)
    base[speck > 0.965] = Color(colors["edge"])
    base[speck < 0.05] = Color(colors["grass"][checker]) * 0.7 + Color(colors["dark"]) * 0.3
    bevel = True

    if kind == "sand":
        light, dark = (Color(c) for c in colors["sand"])
        ripple = np.sin((x * 1.1 + y * 0.8 + 0.12 * np.sin(y * TAU)) * TAU * 3)
        base = np.where((ripple > 0.45)[..., None], dark, light)
        base[speck > 0.95] = np.minimum(light + 0.1, 1)
    elif kind == "ice":
        streak = np.sin((x - y) * TAU * 1.0 + 0.6) + 0.35 * np.sin((x - y) * TAU * 3)
        base[:] = Color("#7fd4f7")
        base[streak > 0.55] = Color("#b4ecff")
        base[streak > 1.0] = Color("#f0fdff")
    elif kind == "hazard":
        low, mid, high = (Color(c) for c in colors["hazard"])
        t = frame / 4 * TAU
        wave = np.sin(x * TAU + np.sin(y * TAU + t) * 1.1) + np.sin(y * TAU + np.cos(x * TAU + t) * 1.2)
        base = np.where((wave > 0.35)[..., None], mid, low)
        base[wave > 1.45] = high
        bevel = False
    elif kind == "spring":
        r = np.hypot(x - 0.5, y - 0.5)
        for size, color in ((0.44, "#3a2d57"), (0.40, "#ff5d73"), (0.29, "#fff3d6"), (0.18, "#ff5d73"), (0.08, "#fff3d6")):
            base[r < size] = Color(color)
    elif "_" in kind:
        name, direction = kind.split("_")
        along = {"n": 1 - y, "s": y, "w": 1 - x, "e": x}[direction]
        across = np.abs((x if direction in "ns" else y) - 0.5)
        if name == "current":
            back, arrow, bright = "#2c86d8", "#6fc4f7", "#c8f1ff"
            repeat = 2
        else:
            back, arrow, bright = "#6a3a8c", "#ff9d2e", "#ffef8a"
            repeat = 2
        base[:] = Color(back)
        phase = (along * repeat + across * 1.5 - frame / 4) % 1.0
        base[(phase < 0.42) & (across < 0.40)] = Color(arrow)
        base[(phase < 0.42) & (phase > 0.27) & (across < 0.40)] = Color(bright)
        base[across > 0.44] = Color(bright if name == "boost" else arrow)
        bevel = False

    if bevel:
        base[(x < 0.035) | (y < 0.035)] = base[(x < 0.035) | (y < 0.035)] * 0.45 + Color(colors["edge"]) * 0.55
        base[(x > 0.965) | (y > 0.965)] = base[(x > 0.965) | (y > 0.965)] * 0.75 + Color(colors["dark"]) * 0.25
    return base


def Tile(theme, kind, frame, checker, shape):
    n = 300
    ys, xs = np.mgrid[0:n, 0:n]
    x, y = (xs.ravel() + 0.5) / n, (ys.ravel() + 0.5) / n
    order = np.argsort(x + y, kind="stable")    # Nearest to the camera last, so it wins
    x, y = x[order], y[order]
    nw, ne, se, sw = shape
    height = (nw * (1 - x) + ne * x) * (1 - y) + (sw * (1 - x) + se * x) * y
    slopeX = (ne - nw) * (1 - y) + (se - sw) * y
    slopeY = (sw - nw) * (1 - x) + (se - ne) * x
    color = Surface(theme, kind, frame, checker, x, y)
    light = 1 + 0.2 * slopeX - 0.13 * slopeY - 0.09 * np.abs(slopeX) * (slopeX < 0) + (0.02 * np.abs(slopeY))
    color = np.where((light > 1)[:, None], color + (1 - color) * (light - 1)[:, None] * 1.4, color * light[:, None] ** 1.3)
    px = np.clip(np.floor((x - y) * 32 + 32).astype(int), 0, CELL[0] - 1)
    py = np.clip(np.floor((x + y) * 16 - height * LEVEL_PIXELS + 20).astype(int), 0, CELL[1] - 1)
    cell = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    cell[py, px, :3] = np.clip(np.round(color * 28) / 28 * 255, 0, 255)
    cell[py, px, 3] = 255
    return cell


def Walls(theme):
    """Left and right cliff textures, 32 wide and 6 levels tall, then the ragged underside for each."""
    colors = THEMES[theme]
    tall, skirt = LEVEL_PIXELS * 8, 44
    sheet = np.zeros((tall + skirt, 64, 4), np.uint8)
    ys, xs = np.mgrid[0:tall + skirt, 0:32]
    for side in range(2):
        body = Color(colors["wall"][side])
        dark = Color(colors["wallDark"])
        fromBase = tall - 1 - ys    # 0 at height zero
        layer = np.floor(fromBase / LEVEL_PIXELS)
        inLayer = fromBase % LEVEL_PIXELS
        offset = (layer % 2) * 8
        block = np.floor((xs + offset) / 16)
        tone = 0.86 + 0.22 * Hash(block % 2 + side * 3, layer % 8, 5)
        color = body * tone[..., None]
        color[(inLayer < 1.5) | ((xs + offset) % 16 < 1)] = body * 0.4 + dark * 0.6
        color[inLayer > LEVEL_PIXELS - 2.5] = body * 0.5 + Color(colors["band"]) * 0.5
        grain = Hash(np.floor(xs / 2), np.floor(ys / 2), side + 9)
        color[grain > 0.93] = body * 0.72 + dark * 0.28
        if theme == "ember":
            crack = np.abs(Noise(xs / 32 * 4 % 4, ys / 9, 3) - 0.5) < 0.016
            color[crack] = Color("#ff8a3c")
        under = ys >= tall
        depth = (ys - tall) / skirt
        fade = np.clip(depth + BAYER[ys % 4, xs % 4] * 0.35, 0, 1)
        color[under] = (body * 0.55 + dark * 0.45)
        color[under & (fade > 0.3)] = dark
        color[under & (fade > 0.62)] = dark * 0.6
        length = 0.35 + 0.6 * np.abs(np.sin((xs[0] / 32) * np.pi * 2 + side)) * (0.6 + 0.4 * Hash(np.floor(xs[0] / 3), side, 2))
        alpha = ~under | (depth < length[None, :])
        x0 = side * 32
        sheet[:, x0:x0 + 32, :3] = np.clip(np.round(color * 28) / 28 * 255, 0, 255)
        sheet[:, x0:x0 + 32, 3] = alpha * 255
    return sheet


def Background(theme):
    colors = THEMES[theme]
    w, h = 720, 420
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    dither = BAYER[ys.astype(int) % 4, xs.astype(int) % 4]
    bottom, middle, top = (Color(c) for c in colors["sky"])
    t = ys / h + 0.05 * (Noise(xs / 160, ys / 90, 1) - 0.5)
    if theme == "ember":
        t = 1 - t   # Lit from the vents below
    t = np.floor(t * 14 + dither * 0.9) / 14
    t = np.clip(t, 0, 1)[..., None]
    image = np.where(t < 0.5, top + (middle - top) * t * 2, middle + (bottom - middle) * (t * 2 - 1))
    # Light from the surface, an aurora or heat haze
    ray = Noise(xs / 46 + ys / 130, ys * 0 + 1, 7) * Noise(xs / 17 + ys / 48, ys * 0 + 2, 8)
    reach = np.clip(1 - ys / (h * 0.85), 0, 1) if theme != "ember" else np.clip(ys / h - 0.35, 0, 1)
    if theme == "glacier":
        band = np.exp(-((ys - 90 - 34 * np.sin(xs / 95) - 18 * np.sin(xs / 41)) / 34) ** 2)
        ray, reach = band * (0.4 + 0.6 * Noise(xs / 11, ys * 0, 3)), 0.9
    strength = np.floor(np.clip(ray * reach * 0.9 + dither * 0.1, 0, 1) * 7) / 7 * 0.5
    image = image * (1 - strength[..., None]) + Color(colors["rays"]) * strength[..., None]
    # Layers of sea floor
    for i, color in enumerate(colors["hills"]):
        scale = 120 - i * 26
        ridge = h * (0.62 + i * 0.13) - 62 * Noise(xs / scale + i * 9, ys * 0 + i, 11) - 16 * Noise(xs / (scale / 4), ys * 0 + i, 12)
        if theme == "coral":
            stem = Noise(xs / 9 + i * 5, ys * 0 + i, 21)
            ridge = ridge - np.clip(stem - 0.62, 0, 1) * 150 * (0.6 + 0.4 * np.sin(xs / 2.5) ** 2)
        elif theme == "glacier":
            spike = np.abs(((xs / (52 - i * 9) + i * 0.37) % 1) - 0.5) * 2
            ridge = ridge - np.clip(1 - spike * 2.4, 0, 1) * 70 * Hash(np.floor(xs / (52 - i * 9) + i * 0.37), i, 4)
        else:
            cone = np.abs(((xs / (190 - i * 40) + i * 0.31) % 1) - 0.5) * 2
            ridge = ridge - np.clip(0.75 - cone, 0, 0.6) * 110
        inside = ys > ridge
        shade = Color(color)
        image[inside] = shade
        rim = inside & (ys < ridge + 2.5)
        image[rim] = shade * 0.75 + Color(colors["rays"]) * 0.25
        if theme == "ember":
            glow = inside & (np.abs(Noise(xs / 28, ys / 20, 31 + i) - 0.5) < 0.006)
            image[glow] = Color("#ff7a2a") * (0.5 + i * 0.12)
    image = np.round(image * 40) / 40
    return (np.clip(image, 0, 1) * 255).astype(np.uint8)


def MakeTheme(theme):
    sheet = np.zeros((len(ROWS) * CELL[1], len(SHAPES) * CELL[0], 4), np.uint8)
    for row, (kind, frame, checker) in enumerate(ROWS):
        for column, shape in enumerate(SHAPES):
            y, x = row * CELL[1], column * CELL[0]
            sheet[y:y + CELL[1], x:x + CELL[0]] = Tile(theme, kind, frame, checker, shape)
    Image.fromarray(sheet).save(os.path.join(ART, f"tiles_{theme}.png"), optimize=True)
    Image.fromarray(Walls(theme)).save(os.path.join(ART, f"walls_{theme}.png"), optimize=True)
    Image.fromarray(Background(theme)).save(os.path.join(ART, f"background_{theme}.png"), optimize=True)
    return theme


if __name__ == "__main__":
    with Pool(3) as pool:
        for name in pool.imap_unordered(MakeTheme, sys.argv[1:] or list(THEMES)):
            print("Finished", name)
