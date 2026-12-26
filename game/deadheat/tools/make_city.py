"""Paints Port Medusa. Run from the repo root with a Python that has numpy and Pillow: python game/deadheat/tools/make_city.py
Writes city.png (the ground), city_mask.png (one surface id per 8px cell) and city.json (buildings, props, lamps)."""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.getcwd())
from game.deadheat.citymap import *

random.seed(7)
rng = np.random.default_rng(7)
W, H = WORLD_W, WORLD_H
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def SegDist(p, q, pad):
    """Distance field to a segment, only in its bounding box: (slice, distances, along 0..length)."""
    x0, x1 = max(0, int(min(p[0], q[0]) - pad)), min(W, int(max(p[0], q[0]) + pad))
    y0, y1 = max(0, int(min(p[1], q[1]) - pad)), min(H, int(max(p[1], q[1]) + pad))
    sl = (slice(y0, y1), slice(x0, x1))
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy)
    along = ((xx[sl] - p[0]) * dx + (yy[sl] - p[1]) * dy) / length
    side = ((xx[sl] - p[0]) * -dy + (yy[sl] - p[1]) * dx) / length
    clamped = np.clip(along, 0, length)
    d = np.hypot(xx[sl] - (p[0] + dx / length * clamped), yy[sl] - (p[1] + dy / length * clamped))
    return sl, d, along, side, length


roadD = np.full((H, W), 999, np.float32)  # Distance outside the kerb. Negative on the road.
for a, b, w, _ in ROADS:
    sl, d, *_ = SegDist(NODES[a], NODES[b], 220)
    roadD[sl] = np.minimum(roadD[sl], d - w / 2)
for x0, y0 in [((2120, 1130), (2120, 1290)), ((2120, 1530), (2120, 1710)), ((3600, 670), (3600, 760)), ((3600, 1070), (3600, 1130)),
               ((1500, 1740), (1500, 1880)), ((1500, 2010), (1500, 2230)), ((3600, 1710), (3600, 1880)), ((3600, 2010), (3600, 2210)),
               ((210, 660), (330, 730)), ((840, 1060), (880, 1130))]:
    sl, d, *_ = SegDist(x0, y0, 220)
    roadD[sl] = np.minimum(roadD[sl], d - 42)

surf = np.full((H, W), S_PAVE, np.uint8)
base = np.zeros((H, W, 3), np.float32)


def Paint(mask, colour, sl=None):
    (base if sl is None else base[sl])[mask] = colour


noise = np.kron(rng.random((H // 4, W // 4), dtype=np.float32), np.ones((4, 4), np.float32))
fine = np.kron(rng.random((H // 2, W // 2), dtype=np.float32), np.ones((2, 2), np.float32))

# Lots: dark slabs behind the pavements.
Paint(np.ones((H, W), bool), (58, 58, 78))
slab = ((xx.astype(int) % 32) == 0) | ((yy.astype(int) % 32) == 0)
Paint(slab, (50, 50, 70))
Paint(fine > 0.97, (66, 66, 88))
# Pavement
pave = (roadD >= 0) & (roadD < 20)
Paint(pave, (98, 98, 122))
Paint(pave & (((xx.astype(int) % 16) == 0) | ((yy.astype(int) % 16) == 0)), (84, 84, 108))
Paint((roadD >= 0) & (roadD < 3), (136, 134, 152))
# Park
px, py, pw, ph = PARK
park = (xx >= px) & (xx < px + pw) & (yy >= py) & (yy < py + ph)
Paint(park, (44, 84, 74))
Paint(park & (noise > 0.8), (52, 98, 82))
Paint(park & (fine > 0.95), (74, 124, 92))
surf[park] = S_GRASS
# Yard
qx, qy, qw, qh = YARD
yard = (xx >= qx) & (xx < qx + qw) & (yy >= qy) & (yy < qy + qh)
Paint(yard, (74, 66, 72))
Paint(yard & (fine > 0.75), (90, 80, 84))
surf[yard] = S_CINDER
for ry in (836, 884, 948, 996):
    sleepers = yard & (abs(yy - ry) < 12) & ((xx.astype(int) % 16) < 6)
    Paint(sleepers, (82, 58, 52))
    Paint(yard & ((abs(yy - ry - 7) < 1.5) | (abs(yy - ry + 7) < 1.5)), (150, 150, 170))
# Roads
road = roadD < 0
Paint(road, (66, 68, 92))
Paint(road & (fine > 0.9), (72, 74, 100))
Paint(road & (fine < 0.04), (58, 60, 84))
surf[road] = S_ROAD
# Markings, kept off the junctions
nodeD = np.full((H, W), 999, np.float32)
for n, (nx, ny) in NODES.items():
    sl = (slice(max(0, ny - 200), ny + 200), slice(max(0, nx - 200), nx + 200))
    nodeD[sl] = np.minimum(nodeD[sl], np.maximum(abs(xx[sl] - nx), abs(yy[sl] - ny)))
for a, b, w, _ in ROADS:
    sl, d, along, side, length = SegDist(NODES[a], NODES[b], w)
    clear = nodeD[sl] > 84
    dash = (np.abs(side) < 1.6) & ((along % 40) < 20) & clear & (along > 0) & (along < length)
    Paint(dash, (196, 176, 128), sl)
    if w == MAJOR:
        edge = (np.abs(np.abs(side) - w / 2 + 8) < 1.2) & clear & (along > 0) & (along < length)
        Paint(edge, (120, 118, 134), sl)
    zebra = (nodeD[sl] > 66) & (nodeD[sl] < 82) & (d < w / 2 - 6) & ((np.floor(side / 7) % 2) == 0) & (along > 0) & (along < length)
    Paint(zebra, (164, 158, 158), sl)

# River, quays and bridges
rx, ry, rw, rh = RIVER
water = (yy >= ry) & (yy < ry + rh)
Paint(water, (28, 58, 86))
wave = np.sin(xx / 23 + np.sin(yy / 9) * 2) + np.sin(yy / 5.0 + xx / 61)
Paint(water & (wave > 1.35), (48, 92, 118))
Paint(water & (wave < -1.5), (22, 46, 74))
surf[water] = S_WATER
quay = ((yy >= ry - 14) & (yy < ry)) | ((yy >= ry + rh) & (yy < ry + rh + 14))
Paint(quay, (112, 106, 116))
Paint(quay & ((xx.astype(int) % 24) < 2), (84, 80, 94))
Paint((yy >= ry + rh - 1) & (yy < ry + rh + 2) | (yy >= ry - 3) & (yy < ry), (150, 144, 146))
surf[quay] = S_WALL


def Bridge(cx, y0, y1, w):
    deck = (abs(xx - cx) < w / 2) & (yy >= y0) & (yy < y1)
    Paint(deck, (72, 72, 94))
    Paint(deck & ((yy.astype(int) % 24) < 2), (58, 58, 80))
    Paint(deck & (abs(xx - cx) < 1.6) & ((yy.astype(int) % 40) < 20), (196, 176, 128))
    surf[deck] = S_BRIDGE
    rail = (abs(abs(xx - cx) - w / 2 - 5) < 5) & (yy >= y0) & (yy < y1)
    Paint(rail, (150, 100, 84))
    Paint(rail & ((yy.astype(int) % 24) < 5), (206, 160, 110))
    surf[rail] = S_WALL


Bridge(880, ry - 14, ry + rh + 14, 112)
Bridge(2840, ry - 14, ry + rh + 14, 112)
jx = 2120
Bridge(jx, ry - 14, ry + 40, 96)
Bridge(jx, ry + rh - 40, ry + rh + 14, 96)
gap = (abs(xx - jx) < 58) & (yy >= ry + 40) & (yy < ry + rh - 40)
surf[gap] = S_JUMP
for y0, sgn in ((ry + 10, 1), (ry + rh - 40, -1)):  # hazard-striped ramps
    ramp = (abs(xx - jx) < 46) & (yy >= y0) & (yy < y0 + 30)
    Paint(ramp, (226, 170, 66))
    Paint(ramp & (((xx - yy * sgn).astype(int) // 10) % 2 == 0), (58, 48, 58))
    surf[ramp] = S_RAMP
for sx in range(-46, 47, 12):  # splintered ends
    n = random.randint(4, 18)
    base[ry + 40:ry + 40 + n, jx + sx:jx + sx + 7] = (92, 74, 72)
    n = random.randint(4, 18)
    base[ry + rh - 40 - n:ry + rh - 40, jx + sx:jx + sx + 7] = (92, 74, 72)

# Shortcut surfaces
for key in ("PARK", "MARKET", "DRAIN"):
    cut = SHORTCUTS[key]
    pts = cut["path"]
    for i in range(len(pts) - 1):
        sl, d, along, side, length = SegDist(pts[i], pts[i + 1], 90)
        inside = d < cut["width"] / 2 + (noise[sl] - 0.5) * (10 if key == "PARK" else 0)
        if key == "PARK":
            Paint(inside, (110, 78, 62), sl)
            Paint(inside & (fine[sl] > 0.8), (92, 64, 54), sl)
            Paint(inside & (np.abs(np.abs(side) - 9) < 3), (80, 56, 50), sl)
        elif key == "MARKET":
            Paint(inside, (122, 104, 92), sl)
            Paint(inside & (yy[sl].astype(int) % 12 < 2), (92, 78, 74), sl)
            Paint(inside & (noise[sl] > 0.93), (130, 160, 176), sl)
        else:
            Paint(inside, (92, 104, 108), sl)
            Paint(inside & (np.abs(side) < 9 + noise[sl] * 6), (72, 132, 88), sl)
            Paint(inside & (yy[sl].astype(int) % 48 < 2), (70, 82, 90), sl)
        surf[sl][inside] = cut["surface"]

# Fences and viaducts
buildings, trees = [], []
draw_f = []
for x, y, w, h in FENCES:
    surf[y:y + h, x:x + w] = S_WALL
    base[y:y + h, x:x + w] = (70, 58, 62)
    base[y + 2:y + 4, x:x + w] = (128, 104, 92)
    if w > h:
        base[y:y + h, x:x + w][:, ::16] = (156, 130, 106)
    else:
        base[y:y + h, x:x + w][::16] = (156, 130, 106)
for x, y, w, h, height, style in WALLS:
    surf[y:y + h, x:x + w] = S_WALL
    # Split long runs so each piece sorts sensibly.
    step = 160
    if w > h:
        for sx in range(x, x + w, step):
            buildings.append([sx, y, min(step, x + w - sx), h, height, style])
    else:
        for sy in range(y, y + h, step):
            buildings.append([x, sy, w, min(step, y + h - sy), height, style])

# Buildings: landmarks first, then fill the blocks.
blocked = (roadD < 26) | park | yard | ((yy > ry - 18) & (yy < ry + rh + 18))
for x, y, w, h, *_ in WALLS:
    blocked[max(0, y - 24):y + h + 24, max(0, x - 24):x + w + 24] = True
for cut in SHORTCUTS.values():
    pts = [NODES[cut["ends"][0]]] + cut["path"] + [NODES[cut["ends"][1]]]
    for i in range(len(pts) - 1):
        sl, d, *_ = SegDist(pts[i], pts[i + 1], 90)
        blocked[sl] |= d < cut["width"] / 2 + 26
blocked[:12] = blocked[-12:] = True
blocked[:, :12] = blocked[:, -12:] = True
occ = blocked[::CELL, ::CELL].copy()
for i in range(CELL):
    occ |= blocked[i::CELL, ::CELL] | blocked[::CELL, i::CELL]

places = {}


def TryPlace(cx, cy, cw, ch, gapCells):
    if cx < 0 or cy < 0 or cx + cw > occ.shape[1] or cy + ch > occ.shape[0] or occ[cy:cy + ch, cx:cx + cw].any():
        return False
    occ[max(0, cy - gapCells):cy + ch + gapCells, max(0, cx - gapCells):cx + cw + gapCells] = True
    return True


for node, (name, short, side, neon) in PLACES.items():
    nx, ny = NODES[node]
    done = False
    for size in ((24, 18), (20, 16), (16, 14), (13, 11), (24, 8), (16, 8)):
        for dist in range(0, 26):
            for dx, dy in ((dist, 0), (0, dist), (dist, dist)):
                cx = (nx + side[0] * (70 + dx * 8)) // CELL - (size[0] if side[0] < 0 else 0)
                cy = (ny + side[1] * (70 + dy * 8)) // CELL - (size[1] if side[1] < 0 else 0)
                if TryPlace(cx, cy, *size, 4):
                    done = True
                    break
            if done:
                break
        if done:
            break
    if not done:
        print("NO ROOM FOR", node)
        continue
    b = [cx * CELL, cy * CELL, size[0] * CELL, size[1] * CELL, 0.26, "place:" + node]
    buildings.append(b)
    places[node] = b[:4]

sizes = [(26, 18), (18, 24), (22, 16), (16, 20), (18, 14), (14, 16), (13, 11), (10, 13), (10, 9), (18, 8), (12, 8), (8, 8)]
for size in sizes:
    for _ in range(5200):
        cx, cy = random.randrange(0, occ.shape[1] - size[0]), random.randrange(0, occ.shape[0] - size[1])
        if TryPlace(cx, cy, *size, 4):
            tall = random.choice((0.12, 0.15, 0.18, 0.22, 0.28)) if size[0] < 20 else random.choice((0.10, 0.13, 0.16))
            buildings.append([cx * CELL, cy * CELL, size[0] * CELL, size[1] * CELL, tall, random.choice(("brick", "slate", "stone", "plum"))])
for x, y, w, h, height, style in buildings:
    surf[y:y + h, x:x + w] = S_WALL if style == "viaduct" else S_BUILDING
    base[y:y + h, x:x + w] = (24, 24, 40)

# Trees in the park, clear of the track and gates
trackD = np.full((H, W), 999, np.float32)
pts = SHORTCUTS["PARK"]["path"]
for i in range(len(pts) - 1):
    sl, d, *_ = SegDist(pts[i], pts[i + 1], 200)
    trackD[sl] = np.minimum(trackD[sl], d)
for _ in range(1500):
    x, y = random.randrange(20, 1370), random.randrange(780, 1016)
    if trackD[y, x] > 62 and all(math.dist((x, y), t[:2]) > 52 for t in trees):
        trees.append([x, y, random.randint(17, 26)])
        surf[y - 4:y + 4, x - 4:x + 4] = S_WALL

# Wagons in the yard: solid, leaving a slalom
for x, y, w in ((3150, 824, 150), (3340, 872, 120), (3480, 936, 72), (3664, 872, 130), (3000, 936, 190), (3240, 984, 170), (3668, 984, 130)):
    buildings.append([x, y, w, 26, 0.06, "wagon"])
    surf[y:y + 26, x:x + w] = S_WALL

# Lamps on the kerbs
lamps = []
for a, b, w, _ in ROADS:
    p, q = NODES[a], NODES[b]
    length = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / length, (q[1] - p[1]) / length
    n = max(1, int(length // 170))
    for i in range(n):
        t = (i + 0.5) * length / n
        s = (w / 2 + 9) * (1 if i % 2 else -1)
        x, y = p[0] + ux * t - uy * s, p[1] + uy * t + ux * s
        if 0 < x < W and 0 < y < H and surf[int(y), int(x)] in (S_PAVE, S_WALL, S_BRIDGE):
            lamps.append([round(x), round(y)])
for x, y in ((330, 740), (860, 1050), (560, 800), (3560, 780), (3640, 1050), (1460, 1880), (1540, 2010), (3560, 1880), (3645, 2010),
             (1456, 1960), (1544, 1840), (2060, 1270), (2180, 1270), (2060, 1550), (2180, 1550)):
    lamps.append([x, y])

light = np.zeros((H, W), np.float32)
R = 150
ly, lx = np.mgrid[-R:R, -R:R]
pool = np.clip(1 - np.hypot(lx, ly) / R, 0, 1) ** 1.3
for x, y in lamps:
    x0, x1, y0, y1 = max(0, x - R), min(W, x + R), max(0, y - R), min(H, y + R)
    light[y0:y1, x0:x1] += pool[y0 - y + R:y1 - y + R, x0 - x + R:x1 - x + R]
neonL = np.zeros((H, W, 3), np.float32)
NC = {"amber": (1.0, .62, .2), "red": (1.0, .22, .32), "cyan": (.2, .9, .95)}
NR = 210
ly, lx = np.mgrid[-NR:NR, -NR:NR]
npool = np.clip(1 - np.hypot(lx, ly) / NR, 0, 1) ** 1.2
for node, (x, y, w, h) in places.items():
    nx, ny = NODES[node]
    cx, cy = int((x + w / 2 + nx) / 2), int((y + h / 2 + ny) / 2)
    x0, x1, y0, y1 = max(0, cx - NR), min(W, cx + NR), max(0, cy - NR), min(H, cy + NR)
    neonL[y0:y1, x0:x1] += npool[y0 - cy + NR:y1 - cy + NR, x0 - cx + NR:x1 - cx + NR, None] * np.array(NC[PLACES[node][3]])

bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16
dither = np.tile(bayer, (H // 4, W // 4))
LEVELS = 5
light = np.floor(np.clip(light, 0, 1) * LEVELS + dither) / LEVELS
neonL = np.floor(np.clip(neonL, 0, 1) * 4 + dither[..., None]) / 4
ambient = np.array((0.50, 0.55, 0.80), np.float32)
amber = np.array((1.05, 0.72, 0.34), np.float32)
out = base * (ambient + light[..., None] * amber * 0.85 + neonL * 0.55)
for x, y in lamps:
    out[max(0, y - 3):y + 3, max(0, x - 3):x + 3] = (30, 28, 40)
    out[max(0, y - 2):y + 2, max(0, x - 2):x + 2] = (255, 226, 160)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).quantize(200, method=Image.Quantize.FASTOCTREE, dither=0).save("game/deadheat/art/city.png", optimize=True)

# One surface id per cell. Anything solid in the cell's middle makes it solid.
cells = surf[CELL // 2::CELL, CELL // 2::CELL].copy()
cells[0] = cells[-1] = S_WALL
cells[:, 0] = cells[:, -1] = S_WALL
Image.fromarray(cells).save("game/deadheat/art/city_mask.png")

# Things to smash
props = []


def Prop(kind, x, y):
    props.append([kind, round(x), round(y)])


for x in range(330, 446, 18):
    Prop("board", x, 756)
for x in range(778, 926, 18):
    Prop("board", x, 1036)
for x in range(3544, 3656, 18):
    Prop("board", x, 796)
for x in range(3544, 3664, 18):
    Prop("board", x, 1036)
for i in range(26):
    y = 1800 + i * 14
    if not 1900 < y < 1990 or i % 3 == 0:
        Prop(random.choice(("crate", "crate", "barrel")), 1500 + random.choice((-1, 1)) * random.randint(16, 34), y)
for x in range(3562, 3640, 18):
    Prop("board", x, 1884)
    Prop("board", x, 2010)
for a, b, w, _ in ROADS:
    p, q = NODES[a], NODES[b]
    length = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / length, (q[1] - p[1]) / length
    t = 110
    while t < length - 110:
        s = (w / 2 + 14) * random.choice((-1, 1))
        x, y = p[0] + ux * t - uy * s, p[1] + uy * t + ux * s
        if 20 < x < W - 20 and 20 < y < H - 20 and surf[int(y), int(x)] == S_PAVE:
            Prop(random.choice(("bin", "bin", "hydrant", "paper", "crate", "mailbox")), x, y)
        t += random.randint(90, 230)
json.dump({"buildings": buildings, "trees": trees, "lamps": lamps, "props": props, "places": places}, open("game/deadheat/art/city.json", "w"))
print(len(buildings), "buildings", len(props), "props", len(trees), "trees", os.path.getsize("game/deadheat/art/city.png") // 1024, "KB")

# The folded paper map used by the notebook and the corner radar
paper = np.zeros((*cells.shape, 3), np.uint8)
paper[:] = (206, 186, 146)
ROADS_ON_PAPER = {S_ROAD: (246, 234, 204), S_BRIDGE: (246, 234, 204), S_RAMP: (214, 160, 90), S_JUMP: (150, 176, 180), S_WATER: (138, 166, 176),
                  S_BUILDING: (176, 152, 114), S_WALL: (122, 98, 80), S_GRASS: (168, 182, 132), S_MUD: (168, 182, 132), S_CINDER: (186, 172, 156),
                  S_MARKET: (190, 168, 128), S_DRAIN: (190, 168, 128)}
for surface, colour in ROADS_ON_PAPER.items():
    paper[cells == surface] = colour
Image.fromarray(paper).resize((240, 180), Image.Resampling.BOX).quantize(64, dither=0).save("game/deadheat/art/city_map.png")

# Window icon: a chequered magnifying glass
icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(icon)
d.line((40, 40, 58, 58), fill=(92, 58, 48, 255), width=10)
d.ellipse((4, 4, 48, 48), fill=(244, 172, 60, 255))
for y in range(10, 43):
    for x in range(10, 43):
        if (x - 26) ** 2 + (y - 26) ** 2 < 17 ** 2:
            icon.putpixel((x, y), (240, 226, 192, 255) if (x // 6 + y // 6) % 2 else (20, 23, 42, 255))
icon.save("game/deadheat/art/icon.png")
