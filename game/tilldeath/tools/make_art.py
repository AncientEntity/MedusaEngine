"""Generates every image in game/tilldeath/art. Run from the repo root: python game/tilldeath/tools/make_art.py (needs Pillow)."""
import math
import os
import random

from PIL import Image, ImageDraw

OUT = "game/tilldeath/art"
PALETTE = {
    "ink": "1a1228", "night": "2b1d3f", "violet": "43305e", "dusk": "6b4b82", "mauve": "a07aa4",
    "bone": "f4ead0", "boneD": "cdb592", "boneDD": "8d7468",
    "straw": "f0c050", "strawD": "b57a2c", "yellow": "ffe27a", "white": "fffaf0",
    "red": "d8453f", "redD": "7d2740", "orange": "ee7b30", "orangeD": "b44a24", "orangeL": "ffb15c",
    "green": "5fa04a", "greenL": "a8d45e", "greenD": "2f6448", "teal": "2b5a63", "tealL": "4c8c8f",
    "earth": "6d4534", "earthD": "4b2c39", "earthL": "96654a",
    "stone": "7c7c98", "stoneL": "b9c0d4", "stoneD": "4a4866",
    "ice": "a9dcea", "iceW": "eefaff", "iceD": "5f95bd",
    "pink": "e0718f", "pinkL": "ffb0b8", "pinkD": "983a68",
}
C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) + (255,) for k, v in PALETTE.items()}
CLEAR = (0, 0, 0, 0)


def New(w, h):
    return Image.new("RGBA", (w, h), CLEAR)


def Outline(image, color="ink"):
    """Adds a one pixel outline inside the existing canvas."""
    out = image.copy()
    src, dst = image.load(), out.load()
    w, h = image.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0 and any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3]
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                dst[x, y] = C[color]
    return out


def Ascii(rows, key):
    image = New(max(map(len, rows)), len(rows))
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in key:
                image.putpixel((x, y), C[key[char]])
    return image


def Save(image, name):
    image.save(f"{OUT}/{name}.png")


def Blob(image, cx, cy, rx, ry, ramp, ribs=0, light=(-0.45, -0.75)):
    """A shaded ellipse. ramp runs from dark to light; ribs carves vertical pumpkin segments."""
    pixels = image.load()
    for y in range(max(0, int(cy - ry)), min(image.height, int(cy + ry) + 2)):
        for x in range(max(0, int(cx - rx)), min(image.width, int(cx + rx) + 2)):
            nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = nx * nx + ny * ny
            if d > 1:
                continue
            nz = math.sqrt(1 - d)
            shade = nx * light[0] + ny * light[1] + nz * 0.55
            if ribs:
                width = math.sqrt(max(0.05, 1 - ny * ny))
                angle = math.asin(max(-1, min(1, nx / width)))
                groove = abs(math.cos(angle * ribs))
                shade += (groove - 0.62) * 0.75
            index = int((shade + 0.55) / 1.55 * len(ramp))
            pixels[x, y] = C[ramp[max(0, min(len(ramp) - 1, index))]]


# ----------------------------------------------------------------------------------------------- the farmer
SKULL = Ascii([".bbbbbbb.",
               "bbbbbbbbb",
               "bbbkkbbkk",
               "bbbkkbbkk",
               "sbbbbbkbb",
               ".sbbbbbb.",
               "..kbkbk.."], {"b": "bone", "s": "boneD", "k": "ink"})
SKULL_DEAD = Ascii([".bbbbbbb.",
                    "bbbbbbbbb",
                    "bkbkbkbkb",
                    "bbkbbbkbb",
                    "skbkbkbkb",
                    ".sbbbbbb.",
                    "..kbkbk.."], {"b": "bone", "s": "boneD", "k": "ink"})
HATS = {
    "straw": Ascii(["....yyyyy....",
                    "...yyyyyyy...",
                    "...rrrrrrr...",
                    "yyyyyyyyyyyyy",
                    ".ddddddddddd."], {"y": "straw", "r": "red", "d": "strawD"}),
    "top": Ascii(["...kkkkkkk...",
                  "...kvkkkkk...",
                  "...kvkkkkk...",
                  "...kvkkkkk...",
                  "...ppppppp...",
                  ".vvvvvvvvvvv."], {"k": "violet", "v": "dusk", "p": "pink"}),
    "crown": Ascii(["..w...y...p..",
                    ".www.yyy.ppp.",
                    "..wggygygpg..",
                    "..ggggggggg.."], {"w": "white", "y": "yellow", "p": "pink", "g": "green"}),
    "pumpkin": Ascii(["......gg.....",
                      "....oogloo...",
                      "...oOooOooo..",
                      "..ooOooOoooo.",
                      "..oddoddoddo."], {"g": "green", "l": "greenL", "o": "orange", "O": "orangeL", "d": "orangeD"}),
    "gold": Ascii(["...y..y..y...",
                   "...yy.y.yy...",
                   "...yyyryyy...",
                   "...ywyyyyy...",
                   "...sssssss..."], {"y": "yellow", "w": "white", "s": "strawD", "r": "red"}),
}
FRAMES = ["idle0", "idle1", "run0", "run1", "run2", "run3", "run4", "run5", "jump", "fall", "act", "dash"]
FRAME_W, FRAME_H = 24, 28


def FarmerFrame(name, hat):
    """Feet at the bottom middle of the frame; the outline uses the last row."""
    image = New(FRAME_W, FRAME_H)
    draw = ImageDraw.Draw(image)
    cx, foot = 11, FRAME_H - 2
    bob, lean, legs, arms = 0, 0, ((-2, 0), (2, 0)), ((-4, 2), (4, 2))
    if name == "idle1":
        bob, arms = 1, ((-4, 3), (4, 3))
    elif name.startswith("run"):
        phase = int(name[3]) / 6 * math.tau
        lean = 1
        bob = 1 if int(name[3]) % 3 == 0 else 0
        a, b = math.sin(phase), math.sin(phase + math.pi)
        legs = ((round(a * 4), round(min(0, -math.cos(phase) * 3))), (round(b * 4), round(min(0, math.cos(phase) * 3))))
        arms = ((round(b * 4) - 1, 1), (round(a * 4) + 1, 1))
    elif name == "jump":
        legs, arms = ((-3, -1), (3, -3)), ((-5, -2), (5, -3))
    elif name == "fall":
        legs, arms, bob = ((-3, -2), (2, -1)), ((-6, -4), (6, -4)), -1
    elif name == "act":
        bob, lean, legs, arms = 3, 2, ((-3, 0), (2, 0)), ((3, 3), (6, 4))
    elif name == "dash":
        lean, legs, arms, bob = 3, ((-7, -3), (-5, -1)), ((6, -1), (7, 0)), 1

    hip = foot - 4 + min(bob, 2)
    shoulder = hip - 4
    for x, y in legs:
        draw.line((cx + (1 if x > 0 else -1), hip + 1, cx + x, foot + y), fill=C["boneD" if x == legs[0][0] else "bone"])
        draw.line((cx + x, foot + y, cx + x + 1, foot + y), fill=C["bone"])
    draw.line((cx - 2 + lean, shoulder + 1, cx + arms[0][0], shoulder + 1 + arms[0][1]), fill=C["boneD"])
    draw.rectangle((cx - 2 + lean // 2, shoulder, cx + 2 + lean // 2, hip), fill=C["tealL"])
    draw.line((cx - 2 + lean // 2, hip, cx + 2 + lean // 2, hip), fill=C["teal"])
    draw.point((cx + lean // 2, shoulder), fill=C["bone"])
    draw.line((cx + 2 + lean, shoulder + 1, cx + arms[1][0], shoulder + 1 + arms[1][1]), fill=C["bone"])
    headX, headY = cx - 4 + lean, shoulder - 7
    image.alpha_composite(SKULL, (headX, headY))
    hatImage = HATS[hat]
    image.alpha_composite(hatImage, (max(0, headX - 2), headY - hatImage.height + 2))
    return Outline(image)


def Farmer():
    for hat in HATS:
        sheet = New(FRAME_W * len(FRAMES), FRAME_H)
        for i, name in enumerate(FRAMES):
            sheet.paste(FarmerFrame(name, hat), (i * FRAME_W, 0))
        Save(sheet, f"farmer_{hat}")
        icon = New(17, 10)
        icon.alpha_composite(HATS[hat], (2, 9 - HATS[hat].height))
        Save(Outline(icon), f"hat_{hat}")


# ----------------------------------------------------------------------------------------------- crops
CROP_W, CROP_H = 48, 148


def CropCanvas():
    return New(CROP_W, CROP_H)


def Pumpkin(stage):
    image = CropCanvas()
    draw = ImageDraw.Draw(image)
    cx, ground = CROP_W // 2, CROP_H
    if stage == 1:
        Blob(image, cx, ground - 5, 6, 4.2, ["greenD", "green", "green", "greenL"], 3)
        draw.line((cx, ground - 10, cx + 1, ground - 11), fill=C["greenD"])
        draw.line((cx - 9, ground - 2, cx - 6, ground - 4), fill=C["green"])
    elif stage == 2:
        Blob(image, cx, ground - 10, 11, 9.5, ["orangeD", "orange", "orange", "orangeL"], 3)
        draw.rectangle((cx - 1, ground - 22, cx + 1, ground - 19), fill=C["green"])
        draw.arc((cx - 17, ground - 14, cx - 7, ground - 2), 90, 250, fill=C["green"])
    else:
        Blob(image, cx, ground - 16, 17, 15.5, ["redD", "orangeD", "orange", "orange", "orangeL"], 4)
        draw.rectangle((cx - 1, ground - 36, cx + 2, ground - 31), fill=C["green"])
        draw.line((cx + 2, ground - 36, cx + 4, ground - 37), fill=C["greenL"])
        draw.arc((cx - 23, ground - 22, cx - 11, ground - 2), 80, 250, fill=C["green"])
        draw.ellipse((cx + 13, ground - 7, cx + 19, ground - 3), fill=C["green"])
        draw.line((cx - 9, ground - 27, cx - 6, ground - 29), fill=C["yellow"])
    return Outline(image)


def Leaf(draw, x, y, side, half=12):
    """A leaf with a flat, bright top, since the player stands on it."""
    draw.polygon([(x - half, y + 1), (x + half, y + 1), (x + half - 3, y + 4), (x, y + 6), (x - half + 3, y + 4)],
                 fill=C["green"])
    draw.line((x - half, y, x + half - 1, y), fill=C["greenL"])
    draw.line((x - half + 1, y + 1, x + half - 2, y + 1), fill=C["greenL"])
    draw.line((x - half + 4, y + 4, x + half - 4, y + 4), fill=C["greenD"])
    draw.line((x - side * 7, y + 3, x + side * 5, y + 3), fill=C["greenD"])


def Bean(stage):
    image = CropCanvas()
    draw = ImageDraw.Draw(image)
    cx, ground = CROP_W // 2, CROP_H
    height = (0, 46, 86, 127)[stage]
    for y in range(height):
        x = cx + math.sin(y / 9) * 2.2
        width = 2 if stage > 1 and y < height * 0.7 else 1
        for dx in range(-width + 1, width + 1):
            image.putpixel((round(x) + dx, ground - 1 - y), C["green" if dx < 1 else "greenD"])
        if y % 13 == 6:
            side = 1 if (y // 13) % 2 else -1
            draw.line((round(x), ground - y, round(x) + side * 4, ground - y - 3), fill=C["greenL"])
    for i in range(stage):
        Leaf(draw, cx + (7, -7, 7)[i], ground - (40, 80, 120)[i], 1 if i % 2 == 0 else -1)
    if stage == 3:
        for px, py in ((-6, 100), (6, 62), (-5, 24), (8, 92)):
            draw.line((cx + px, ground - py, cx + px, ground - py + 8), fill=C["straw"], width=2)
            draw.point((cx + px, ground - py + 1), fill=C["white"])
            draw.line((cx + px, ground - py - 1, cx, ground - py - 4), fill=C["greenD"])
    return Outline(image)


def Puffcap(stage):
    image = CropCanvas()
    draw = ImageDraw.Draw(image)
    cx, ground = CROP_W // 2, CROP_H
    top, half = (0, 8, 13, 18)[stage], (0, 7, 11, 16)[stage]
    stem = (0, 1, 2, 4)[stage]
    draw.rectangle((cx - stem, ground - top + 3, cx + stem, ground - 1), fill=C["bone"])
    draw.line((cx + stem, ground - top + 3, cx + stem, ground - 1), fill=C["boneD"])
    capHeight = (0, 5, 8, 11)[stage]
    pixels = image.load()
    for y in range(capHeight):
        t = 1 - y / capHeight
        w = half * math.sqrt(max(0.12, 1 - (t * 0.93) ** 2))
        for x in range(int(cx - w), int(cx + w) + 1):
            color = "pinkL" if y < 2 else "pinkD" if y >= capHeight - 2 else "pink"
            pixels[x, ground - top + y] = C[color]
    spots = {1: [(-2, 2)], 2: [(-5, 4), (3, 3)], 3: [(-9, 6), (-1, 3), (7, 5)]}[stage]
    for x, y in spots:
        draw.rectangle((cx + x, ground - top + y, cx + x + (2 if stage == 3 else 1), ground - top + y + 1), fill=C["white"])
    return Outline(image)


def Chilli(stage):
    image = CropCanvas()
    draw = ImageDraw.Draw(image)
    cx, ground = CROP_W // 2, CROP_H
    height = (0, 9, 16, 24)[stage]
    draw.line((cx, ground - 1, cx, ground - height), fill=C["greenD"])
    for i in range(stage + 1):
        y = ground - 3 - i * (height - 4) // max(1, stage)
        reach = 4 + stage + (stage - i)
        for side in (-1, 1):
            draw.polygon([(cx, y), (cx + side * reach // 2, y - 3), (cx + side * reach, y), (cx + side * reach // 2, y + 1)],
                         fill=C["green"])
            draw.line((cx + side, y - 1, cx + side * reach // 2, y - 3), fill=C["greenL"])
    if stage >= 2:
        color, tip = ("orange", "orangeL") if stage == 2 else ("red", "yellow")
        for x, y in ((-6, 13), (5, 10)) if stage == 2 else ((-8, 20), (7, 21), (-5, 10), (4, 11), (0, 26)):
            size = 3 if stage == 2 else 6
            draw.line((cx + x, ground - y, cx + x, ground - y + size), fill=C[color], width=2)
            draw.point((cx + x, ground - y + 1), fill=C[tip])
            draw.point((cx + x - 1, ground - y + size + 1), fill=C["redD" if stage == 3 else "orangeD"])
    return Outline(image)


GOLD = {"redD": "strawD", "orangeD": "strawD", "orange": "straw", "orangeL": "yellow", "pinkD": "strawD", "pink": "straw",
        "pinkL": "yellow", "red": "straw", "yellow": "white"}


GOLD_BEAN = {"green": "straw", "greenL": "yellow", "greenD": "strawD", "straw": "white"}


def Golden(image, kind):
    swap = {C[a]: C[b] for a, b in (GOLD_BEAN if kind == "B" else GOLD).items()}
    out = image.copy()
    out.putdata([swap.get(p, p) for p in image.getdata()])
    return out


def Crops():
    makers = {"P": Pumpkin, "B": Bean, "M": Puffcap, "H": Chilli}
    for kind, maker in makers.items():
        for stage in (1, 2, 3):
            image = maker(stage)
            Save(image, f"crop_{kind}{stage}")
            Save(Golden(image, kind), f"crop_{kind}{stage}g")
    seed = New(16, 8)
    draw = ImageDraw.Draw(seed)
    draw.ellipse((2, 3, 13, 11), fill=C["earthL"])
    draw.line((7, 3, 7, 1), fill=C["greenL"])
    draw.point((8, 1), fill=C["greenL"])
    Save(Outline(seed), "seedling")

    icons = {
        "P": ["....gg....", "...og.oo..", "..oOooOoo.", ".ooOooOooo", ".ooOooOooo", ".ooOooOood", "..ooooood.", "...dddd..."],
        "B": [".......g..", "..gLg.g...", ".gLLLgg...", "..ggg.g...", "....g.gLg.", ".....ggLLg", "....g..gg.", "....g....."],
        "M": ["...pppp...", "..PwwPPp..", ".PPwwPPPp.", ".PPPPPwwpp", ".dddddddd.", "...bbbs...", "...bbbs...", "...bbbs..."],
        "H": [".......gg.", "......gG..", ".....rrr..", "....rRrr..", "...rRrrd..", "..rRrrd...", ".rrrdd....", "..dd......"],
    }
    key = {"g": "green", "G": "greenL", "L": "greenL", "o": "orange", "O": "orangeL", "d": "redD", "p": "pinkD", "P": "pink",
           "w": "white", "b": "bone", "s": "boneD", "r": "red", "R": "orangeL"}
    for kind, rows in icons.items():
        image = New(12, 10)
        image.alpha_composite(Ascii(rows, key), (1, 1))
        image = Outline(image)
        Save(image, f"icon_{kind}")
        Save(Golden(image, kind), f"icon_{kind}g")


# ----------------------------------------------------------------------------------------------- tiles
SEASON_EARTH = [("earth", "earthD", "earthL"), ("earth", "earthD", "earthL"), ("earthD", "violet", "earth"),
                ("stoneD", "violet", "stone")]
SEASON_GRASS = [("green", "greenL", "greenD"), ("straw", "yellow", "strawD"), ("orange", "orangeL", "orangeD"),
                ("iceW", "white", "ice")]
TILE_NAMES = ["fill0", "fill1", "fill2", "fill3", "top0", "top1", "top2", "soil", "plank", "crumble", "ice", "thornUp",
              "thornDown", "thornLeft", "thornRight"]


def Tiles(season):
    rng = random.Random(40 + season)
    base, dark, light = SEASON_EARTH[season]
    grass, grassL, grassD = SEASON_GRASS[season]
    sheet = New(16 * len(TILE_NAMES), 22)      # Each tile starts at y=6, leaving room for grass above it.

    def Fill():
        image = Image.new("RGBA", (16, 16), C[base])
        draw = ImageDraw.Draw(image)
        for _ in range(5):
            x, y = rng.randrange(15), rng.randrange(15)
            draw.line((x, y, min(15, x + rng.randint(1, 3)), y), fill=C[dark])
        for _ in range(2):
            draw.point((rng.randrange(16), rng.randrange(16)), fill=C[light])
        return image

    def Bone(image):
        draw = ImageDraw.Draw(image)
        draw.line((4, 10, 10, 6), fill=C["boneD"])
        for x, y in ((3, 10), (4, 11), (10, 5), (11, 6)):
            draw.point((x, y), fill=C["bone"])

    def Pebble(image):
        ImageDraw.Draw(image).rectangle((5, 6, 9, 9), fill=C["stone"])
        ImageDraw.Draw(image).line((5, 6, 8, 6), fill=C["stoneL"])

    for i, name in enumerate(TILE_NAMES):
        tile = New(16, 22)
        draw = ImageDraw.Draw(tile)
        if name.startswith("fill"):
            body = Fill()
            if name == "fill2":
                Bone(body)
            if name == "fill3":
                Pebble(body)
            tile.paste(body, (0, 6))
        elif name.startswith("top"):
            tile.paste(Fill(), (0, 6))
            for x in range(16):
                depth = 4 + (x * 7 + int(name[3]) * 5) % 3
                draw.line((x, 6, x, 6 + depth), fill=C[grass])
                draw.point((x, 6 + depth), fill=C[grassD])
                draw.point((x, 6), fill=C[grassL])
            if season < 3:
                for _ in range(5):
                    x = rng.randrange(1, 15)
                    height = rng.randint(1, 3)
                    draw.line((x, 6, x + rng.choice((-1, 0, 1)), 6 - height), fill=C[rng.choice((grass, grassL))])
            else:
                draw.ellipse((3, 4, 11, 8), fill=C[grass])
        elif name == "soil":
            tile.paste(Fill(), (0, 6))
            draw.rectangle((0, 6, 15, 12), fill=C["ink"])
            draw.rectangle((1, 7, 14, 11), fill=C["earthD"] if season < 2 else C["night"])
            for x in range(1, 15, 4):
                draw.line((x, 6, x + 2, 6), fill=C["earthL"])
                draw.line((x + 1, 7, x + 2, 7), fill=C["earth"])
            draw.line((0, 13, 15, 13), fill=C["boneD"])
            draw.line((0, 14, 15, 14), fill=C["bone"])
            draw.line((0, 15, 15, 15), fill=C["boneDD"])
        elif name == "plank":
            draw.rectangle((0, 6, 15, 10), fill=C["earthL"])
            draw.line((0, 6, 15, 6), fill=C["boneD"])
            draw.line((0, 10, 15, 10), fill=C["earthD"])
            draw.line((2, 8, 8, 8), fill=C["earth"])
            draw.rectangle((0, 11, 15, 11), fill=C["ink"])
        elif name == "crumble":
            draw.rectangle((0, 6, 15, 15), fill=C[base])
            draw.line((0, 6, 15, 6), fill=C[light])
            for x, y in ((3, 8), (4, 9), (4, 10), (5, 11), (10, 7), (10, 8), (11, 9), (12, 10), (8, 12), (7, 13), (1, 13)):
                draw.point((x, y), fill=C["ink"])
            for x in range(16):
                if (x * 5) % 7 < 3:
                    draw.line((x, 14, x, 15), fill=CLEAR)
            draw.line((0, 6, 0, 13), fill=C["ink"])
            draw.line((15, 6, 15, 13), fill=C["ink"])
        elif name == "ice":
            draw.rectangle((0, 6, 15, 21), fill=C["iceD"])
            draw.rectangle((0, 6, 15, 12), fill=C["ice"])
            draw.line((0, 6, 15, 6), fill=C["white"])
            draw.line((3, 11, 7, 7), fill=C["iceW"])
            draw.line((5, 11, 9, 7), fill=C["iceW"])
            draw.line((9, 18, 12, 15), fill=C["ice"])
        else:
            thorn = New(16, 16)
            pen = ImageDraw.Draw(thorn)
            for x, height in ((2, 8), (6, 12), (10, 9), (13, 11)):
                pen.polygon([(x - 2, 15), (x + 2, 15), (x, 15 - height)], fill=C["pinkD"])
                pen.line((x, 15 - height, x - 1, 15), fill=C["pink"])
                pen.point((x, 15 - height), fill=C["white"])
            pen.line((0, 14, 15, 13), fill=C["redD"])
            pen.line((0, 15, 15, 15), fill=C["redD"])
            thorn = Outline(thorn)
            rotation = {"thornUp": 0, "thornDown": 180, "thornLeft": 90, "thornRight": 270}[name]
            tile.paste(thorn.rotate(rotation), (0, 6))
        sheet.paste(tile, (i * 16, 0))
    Save(sheet, f"tiles{season}")


# ----------------------------------------------------------------------------------------------- things in the field
def Props():
    grave = New(20, 24)
    draw = ImageDraw.Draw(grave)
    draw.rounded_rectangle((3, 4, 16, 26), 6, fill=C["stone"])
    draw.line((4, 9, 4, 22), fill=C["stoneL"])
    draw.arc((3, 4, 16, 17), 180, 270, fill=C["stoneL"])
    for y in (10, 13):
        draw.line((8, y, 12, y), fill=C["stoneD"])
    draw.line((10, 8, 10, 16), fill=C["stoneD"])
    draw.ellipse((0, 20, 19, 28), fill=C["earthL"])
    Save(Outline(grave), "grave")

    cart = New(40, 32)
    draw = ImageDraw.Draw(cart)
    draw.polygon([(4, 10), (34, 10), (31, 22), (7, 22)], fill=C["earthL"])
    for y in (13, 17):
        draw.line((6, y, 33, y), fill=C["earth"])
    draw.line((4, 10, 34, 10), fill=C["boneD"])
    draw.line((34, 14, 39, 11), fill=C["earthL"], width=2)
    for x in (12, 26):
        draw.ellipse((x - 5, 20, x + 5, 30), fill=C["earthD"])
        draw.ellipse((x - 3, 22, x + 3, 28), fill=C["boneD"])
        draw.line((x, 21, x, 29), fill=C["earthD"])
        draw.line((x - 4, 25, x + 4, 25), fill=C["earthD"])
    Save(Outline(cart), "cart")

    bell = New(16, 22)
    draw = ImageDraw.Draw(bell)
    draw.line((3, 21, 3, 2), fill=C["earthL"], width=2)
    draw.line((3, 2, 12, 2), fill=C["earthL"], width=2)
    draw.polygon([(8, 11), (13, 11), (12, 5), (9, 5)], fill=C["straw"])
    draw.line((9, 5, 8, 10), fill=C["yellow"])
    draw.point((10, 13), fill=C["strawD"])
    Save(Outline(bell), "bell")

    scythe = New(26, 26)
    draw = ImageDraw.Draw(scythe)
    draw.line((5, 21, 19, 6), fill=C["earthL"], width=2)
    draw.pieslice((3, 1, 23, 21), 190, 320, fill=C["stoneL"])
    draw.pieslice((4, 5, 22, 25), 180, 330, fill=CLEAR)
    draw.line((5, 21, 19, 6), fill=C["earthL"], width=2)
    draw.arc((3, 1, 23, 21), 195, 315, fill=C["white"])
    scythe = Outline(scythe)
    sheet = New(26 * 8, 26)
    for i in range(8):
        sheet.paste(scythe.rotate(-45 * i, Image.NEAREST), (26 * i, 0))
    Save(sheet, "scythe")

    sheet = New(26 * 4, 20)
    for i, wing in enumerate((-7, -3, 4, -1)):
        crow = New(26, 20)
        draw = ImageDraw.Draw(crow)
        draw.ellipse((6, 7, 18, 14), fill=C["violet"])
        draw.ellipse((15, 5, 21, 11), fill=C["violet"])
        draw.polygon([(21, 8), (24, 9), (21, 10)], fill=C["straw"])
        draw.polygon([(7, 10), (1, 8), (1, 13)], fill=C["night"])
        draw.polygon([(9, 9), (15, 9), (8, 10 + wing)], fill=C["dusk"])
        draw.point((19, 7), fill=C["red"])
        draw.line((8, 8, 15, 8), fill=C["dusk"])
        sheet.paste(Outline(crow), (26 * i, 0))
    Save(sheet, "crow")

    coin = Ascii(["..yyyy..", ".ywyyyd.", "ywybbyyd", "ywybbyyd", "yyybbyyd", "yyyyyyyd", ".yyyyyd.", "..dddd.."],
                 {"y": "straw", "w": "white", "d": "strawD", "b": "strawD"})
    image = New(10, 10)
    image.alpha_composite(coin, (1, 1))
    Save(Outline(image), "coin")

    moon = Ascii([".bbbbb.", "bbbbbbb", "bkkbkkb", "bkkbkkb", "bbbkbbb", ".bbbbb.", ".bkbkb."], {"b": "bone", "k": "ink"})
    image = New(9, 9)
    image.alpha_composite(moon, (1, 1))
    full = Outline(image)
    Save(full, "day_left")
    spent = image.copy()
    spent.putdata([(C["dusk"] if p == C["bone"] else C["night"] if p[3] else p) for p in image.getdata()])
    Save(Outline(spent), "day_spent")

    star = Ascii(["....y....", "....y....", "...ywy...", "yyywyyyyy", ".yyyyyyd.", "..yyyyd..", "..yyyyd..", ".yyd.yyd.", ".yd...yd."],
                 {"y": "straw", "w": "white", "d": "strawD"})
    image = New(11, 11)
    image.alpha_composite(star, (1, 1))
    Save(Outline(image), "star")
    empty = image.copy()
    empty.putdata([(C["violet"] if p[3] else p) for p in image.getdata()])
    Save(Outline(empty), "star_empty")

    lock = Ascii(["..sss..", ".s...s.", ".s...s.", "yyyyyyy", "yyykyyy", "yyykyyd", "yyyyydd"], {"s": "stoneL", "y": "straw", "k": "ink", "d": "strawD"})
    image = New(9, 9)
    image.alpha_composite(lock, (1, 1))
    Save(Outline(image), "lock")

    # Death debris and generic effects
    image = New(11, 9)
    image.alpha_composite(SKULL_DEAD, (1, 1))
    Save(Outline(image), "bit_skull")
    image = New(11, 5)
    draw = ImageDraw.Draw(image)
    draw.line((2, 2, 8, 2), fill=C["bone"])
    for x in (1, 9):
        draw.line((x, 1, x, 3), fill=C["bone"])
    Save(Outline(image), "bit_bone")
    for name, color in (("leaf_green", "greenL"), ("leaf_gold", "yellow"), ("leaf_red", "orange"), ("leaf_snow", "white")):
        image = New(5, 4)
        draw = ImageDraw.Draw(image)
        if name == "leaf_snow":
            draw.rectangle((1, 1, 2, 2), fill=C[color])
        else:
            draw.line((0, 2, 3, 1), fill=C[color])
            draw.line((1, 3, 3, 2), fill=C[color])
        Save(image, name)


def Reaper():
    """The landlord. 72x84, three frames: idle, blink, talk."""
    sheet = New(72 * 3, 84)
    for frame in range(3):
        image = New(72, 84)
        draw = ImageDraw.Draw(image)
        draw.line((62, 83, 60, 8), fill=C["earthL"], width=3)
        draw.pieslice((14, 0, 70, 44), 215, 318, fill=C["stoneL"])
        draw.pieslice((10, 7, 74, 60), 205, 325, fill=CLEAR)
        draw.line((62, 83, 60, 6), fill=C["earthL"], width=3)
        draw.arc((14, 0, 70, 44), 218, 312, fill=C["white"])
        draw.polygon([(6, 83), (12, 52), (24, 42), (46, 42), (58, 52), (66, 83)], fill=C["violet"])
        draw.polygon([(16, 83), (22, 56), (30, 83)], fill=C["night"])
        draw.polygon([(44, 83), (50, 58), (54, 83)], fill=C["night"])
        draw.ellipse((14, 14, 56, 60), fill=C["violet"])
        draw.polygon([(20, 26), (36, 8), (46, 20)], fill=C["violet"])
        draw.arc((14, 14, 56, 60), 150, 280, fill=C["dusk"], width=2)
        draw.ellipse((20, 22, 52, 58), fill=C["ink"])
        draw.ellipse((24, 24, 50, 48), fill=C["bone"])
        draw.rectangle((29, 44, 46, 53 + (2 if frame == 2 else 0)), fill=C["bone"])
        draw.arc((24, 24, 50, 48), 90, 200, fill=C["boneD"], width=2)
        if frame == 1:
            draw.line((28, 38, 35, 38), fill=C["ink"], width=2)
            draw.line((40, 38, 47, 38), fill=C["ink"], width=2)
        else:
            draw.ellipse((27, 33, 35, 42), fill=C["ink"])
            draw.ellipse((39, 33, 47, 42), fill=C["ink"])
            draw.rectangle((31, 37, 32, 38), fill=C["orange"])
            draw.rectangle((43, 37, 44, 38), fill=C["orange"])
        draw.polygon([(36, 46), (38, 43), (39, 46)], fill=C["ink"])
        for x in range(31, 46, 3):
            draw.line((x, 49, x, 52), fill=C["ink"])
        if frame == 2:
            draw.line((30, 52, 45, 52), fill=C["ink"], width=2)
        draw.line((45, 51, 57, 47), fill=C["straw"])
        draw.line((57, 47, 59, 44), fill=C["strawD"])
        draw.ellipse((56, 58, 66, 66), fill=C["bone"])
        for y in (60, 62, 64):
            draw.line((57, y, 64, y), fill=C["boneD"])
        # A farmer's straw hat over the hood
        draw.ellipse((8, 18, 62, 28), fill=C["straw"])
        draw.ellipse((22, 5, 48, 26), fill=C["straw"])
        draw.rectangle((22, 17, 48, 20), fill=C["redD"])
        draw.arc((8, 18, 62, 28), 0, 180, fill=C["strawD"], width=2)
        draw.arc((22, 5, 48, 26), 190, 270, fill=C["yellow"])
        sheet.paste(Outline(image), (72 * frame, 0))
    Save(sheet, "reaper")


# ----------------------------------------------------------------------------------------------- skies
SKY_W, SKY_H = 496, 278
SKIES = [   # Bands from top to bottom, far hills, near hills, orb colour.
    (["3a4a78", "54649a", "7d84b4", "a9a3c6", "d6bfd0", "f2d8ce"], "7f86ae", "5a6a92", "ffe9c8"),
    (["7a4668", "a85a68", "d27a62", "eb9d62", "f7c077", "fbdc9c"], "b8706a", "8c5266", "fff0b8"),
    (["2f2850", "4a3464", "713f6c", "9c4e66", "c46a5a", "dc9058"], "6b3c62", "4b2f56", "f4c890"),
    (["161c3c", "222e58", "344a7a", "4f6c9a", "7894b8", "a6bccf"], "4a638e", "33476f", "eefaff"),
]


def Hex(value):
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def Sky(season):
    rng = random.Random(7 + season)
    bands, far, near, orb = SKIES[season]
    bands = [Hex(b) for b in bands]
    image = Image.new("RGBA", (SKY_W, SKY_H))
    pixels = image.load()
    for y in range(SKY_H):
        t = y / (SKY_H - 40) * (len(bands) - 1)
        for x in range(SKY_W):
            index = int(t + (BAYER[y % 4][x % 4] + 0.5) / 16 * 0.55 + 0.2)
            pixels[x, y] = bands[max(0, min(len(bands) - 1, index))]
    draw = ImageDraw.Draw(image)
    if season in (2, 3):
        for _ in range(70):
            x, y = rng.randrange(SKY_W), rng.randrange(120)
            pixels[x, y] = Hex(orb)
    ox, oy, r = [(380, 66, 24), (110, 84, 34), (356, 74, 38), (120, 52, 22)][season]
    halo = bands[min(len(bands) - 1, [3, 4, 3, 3][season])]
    for y in range(oy - r - 9, oy + r + 10):
        for x in range(ox - r - 9, ox + r + 10):
            d = math.hypot(x - ox, y - oy)
            if r < d < r + 8 and BAYER[y % 4][x % 4] < 7 and 0 <= x < SKY_W and 0 <= y < SKY_H:
                pixels[x, y] = halo
    draw.ellipse((ox - r, oy - r, ox + r, oy + r), fill=Hex(orb))
    if season != 1:
        shade = tuple(int(a * 0.88 + b * 0.12) for a, b in zip(Hex(orb), bands[2]))
        for dx, dy, s in ((-0.35, -0.2, 0.22), (0.3, 0.25, 0.28), (0.1, -0.5, 0.14), (-0.3, 0.5, 0.12)):
            draw.ellipse((ox + (dx - s) * r, oy + (dy - s) * r, ox + (dx + s) * r, oy + (dy + s) * r), fill=shade)
    cloud = tuple(int(a * 0.6 + b * 0.4) for a, b in zip(bands[3], bands[4]))
    for _ in range(6):
        x, y, w = rng.randrange(SKY_W), rng.randrange(24, 130), rng.randrange(40, 90)
        for i in range(3):
            draw.rectangle((x + i * 7, y + i * 3, x + w - i * 4, y + i * 3 + 2), fill=cloud)
    Save(image, f"sky{season}")

    layer = New(SKY_W, SKY_H)
    draw = ImageDraw.Draw(layer)
    color = Hex(far)
    height = [int(168 + math.sin(x / 47 + season) * 13 + math.sin(x / 19 + season * 2) * 5) for x in range(SKY_W)]
    for x in range(SKY_W):
        draw.line((x, height[x], x, SKY_H), fill=color)
    bx = [90, 330, 200, 300][season]
    by = height[bx] + 6
    draw.rectangle((bx, by - 26, bx + 34, by), fill=color)                      # Barn and silo
    draw.polygon([(bx - 4, by - 25), (bx + 17, by - 42), (bx + 38, by - 25)], fill=color)
    draw.rectangle((bx + 42, by - 38, bx + 53, by + 6), fill=color)
    draw.pieslice((bx + 42, by - 44, bx + 53, by - 32), 180, 360, fill=color)
    for _ in range(9):
        x = rng.randrange(8, SKY_W - 8)
        h = rng.randint(12, 24)
        draw.line((x, height[x] + 2, x, height[x] - h), fill=color, width=2)
        if season == 3:
            for i in range(4):
                draw.line((x, height[x] - h + i * 4, x + (4 if i % 2 else -4), height[x] - h - 3 + i * 4), fill=color)
        else:
            draw.ellipse((x - 8, height[x] - h - 9, x + 8, height[x] - h + 5), fill=color)
    Save(layer, f"far{season}")

    layer = New(SKY_W, SKY_H)
    draw = ImageDraw.Draw(layer)
    color = Hex(near)
    height = [int(212 + math.sin(x / 61 + season * 3) * 10 + math.sin(x / 23) * 3) for x in range(SKY_W)]
    for x in range(SKY_W):
        draw.line((x, height[x], x, SKY_H), fill=color)
    for x in range(0, SKY_W, 14):                                                # Fence
        draw.rectangle((x, height[x] - 11, x + 2, height[x] + 2), fill=color)
        nextX = min(SKY_W - 1, x + 14)
        draw.line((x, height[x] - 8, nextX, height[nextX] - 8), fill=color)
        draw.line((x, height[x] - 4, nextX, height[nextX] - 4), fill=color)
    for _ in range(7):                                                           # Headstones
        x = rng.randrange(10, SKY_W - 20)
        h = rng.randint(14, 20)
        if rng.random() < 0.4:
            draw.rectangle((x + 4, height[x] - h - 4, x + 7, height[x] + 4), fill=color)
            draw.rectangle((x, height[x] - h + 1, x + 11, height[x] - h + 4), fill=color)
        else:
            draw.rounded_rectangle((x, height[x] - h, x + 12, height[x] + 9), 6, fill=color)

    def Branch(x, y, angle, length, width):
        x2, y2 = x + math.cos(angle) * length, y + math.sin(angle) * length
        draw.line((x, y, x2, y2), fill=color, width=width)
        if length > 6:
            Branch(x2, y2, angle - rng.uniform(0.3, 0.7), length * 0.72, max(1, width - 1))
            Branch(x2, y2, angle + rng.uniform(0.3, 0.7), length * 0.68, max(1, width - 1))
    for x in ([40, 420], [230], [60, 300, 450], [30, 260])[season]:
        Branch(x, height[x] + 4, -math.pi / 2 + rng.uniform(-0.15, 0.15), 26, 5)
    Save(layer, f"near{season}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    Farmer()
    Crops()
    Props()
    Reaper()
    for s in range(4):
        Tiles(s)
        Sky(s)
    icon = New(32, 32)
    head = FarmerFrame("idle0", "straw").crop((2, 4, 22, 19)).resize((32, 24), Image.NEAREST)
    icon.paste(head, (0, 4))
    Save(icon, "icon")
    print("Art written to", OUT)
