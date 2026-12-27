"""Renders every character and course object into game/jellylinks/art. Needs numpy and Pillow, which the game itself doesn't.

    python game/jellylinks/tools/make_sprites.py [sheet ...]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import *  # noqa: E402,F403

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")
TAU = np.pi * 2
INK = "#2b1b3d"

# body, frill, spots
SKINS = {
    "normal": ("#ffb03b", "#fff0c9", "#ff7d4d"),
    "spike": ("#a878f0", "#e8d9ff", "#6b3fc4"),
    "puff": ("#f4f7ff", "#bfe3ff", "#8fb8f5"),
    "dash": ("#c8ee45", "#fbffd0", "#5fae2e"),
    "anchor": ("#7f95b8", "#d5e2f2", "#47597d"),
    "whirl": ("#3fd3c6", "#d4fff4", "#158a95"),
}


def Sheet(cells, columns):
    h, w = cells[0].shape[:2]
    rows = (len(cells) + columns - 1) // columns
    sheet = np.zeros((rows * h, columns * w, 4), np.uint8)
    for i, cell in enumerate(cells):
        y, x = i // columns * h, i % columns * w
        sheet[y:y + h, x:x + w] = cell
    return sheet


def Save(name, array):
    Image.fromarray(array).save(os.path.join(ART, name + ".png"), optimize=True)
    print(f"{name}.png {array.shape[1]}x{array.shape[0]}")


# ---------------------------------------------------------------- Bloop
def BodyPaint(skin, blink=False, happy=False):
    """Colours a unit sphere. The face looks along +x and the bell's top is +z."""
    body, frill, spot = (Color(c) for c in SKINS[skin])
    ink, white, blush = Color(INK), Color("#ffffff"), Color("#ff6f7d")
    def Paint(d):
        d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        around = np.arctan2(d[:, 1], d[:, 0])
        color = np.tile(body, (len(d), 1))
        wave = -0.5 + 0.1 * np.sin(around * 7)
        color[d[:, 2] < wave] = frill
        color[d[:, 2] < wave - 0.3] = body * 0.6 + spot * 0.4
        for angle, z, size in ((0.9, 0.72, 0.17), (2.5, 0.66, 0.24), (4.2, 0.74, 0.2), (3.4, 0.15, 0.17), (5.2, 0.3, 0.14), (1.7, 0.2, 0.15)):
            flat = np.sqrt(1 - z * z)
            centre = np.array([np.cos(angle) * flat, np.sin(angle) * flat, z])
            color[np.linalg.norm(d - centre, axis=1) < size] = spot
        front = d[:, 0] > 0.2
        for side in (-1, 1):
            y, z = d[:, 1] - side * 0.31, d[:, 2] - 0.14
            if blink:
                color[front & (np.abs(y) < 0.16) & (np.abs(z + 0.02 - (0.9 * y * y if happy else -0.9 * y * y)) < 0.05)] = ink
            else:
                color[front & ((y / 0.155) ** 2 + (z / 0.27) ** 2 < 1)] = ink
                color[front & ((y / 0.085) ** 2 + ((z - 0.12) / 0.095) ** 2 < 1)] = white
            color[front & (((d[:, 1] - side * 0.62) / 0.14) ** 2 + ((d[:, 2] + 0.14) / 0.09) ** 2 < 1)] = blush
        mouth = (d[:, 1] / 0.13) ** 2 + ((d[:, 2] + 0.2) / (0.14 if happy else 0.07)) ** 2 < 1
        color[front & mouth & (d[:, 2] < -0.17)] = Color("#a02a4a")
        return color
    return Paint


def RollingBall(task):
    skin, heading, phase = task
    paint = BodyPaint(skin)
    radius = 0.24
    matrix = RotZ(heading) @ RotY(phase)
    parts = [Part(Ellipsoid((0, 0, 0), radius), paint, 0.6)]
    if skin == "spike":
        for i in range(14):
            z = 1 - (i + 0.5) / 7
            a = i * 2.39996
            tip = np.array([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z])
            if tip[0] < 0.55:
                parts.append(Part(Capsule(tip * 0.2, tip * 0.33, 0.045, 0.004), "#5a34ad"))
    return Render(parts, (32, 32), (16, 16), matrix=matrix, samples=4)


def Jellyfish(skin, blink=False, happy=False, sway=0.0, armUp=False):
    body, frill, spot = SKINS[skin]
    paint = BodyPaint(skin, blink, happy)
    centre = np.array([0, 0, 0.29])
    bell = Cut(Ellipsoid(centre, (0.25, 0.25, 0.24)), Box((0, 0, 0.0), (0.4, 0.4, 0.17)))
    parts = [Part(bell, lambda p: paint((p - centre) * np.array([1, 1, 1.1])), 0.6)]
    for i in range(9):
        a = i / 9 * TAU
        parts.append(Part(Ellipsoid((np.cos(a) * 0.2, np.sin(a) * 0.2, 0.165), (0.075, 0.075, 0.05)), frill))
    for i in range(6):
        a = i / 6 * TAU + 0.5
        x, y = np.cos(a) * 0.12, np.sin(a) * 0.12
        bend = np.sin(sway + i * 1.7) * 0.05
        parts.append(Part(Capsule((x, y, 0.16), (x * 1.35 + bend, y * 1.35 - bend, 0.03), 0.045, 0.028), spot))
    if armUp:
        for side in (-1, 1):
            parts.append(Part(Capsule((0.05, side * 0.2, 0.2), (0.12, side * 0.38, 0.36 + 0.04 * np.sin(sway)), 0.05, 0.035), body))
    if skin == "spike":
        for i in range(9):
            a = i / 9 * TAU
            tip = np.array([np.cos(a) * 0.75, np.sin(a) * 0.75, 0.66])
            if tip[0] < 0.4:
                parts.append(Part(Capsule(centre + tip * 0.2, centre + tip * 0.36, 0.045, 0.004), "#5a34ad"))
    return parts


def IdleBall(task):
    skin, heading, blink = task
    return Render(Jellyfish(skin, blink, sway=heading), (36, 36), (18, 27), matrix=RotZ(heading), samples=4)


def BigBloop(task):
    skin, blink, happy, sway, armUp, tilt = task
    matrix = RotZ(np.pi / 4 + tilt) @ RotY(-0.32)
    return Render(Jellyfish(skin, blink, happy, sway, armUp), (144, 128), (72, 104), scale=3.6, matrix=matrix, samples=2)


# ---------------------------------------------------------------- Enemies, all facing the camera
def Eyes(x, spread, z, size=0.055, angry=False, blink=False):
    parts = []
    for side in (-1, 1):
        parts.append(Part(Ellipsoid((x, side * spread, z), (size, size, size * (0.3 if blink else 1.35))), INK, 0.0))
        if not blink:
            parts.append(Part(Ellipsoid((x + size * 0.8, side * spread + 0.012, z + size * 0.6), size * 0.42), "#ffffff", 0, 1))
        if angry:
            parts.append(Part(Capsule((x + 0.04, side * (spread - 0.05), z + size * 1.1), (x + 0.03, side * (spread + 0.07), z + size * 2.2), 0.018), INK))
    return parts


def Clam(t):
    gape = 0.45 + 0.25 * np.sin(t)
    ridges = lambda a, b: (lambda p: np.where((np.sin(np.arctan2(p[:, 1], p[:, 0] + 0.35) * 16) > 0)[:, None], Color(a), Color(b)))
    lower = Both(Ellipsoid((0, 0, 0.14), (0.31, 0.33, 0.14)), lambda p: p[:, 2] - 0.15)
    upperBase = Both(Ellipsoid((0, 0, 0.14), (0.31, 0.33, 0.2)), Above(0.13))
    upper = Turned(upperBase, RotY(-gape), (-0.28, 0, 0.14))
    return [Part(lower, ridges("#ff8fa6", "#f0698c")), Part(upper, ridges("#ff9db0", "#f0698c")),
            Part(Ellipsoid((0.0, 0, 0.17), (0.2, 0.2, 0.13)), "#fff1dc")] + Eyes(0.17, 0.08, 0.23, 0.04)


def Crab(t):
    swing = np.sin(t)
    parts = [Part(Ellipsoid((0, 0, 0.22), (0.22, 0.29, 0.17)), "#f0503c", 0.6),
             Part(Ellipsoid((0.08, 0, 0.17), (0.17, 0.22, 0.12)), "#ffc08a")]
    for side in (-1, 1):
        lift = 0.05 * swing * side
        parts += [Part(Capsule((0.1, side * 0.24, 0.24), (0.2, side * 0.36, 0.32 + lift), 0.045), "#d63c38"),
                  Part(Cut(Ellipsoid((0.23, side * 0.38, 0.4 + lift), (0.09, 0.09, 0.12)),
                           Box((0.25, side * 0.38, 0.52 + lift), (0.2, 0.025, 0.1))), "#ff6a4d", 0.6)]
        for i in range(3):
            x = -0.14 + i * 0.13
            step = 0.04 * np.sin(t + i * 2.1 + side)
            parts.append(Part(Capsule((x, side * 0.2, 0.17), (x + step, side * 0.38, 0.03), 0.035, 0.022), "#c43238"))
        parts += [Part(Capsule((0.12, side * 0.09, 0.3), (0.15, side * 0.1, 0.46), 0.026), "#d63c38"),
                  Part(Ellipsoid((0.16, side * 0.1, 0.49), 0.068), "#ffffff"),
                  Part(Ellipsoid((0.205, side * 0.1, 0.5), (0.04, 0.036, 0.045)), INK, 0)]
    return parts


def Urchin(t):
    pulse = 1 + 0.06 * np.sin(t)
    parts = [Part(Ellipsoid((0, 0, 0.25), 0.2), "#7a45d6", 0.5)]
    for i in range(26):
        z = 1 - (i + 0.5) / 15
        a = i * 2.39996
        flat = np.sqrt(max(0, 1 - z * z))
        d = np.array([np.cos(a) * flat, np.sin(a) * flat, z])
        if d @ np.array([0.95, 0, 0.1]) > 0.72:
            continue
        parts.append(Part(Capsule(np.array([0, 0, 0.25]) + d * 0.15, np.array([0, 0, 0.25]) + d * 0.36 * pulse, 0.042, 0.004), "#b58bff" if i % 2 else "#4c2a9c"))
    return parts + Eyes(0.19, 0.08, 0.27, 0.05, angry=True)


def Puffer(t):
    size = 0.25 + 0.02 * np.sin(t)
    centre = (0, 0, 0.3 + 0.03 * np.sin(t))
    top, belly = Color("#4fc3e8"), Color("#fff6df")
    paint = lambda p: np.where((p[:, 2] < centre[2] - 0.02)[:, None], belly,
                               np.where((np.sin(p[:, 0] * 28) * np.sin(p[:, 1] * 28) > 0.55)[:, None], Color("#2588bd"), top))
    parts = [Part(Ellipsoid(centre, size), paint, 0.6)]
    for i in range(16):
        z = 1 - (i + 0.5) / 8
        a = i * 2.39996
        flat = np.sqrt(1 - z * z)
        d = np.array([np.cos(a) * flat, np.sin(a) * flat, z])
        if d[0] < 0.7:
            parts.append(Part(Capsule(np.array(centre) + d * size * 0.9, np.array(centre) + d * size * 1.25, 0.028, 0.004), "#fff6df"))
    for side in (-1, 1):
        flap = 0.07 * np.sin(t * 2)
        parts.append(Part(Ellipsoid((-0.02, side * 0.3, centre[2] + flap), (0.07, 0.1, 0.06)), "#ffcf4d"))
    parts.append(Part(Torus((size + 0.0, 0, centre[2] - 0.08), 0.03, 0.02, axis=0), "#ff8f8f"))
    return parts + Eyes(size * 0.86, 0.11, centre[2] + 0.06, 0.05)


def Eel(t):
    parts = []
    stripe = lambda i: "#d9f24a" if i % 2 else "#86c92f"
    previous = None
    for i in range(13):
        a = i / 12 * TAU * 1.05 + 2.6
        r = 0.2 - 0.003 * i
        point = np.array([np.cos(a) * r - 0.03, np.sin(a) * r, 0.08 + 0.012 * i + 0.012 * np.sin(t + i)])
        if previous is not None:
            parts.append(Part(Capsule(previous, point, 0.05 + 0.003 * i), stripe(i)))
        previous = point
    head = np.array([0.1, 0.0, 0.42 + 0.025 * np.sin(t)])
    parts += [Part(Capsule(previous, (0.0, 0.02, 0.3), 0.085, 0.09), "#86c92f"), Part(Capsule((0.0, 0.02, 0.3), head, 0.09, 0.11), "#d9f24a"),
              Part(Ellipsoid(head, (0.15, 0.13, 0.11)), "#d9f24a", 0.6)]
    for side in (-1, 1):
        parts.append(Part(Capsule(head + (-0.04, side * 0.08, 0.06), head + (-0.1, side * 0.17, 0.16 + 0.03 * np.sin(t * 2)), 0.035, 0.005), "#ffe23d", 0, 0.6))
    return parts + Eyes(head[0] + 0.115, 0.065, head[2] + 0.02, 0.042, angry=True)


def AnchorFish(t):
    z = 0.3 + 0.02 * np.sin(t)
    steel, dark = "#8ba3c9", "#5a6f99"
    parts = [Part(Ellipsoid((0, 0, z), (0.2, 0.24, 0.22)), steel, 0.9),
             Part(Ellipsoid((0.07, 0, z - 0.06), (0.16, 0.18, 0.15)), "#dbe7f7"),
             Part(Torus((-0.02, 0, z + 0.29), 0.07, 0.026, axis=0), dark, 0.8),
             Part(Capsule((-0.02, 0, z + 0.12), (-0.02, 0, z + 0.24), 0.035), dark, 0.8)]
    for side in (-1, 1):
        parts += [Part(Capsule((0, side * 0.1, 0.1), (0.02, side * 0.32, 0.17), 0.045), dark, 0.8),
                  Part(Capsule((0.02, side * 0.32, 0.17), (0.02, side * 0.35, 0.31), 0.06, 0.008), dark, 0.8)]
    return parts + Eyes(0.17, 0.09, z + 0.05, 0.045)


def Nautilus(t):
    z = 0.27 + 0.02 * np.sin(t)
    paint = lambda p: np.where((np.sin(np.arctan2(p[:, 2] - z - 0.03, p[:, 0] + 0.05) * 5 + np.hypot(p[:, 0] + 0.05, p[:, 2] - z) * 22) > 0.1)[:, None],
                               Color("#fff0d8"), Color("#e0632f"))
    parts = [Part(Ellipsoid((-0.06, 0, z + 0.05), (0.27, 0.17, 0.26)), paint, 0.7),
             Part(Ellipsoid((0.15, 0, z - 0.07), (0.14, 0.15, 0.13)), "#48cfc0")]
    for i in range(5):
        side = (i - 2) / 2
        parts.append(Part(Capsule((0.22, side * 0.09, z - 0.12), (0.33, side * 0.16 + 0.03 * np.sin(t + i), 0.05 + 0.02 * np.sin(t + i * 2)), 0.035, 0.018), "#2ba79f"))
    return parts + Eyes(0.255, 0.085, z - 0.02, 0.045)


ENEMIES = {"clam": Clam, "crab": Crab, "urchin": Urchin, "puffer": Puffer, "eel": Eel, "anchor": AnchorFish, "nautilus": Nautilus}


def EnemyFrame(task):
    name, frame = task
    return Render(ENEMIES[name](frame / 6 * TAU), (48, 48), (24, 36), matrix=RotZ(np.pi / 4), samples=3)


# ---------------------------------------------------------------- Things on the course
def Disc(size, origin, colors, frame, frames, radius):
    """A flat swirl lying on the ground."""
    w, h = size
    n = 3
    ys, xs = np.mgrid[0:h * n, 0:w * n]
    sx, sy = (xs + 0.5) / n - origin[0], (ys + 0.5) / n - origin[1]
    x, y = (sx / 32 + sy / 16) / 2, (sy / 16 - sx / 32) / 2
    r, a = np.hypot(x, y) / radius, np.arctan2(y, x)
    swirl = np.sin(a * 3 + r * 7 + frame / frames * TAU)
    image = np.zeros((h * n, w * n, 4))
    level = np.clip(((1 - r) * 0.62 + 0.24 * swirl + 0.16) * len(colors), 0, len(colors) - 1).astype(int)
    image[..., :3] = np.array([Color(c) for c in colors])[level]
    image[..., 3] = r < 1
    ring = (r > 0.86) & (r < 1)
    image[ring, :3] = Color(colors[-1])
    return Finish(image, n)


def Over(bottom, top):
    out = bottom.copy()
    mask = top[..., 3] > 0
    out[mask] = top[mask]
    return out


def HoleFrame(frame):
    pool = Disc((56, 64), (28, 46), ("#2a1c66", "#4b36a8", "#7a5cf0", "#ffe27a"), frame, 6, 0.36)
    wave = [np.array([0, 0.02 * np.sin(frame / 6 * TAU + i), 0]) for i in range(4)]
    flag = [Part(Capsule((0, 0, 0), (0, 0, 0.95), 0.022), "#fff6df")]
    for i in range(3):
        a, b = np.array([0.0 + i * 0.09, -i * 0.09, 0.84]), np.array([0.09 + i * 0.09, -0.09 - i * 0.09, 0.84 - 0.01 * i])
        flag.append(Part(Capsule(a + wave[i], b + wave[i + 1], 0.1 - i * 0.03, 0.07 - i * 0.03), "#ff5d73" if i % 2 == 0 else "#ff8593"))
    flag.append(Part(Ellipsoid((0, 0, 0.97), 0.045), "#ffe27a"))
    return Over(pool, Render(flag, (56, 64), (28, 46), samples=3))


def PortalFrame(task):
    which, frame = task
    colors = (("#5a1450", "#a82a86", "#f060b8", "#ffc8ec"), ("#0c3f5e", "#1580a8", "#3fd0e8", "#d0fbff"))[which]
    swirl = Disc((56, 40), (28, 24), colors, frame, 6, 0.36)
    ring = Render([Part(Torus((0, 0, 0.03), 0.34, 0.04), colors[2], 0.6)], (56, 40), (28, 24), samples=3)
    return Over(swirl, ring)


def PearlFrame(frame):
    paint = lambda p: Color("#fff3fb")
    z = 0.26 + 0.035 * np.sin(frame / 6 * TAU)
    glint = 0.09 * np.cos(frame / 6 * TAU)
    parts = [Part(Ellipsoid((0, 0, z), 0.135), lambda p: np.where((p[:, 2] < z - 0.03 + glint * 0.5)[:, None], Color("#f7b8e0"), Color("#fff3fb")), 1.0)]
    return Render(parts, (28, 32), (14, 24), samples=4)


def Bumper(squash):
    parts = [Part(Cylinder((0, 0, 0.13), 0.17, 0.13), "#c94f9a")]
    top = 0.3 - squash * 0.08
    parts.append(Part(Ellipsoid((0, 0, top), (0.29 + squash * 0.05, 0.29 + squash * 0.05, 0.13)), "#ff7fc4", 0.6))
    for i in range(10):
        a = i / 10 * TAU
        r = 0.25 + squash * 0.07
        parts.append(Part(Capsule((np.cos(a) * r, np.sin(a) * r, top), (np.cos(a) * (r + 0.06), np.sin(a) * (r + 0.06), top + 0.13 - squash * 0.08), 0.04, 0.045), "#ffe08a"))
    parts.append(Part(Ellipsoid((0, 0, top + 0.12), 0.09), "#ffffff" if squash else "#ffe08a", 0.6))
    return Render(parts, (48, 48), (24, 34), samples=3)


def Coral(theme):
    parts = []
    if theme == "coral":
        for a, b, r in (((0, 0, 0), (0, 0, 0.4), 0.1), ((0, 0, 0.3), (0.17, -0.1, 0.62), 0.07), ((0, 0, 0.22), (-0.15, 0.12, 0.58), 0.07),
                        ((0, 0, 0.4), (-0.02, -0.02, 0.86), 0.065), ((0.09, -0.05, 0.45), (0.24, -0.02, 0.6), 0.05), ((-0.08, 0.06, 0.4), (-0.02, 0.2, 0.62), 0.05)):
            parts.append(Part(Capsule(a, b, r, r * 0.8), "#ff7a59", 0.5))
            parts.append(Part(Ellipsoid(b, r * 0.95), "#ffd0a8", 0.5))
    elif theme == "glacier":
        for x, y, z, r in ((0, 0, 0.85, 0.15), (0.17, -0.1, 0.5, 0.1), (-0.12, 0.17, 0.58, 0.11), (0.1, 0.14, 0.38, 0.09)):
            parts.append(Part(Capsule((x * 0.6, y * 0.6, 0), (x, y, z), r, 0.015), "#a9dcff", 1.0))
    else:
        for x, y, z, r in ((0, 0, 0.6, 0.2), (0.17, -0.06, 0.35, 0.13), (-0.08, 0.17, 0.4, 0.13)):
            parts.append(Part(Cut(Capsule((x, y, 0), (x * 1.1, y * 1.1, z), r, r * 0.55), Ellipsoid((x * 1.1, y * 1.1, z + r * 0.6), r * 0.42)), "#6d4458", 0.2))
            parts.append(Part(Ellipsoid((x * 1.1, y * 1.1, z + r * 0.25), r * 0.38), "#ffb13b", 0, 1))
    return Render(parts, (48, 60), (24, 48), samples=3)


def Switch(down):
    top = 0.05 if down else 0.13
    return Render([Part(Cylinder((0, 0, 0.03), 0.33, 0.03), "#6b5a8a"),
                   Part(Cylinder((0, 0, top), 0.24, 0.05), "#58e08a" if down else "#ff4d5e", 0.8, 0.5 if down else 0.0),
                   Part(Cylinder((0, 0, top + 0.045), 0.1, 0.02), "#ffffff", 0, 0.6)], (56, 40), (28, 24), samples=3)


def Gate(theme):
    bars = {"coral": "#ffd45e", "glacier": "#8f9dff", "ember": "#ffa53d"}[theme]
    parts = [Part(Box((0, 0, 0.05), (0.49, 0.49, 0.05)), "#53436e"), Part(Box((0, 0, 0.46), (0.49, 0.49, 0.045)), bars, 0.7)]
    for x in (-0.4, 0, 0.4):
        for y in (-0.4, 0, 0.4):
            if max(abs(x), abs(y)) > 0.3:
                parts.append(Part(Capsule((x, y, 0.06), (x, y, 0.44), 0.07), bars, 0.7))
    parts.append(Part(Box((0, 0, 0.25), (0.36, 0.36, 0.18)), "#3a2d57"))
    return Render(parts, (68, 60), (34, 42), samples=3)


def Main():
    os.makedirs(ART, exist_ok=True)
    wanted = sys.argv[1:]
    def Want(name):
        return not wanted or name in wanted
    with Pool() as pool:
        if Want("bloop"):
            for skin in SKINS:
                Save(f"bloop_roll_{skin}", Sheet(pool.map(RollingBall, [(skin, h / 16 * TAU, p / 8 * TAU) for h in range(16) for p in range(8)]), 8))
                Save(f"bloop_idle_{skin}", Sheet(pool.map(IdleBall, [(skin, h / 16 * TAU, b) for h in range(16) for b in (False, True)]), 2))
        if Want("big"):
            poses = [("normal", False, False, 0, False, -0.25), ("normal", False, False, 1.6, False, -0.25), ("normal", True, False, 3.1, False, -0.25),
                     ("normal", True, True, 0, True, 0), ("normal", True, True, 2.2, True, 0.25), ("normal", True, False, 4, False, 0.6)]
            Save("bloop_big", Sheet(pool.map(BigBloop, poses), 6))
        if Want("enemies"):
            for name in ENEMIES:
                Save("enemy_" + name, Sheet(pool.map(EnemyFrame, [(name, f) for f in range(6)]), 6))
        if Want("things"):
            Save("hole", Sheet(pool.map(HoleFrame, range(6)), 6))
            Save("portal", Sheet(pool.map(PortalFrame, [(w, f) for w in range(2) for f in range(6)]), 6))
            Save("pearl", Sheet(pool.map(PearlFrame, range(6)), 6))
            Save("bumper", Sheet(pool.map(Bumper, (0, 1)), 2))
            Save("coral", Sheet(pool.map(Coral, ("coral", "glacier", "ember")), 3))
            Save("switch", Sheet(pool.map(Switch, (False, True)), 2))
            Save("gate", Sheet(pool.map(Gate, ("coral", "glacier", "ember")), 3))


if __name__ == "__main__":
    Main()
