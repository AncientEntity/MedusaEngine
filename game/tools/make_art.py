"""Draws every image in game/art. Run from the repo root with a Python that has Pillow: python game/tools/make_art.py"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path("game/art")
INK = (20, 18, 31)
NIGHT = (35, 31, 58)
PLUM = (59, 47, 85)
WOOD_DARK = (58, 36, 48)
WOOD = (95, 58, 53)
WOOD_LIGHT = (142, 90, 63)
WOOD_HI = (185, 127, 80)
PAPER = (240, 226, 192)
PAPER_DARK = (205, 180, 139)
RED = (200, 65, 47)
RED_DARK = (138, 42, 51)
GOLD = (234, 176, 74)
GOLD_DARK = (158, 104, 44)
LEAD_LIGHT = (184, 190, 202)
LEAD = (122, 129, 146)
LEAD_DARK = (71, 74, 94)
GREEN = (74, 138, 92)
WHITE = (255, 250, 238)

FW, FH = 48, 56     # Ghost frame


def Mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------ Ghosts

# light, middle, shade, outline
SKINS = {
    "plain": ((222, 244, 234), (170, 216, 208), (112, 168, 176), (50, 72, 100)),
    "hasty": ((255, 232, 196), (244, 188, 138), (208, 128, 100), (104, 48, 62)),
    "polter": ((226, 206, 246), (182, 146, 216), (126, 92, 172), (54, 34, 86)),
    "noble": ((250, 240, 196), (226, 202, 132), (178, 142, 88), (92, 60, 50)),
    "child": ((216, 236, 252), (166, 202, 236), (110, 148, 200), (48, 62, 110)),
    "nell": ((255, 244, 226), (240, 208, 190), (204, 152, 156), (96, 52, 72)),
}


def BodyMask(frame, small):
    """Dome on top, wavy hem that ripples over four frames."""
    mask = Image.new("L", (FW, FH), 0)
    top, half = (20, 12) if small else (13, 16)
    hem = 48
    for x in range(FW):
        dx = x - 23.5
        if abs(dx) > half:
            continue
        domeY = top + half - math.sqrt(max(0, half * half - dx * dx))
        wave = math.sin(x * 0.72 + frame * math.pi / 2) * 2.6
        for y in range(int(domeY), int(hem + wave)):
            mask.putpixel((x, y), 255)
    draw = ImageDraw.Draw(mask)     # Stubby arms
    lift = [0, -1, 0, 1][frame]
    armY = 33 if small else 31
    draw.ellipse((23 - half - 4, armY + lift, 23 - half + 4, armY + 7 + lift), fill=255)
    draw.ellipse((24 + half - 4, armY - lift, 24 + half + 4, armY + 7 - lift), fill=255)
    return mask


def Ghost(kind, mood, frame):
    light, middle, shade, outline = SKINS[kind]
    small = kind == "child"
    mask = BodyMask(frame, small)
    image = Image.new("RGBA", (FW, FH))
    half = 12 if small else 16
    for y in range(FH):
        for x in range(FW):
            if mask.getpixel((x, y)):
                side = (x - 23.5) / half
                color = light if side < 0.2 else middle if side < 0.72 else shade
                if y > 41 and side < 0.2:
                    color = middle
                if y > 45:
                    color = shade
                image.putpixel((x, y), color + (235,))
            else:
                near = any(0 <= x + a < FW and 0 <= y + b < FH and mask.getpixel((x + a, y + b))
                           for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if near:
                    image.putpixel((x, y), outline + (255,))
    draw = ImageDraw.Draw(image)
    eyeY = 30 if small else 25
    left, right = (18, 27) if small else (16, 28)
    cheek = Mix(middle, (236, 120, 120), 0.45)
    if mood == "happy":
        for x in (left, right):
            draw.line((x, eyeY + 2, x + 1, eyeY), fill=outline)
            draw.line((x + 2, eyeY, x + 3, eyeY + 2), fill=outline)
        draw.rectangle((left - 2, eyeY + 4, left, eyeY + 5), fill=cheek)
        draw.rectangle((right + 3, eyeY + 4, right + 5, eyeY + 5), fill=cheek)
        draw.rectangle((22, eyeY + 5, 26, eyeY + 6), fill=outline)
        draw.rectangle((23, eyeY + 7, 25, eyeY + 7), fill=(200, 65, 70))
    elif mood == "upset":
        for x, slope in ((left, 1), (right, -1)):
            draw.rectangle((x, eyeY + 1, x + 3, eyeY + 4), fill=outline)
            draw.line((x - 1, eyeY - 2 + (0 if slope > 0 else 2), x + 4, eyeY - 2 + (2 if slope > 0 else 0)), fill=outline)
            image.putpixel((x + 1, eyeY + 2), WHITE + (255,))
        draw.line((21, eyeY + 9, 23, eyeY + 7), fill=outline)
        draw.line((24, eyeY + 7, 26, eyeY + 9), fill=outline)
    else:
        for x in (left, right):
            draw.rectangle((x, eyeY, x + 3, eyeY + 4), fill=outline)
            image.putpixel((x + 1, eyeY + 1), WHITE + (255,))
        draw.rectangle((23, eyeY + 6, 25, eyeY + 7), fill=outline)
    if kind == "nell":      # Spectacles and an ink smudge
        for x in (left - 2, right - 2):
            draw.rectangle((x, eyeY - 2, x + 7, eyeY + 6), outline=GOLD_DARK)
        draw.line((left + 6, eyeY + 1, right - 2, eyeY + 1), fill=GOLD_DARK)
        draw.rectangle((33, 33, 35, 34), fill=INK)
    return image


HATS = ["none", "bonnet", "sailor", "bow", "chef", "veil", "miner", "straw", "cap", "turban", "tophat", "crown",
        "wizard", "feather", "nell"]


def Hat(name):
    """Drawn on a ghost sized frame, for a head whose top is at y=13."""
    image = Image.new("RGBA", (FW, FH))
    d = ImageDraw.Draw(image)
    R = d.rectangle
    if name == "bonnet":
        d.ellipse((9, 5, 38, 27), fill=(214, 220, 236), outline=INK)
        d.ellipse((12, 13, 35, 34), fill=(0, 0, 0, 0))
        d.arc((12, 13, 35, 34), 180, 360, fill=INK)
        R((10, 18, 13, 20), fill=RED)
        R((34, 18, 37, 20), fill=RED)
    elif name == "sailor":
        R((13, 11, 34, 17), fill=INK); R((14, 12, 33, 16), fill=(46, 66, 116))
        d.ellipse((9, 2, 38, 13), fill=WHITE, outline=INK)
        R((10, 12, 37, 13), fill=(46, 66, 116)); R((22, 13, 25, 15), fill=GOLD)
    elif name == "bow":
        d.polygon([(23, 14), (13, 7), (13, 20)], fill=RED, outline=INK)
        d.polygon([(24, 14), (34, 7), (34, 20)], fill=RED, outline=INK)
        R((21, 11, 26, 16), fill=(236, 110, 90), outline=INK)
    elif name == "chef":
        R((14, 9, 33, 17), fill=WHITE, outline=INK)
        for box in ((9, 0, 22, 11), (17, -3, 31, 10), (26, 0, 38, 11)):
            d.ellipse(box, fill=WHITE, outline=INK)
        R((15, 7, 32, 12), fill=WHITE); R((15, 14, 32, 16), fill=(206, 208, 220))
    elif name == "veil":
        d.pieslice((6, 5, 41, 46), 180, 360, fill=(34, 28, 44, 150))
        d.ellipse((10, 8, 37, 17), fill=INK); R((15, 4, 32, 12), fill=INK)
        R((15, 10, 32, 12), fill=(120, 60, 100))
        for y in range(18, 26, 3):
            for x in range(8 + y % 2, 40, 4):
                d.point((x, y), fill=INK)
    elif name == "miner":
        d.pieslice((9, 3, 38, 31), 180, 360, fill=GOLD, outline=INK)
        R((7, 16, 40, 18), fill=GOLD_DARK, outline=INK)
        d.ellipse((19, 7, 28, 16), fill=(255, 250, 200), outline=INK)
    elif name == "straw":
        d.ellipse((3, 11, 44, 20), fill=(222, 184, 104), outline=INK)
        d.pieslice((12, 1, 35, 25), 180, 360, fill=(240, 208, 130), outline=INK)
        R((13, 11, 34, 13), fill=RED_DARK)
    elif name == "cap":
        d.pieslice((10, 5, 37, 29), 180, 360, fill=(82, 98, 120), outline=INK)
        R((7, 15, 27, 18), fill=(56, 66, 88), outline=INK); R((22, 5, 25, 7), fill=INK)
    elif name == "turban":
        d.ellipse((9, 2, 38, 20), fill=(152, 60, 110), outline=INK)
        for x in (15, 21, 27):
            d.line((x, 18, x + 6, 4), fill=(206, 110, 150))
        d.ellipse((20, 8, 27, 15), fill=GOLD, outline=INK)
    elif name == "tophat":
        d.ellipse((6, 11, 41, 19), fill=(38, 34, 54), outline=INK)
        R((14, 0, 33, 14), fill=(52, 46, 74), outline=INK); R((15, 10, 32, 13), fill=RED)
        R((16, 1, 17, 8), fill=(92, 84, 122))
    elif name == "crown":
        d.polygon([(11, 17), (9, 4), (16, 10), (23, 1), (24, 1), (31, 10), (38, 4), (36, 17)], fill=GOLD, outline=INK)
        R((12, 14, 35, 16), fill=GOLD_DARK)
        for x, c in ((15, RED), (23, (110, 190, 220)), (30, RED)):
            R((x, 13, x + 2, 15), fill=c)
    elif name == "wizard":      # Scholar's square cap
        d.polygon([(23, 2), (43, 10), (24, 17), (4, 10)], fill=(44, 38, 66), outline=INK)
        R((14, 13, 33, 18), fill=(44, 38, 66))
        d.line((24, 9, 39, 12), fill=GOLD); d.line((39, 12, 39, 21), fill=GOLD); R((38, 21, 40, 24), fill=GOLD)
    elif name == "feather":
        d.ellipse((7, 10, 40, 19), fill=(70, 110, 96), outline=INK)
        d.pieslice((13, 3, 34, 25), 180, 360, fill=(92, 142, 118), outline=INK)
        d.line((31, 12, 39, 0), fill=RED, width=3); d.line((31, 12, 40, 0), fill=(244, 150, 120))
    elif name == "nell":
        d.ellipse((17, 1, 30, 13), fill=(206, 208, 220), outline=INK)
        d.pieslice((8, 8, 39, 36), 180, 360, fill=(206, 208, 220), outline=INK)
        d.ellipse((10, 17, 37, 40), fill=(0, 0, 0, 0))
        d.line((14, 3, 34, 9), fill=GOLD_DARK)      # A composing rule through the bun
    return image


# ------------------------------------------------------------------ Rooms

def Speckle(image, box, colors, amount, seed):
    rng = random.Random(seed)
    for _ in range(amount):
        x, y = rng.randrange(box[0], box[2]), rng.randrange(box[1], box[3])
        image.putpixel((x, y), rng.choice(colors))


def Sky(d, image, box, moon=None, seed=1):
    x0, y0, x1, y1 = box
    bands = [(24, 24, 50), (32, 32, 66), (44, 42, 84), (62, 54, 104), (88, 70, 120)]
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0) * (len(bands) - 1)
        i = min(int(t), len(bands) - 2)
        for x in range(x0, x1):
            bayer = ((x % 2) * 2 + (y % 2) * 3) % 4 / 4     # Dithered edge between the bands
            image.putpixel((x, y), bands[i + 1] if t - i > 0.35 + bayer * 0.6 else bands[i])
    rng = random.Random(seed)
    for _ in range((x1 - x0) * (y1 - y0) // 420):
        image.putpixel((rng.randrange(x0, x1), rng.randrange(y0, y0 + (y1 - y0) * 2 // 3)), (206, 210, 240))
    if moon:
        x, y, r = moon
        d.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3), fill=(76, 72, 116))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(246, 236, 200))
        d.ellipse((x - r // 2, y - r // 3, x - r // 6, y), fill=(222, 206, 166))
        d.ellipse((x + r // 6, y + r // 5, x + r // 2 + 1, y + r // 2 + 1), fill=(222, 206, 166))


def Roofs(d, x0, x1, base, seed, color, lit):
    rng = random.Random(seed)
    x = x0
    while x < x1:
        w, h = rng.randrange(18, 34), rng.randrange(10, 30)
        right = min(x + w, x1)
        d.rectangle((x, base - h, right, base), fill=color)
        d.polygon([(x - 1, base - h), (min(x + w // 2, x1), base - h - w // 3), (right, base - h)], fill=color)
        for wx in range(x + 4, right - 4, 7):
            if rng.random() < 0.4:
                d.rectangle((wx, base - h + 5, wx + 2, base - h + 8), fill=lit)
        x += w


def Lamp(d, x, y, length):
    d.line((x, y, x, y + length), fill=INK)
    d.polygon([(x - 4, y + length), (x + 4, y + length), (x + 11, y + length + 8), (x - 11, y + length + 8)],
              fill=(46, 96, 84), outline=INK)
    d.rectangle((x - 5, y + length + 8, x + 5, y + length + 10), fill=(255, 240, 180))


def Glow(image, x, y, rx, ry, color, strength):
    """Stepped circles of light, so it stays pixel art."""
    px = image.load()
    for yy in range(max(0, y - ry), min(image.height, y + ry)):
        for xx in range(max(0, x - rx), min(image.width, x + rx)):
            d = math.hypot((xx - x) / rx, (yy - y) / ry)
            if d < 1:
                level = int((1 - d) * 5 + ((xx + yy) % 2) * 0.5) / 5
                px[xx, yy] = Mix(px[xx, yy][:3], color, min(1, level) * strength)


def Wall(image, d, bottom, seed):
    d.rectangle((0, 0, 640, bottom), fill=(52, 44, 74))
    for x in range(0, 640, 16):     # Striped wallpaper
        d.rectangle((x, 0, x + 7, bottom), fill=(57, 48, 80))
        for y in range(8 + (x // 16 % 2) * 12, bottom, 24):
            d.point([(x + 11, y), (x + 10, y + 1), (x + 12, y + 1), (x + 11, y + 2)], fill=(74, 62, 100))
    d.rectangle((0, bottom - 26, 640, bottom), fill=WOOD_DARK)
    d.rectangle((0, bottom - 27, 640, bottom - 26), fill=WOOD)
    for x in range(0, 640, 32):
        d.rectangle((x + 3, bottom - 21, x + 28, bottom - 5), outline=(74, 46, 54))


def Window(image, d, x, y, w, h, moon, seed):
    d.rectangle((x - 4, y - 4, x + w + 3, y + h + 3), fill=INK)
    d.rectangle((x - 3, y - 3, x + w + 2, y + h + 2), fill=WOOD_LIGHT)
    Sky(d, image, (x, y, x + w, y + h), moon, seed)
    Roofs(d, x, x + w - 1, y + h - 1, seed, (28, 24, 46), (244, 196, 104))
    for i in range(1, 3):
        d.rectangle((x + w * i // 3 - 1, y, x + w * i // 3, y + h), fill=WOOD)
    d.rectangle((x, y + h // 2 - 1, x + w, y + h // 2), fill=WOOD)
    d.rectangle((x - 7, y + h + 3, x + w + 6, y + h + 6), fill=WOOD_HI, outline=INK)


def Shelf(d, x, y, w, seed):
    rng = random.Random(seed)
    d.rectangle((x, y, x + w, y + 3), fill=WOOD_LIGHT, outline=INK)
    pos = x + 3
    while pos < x + w - 9:
        kind = rng.randrange(4)
        if kind < 2:        # Books
            for _ in range(rng.randrange(2, 5)):
                bw, bh = rng.randrange(3, 6), rng.randrange(11, 18)
                if pos + bw > x + w - 3:
                    break
                color = rng.choice([RED_DARK, (60, 86, 110), (92, 74, 116), GREEN, GOLD_DARK])
                d.rectangle((pos, y - bh, pos + bw, y - 1), fill=color, outline=INK)
                pos += bw
        elif kind == 2:     # Ink jar
            d.rectangle((pos, y - 9, pos + 7, y - 1), fill=rng.choice([(34, 30, 48), RED_DARK, (44, 70, 110)]), outline=INK)
            d.rectangle((pos + 1, y - 11, pos + 6, y - 10), fill=PAPER_DARK)
            pos += 9
        else:               # Rolled paper
            d.ellipse((pos, y - 7, pos + 6, y - 1), fill=PAPER, outline=INK)
            d.ellipse((pos + 6, y - 7, pos + 12, y - 1), fill=PAPER_DARK, outline=INK)
            pos += 14
        pos += rng.randrange(1, 5)


def Poster(d, x, y, w, h, seed, accent=RED):
    d.rectangle((x, y, x + w, y + h), fill=PAPER_DARK, outline=INK)
    rng = random.Random(seed)
    d.rectangle((x + 4, y + 4, x + w - 4, y + 10), fill=accent)
    yy = y + 14
    while yy < y + h - 4:
        inset = rng.randrange(3, 9)
        d.line((x + inset, yy, x + w - inset, yy), fill=(110, 84, 84))
        yy += 3


def Press(d, x, y, s=1):
    """Hand press: frame, platen, bed and the long lever."""
    def R(a, b, c, e, fill, outline=INK):
        d.rectangle((x + a * s, y + b * s, x + c * s, y + e * s), fill=fill, outline=outline)
    iron, hi, dark = (62, 64, 86), (96, 100, 126), (42, 40, 60)
    R(4, 104, 20, 122, dark); R(76, 104, 92, 122, dark)     # Feet
    R(0, 118, 26, 124, iron); R(70, 118, 96, 124, iron)
    R(-14, 88, 110, 98, WOOD_LIGHT)                          # Bed
    R(-14, 98, 110, 104, WOOD)
    R(8, 14, 20, 90, iron); R(76, 14, 88, 90, iron)         # Pillars
    R(10, 16, 12, 88, hi, None); R(78, 16, 80, 88, hi, None)
    R(2, 2, 94, 16, iron); R(4, 4, 92, 6, hi, None)
    d.ellipse((x + 38 * s, y - 10 * s, x + 58 * s, y + 10 * s), fill=GOLD, outline=INK)
    d.ellipse((x + 43 * s, y - 5 * s, x + 53 * s, y + 5 * s), fill=GOLD_DARK)
    R(43, 16, 53, 56, hi)
    for i in range(18, 54, 5):
        d.line((x + 43 * s, y + (i + 3) * s, x + 53 * s, y + i * s), fill=dark, width=s)
    R(26, 56, 70, 66, iron); R(28, 58, 68, 59, hi, None)    # Platen
    R(30, 80, 66, 88, LEAD); R(32, 81, 64, 83, LEAD_LIGHT, None)
    d.line((x + 53 * s, y + 38 * s, x + 118 * s, y + 24 * s), fill=INK, width=5 * s)
    d.line((x + 53 * s, y + 38 * s, x + 118 * s, y + 24 * s), fill=hi, width=2 * s)
    d.ellipse((x + 114 * s, y + 19 * s, x + 124 * s, y + 29 * s), fill=RED, outline=INK)


def Desk(image, d, top):
    d.rectangle((0, top, 640, 360), fill=WOOD)
    rng = random.Random(4)
    for y in range(top + 3, 360, 1):
        for _ in range(3):
            x = rng.randrange(0, 620)
            d.line((x, y, x + rng.randrange(8, 60), y), fill=rng.choice([(88, 53, 50), (101, 63, 56), (91, 55, 51)]))
    d.rectangle((0, top, 640, top + 4), fill=WOOD_HI)
    d.line((0, top, 640, top), fill=INK)
    d.rectangle((0, top + 5, 640, top + 7), fill=WOOD_DARK)


def ShopRoom():
    image = Image.new("RGB", (640, 360))
    d = ImageDraw.Draw(image)
    Wall(image, d, 218, 1)
    Window(image, d, 232, 30, 176, 74, (356, 52, 11), 7)
    Shelf(d, 22, 62, 170, 3); Shelf(d, 22, 100, 170, 8)
    Shelf(d, 448, 62, 170, 11); Poster(d, 560, 72, 40, 44, 5); Poster(d, 456, 74, 34, 40, 6, GOLD_DARK)
    Poster(d, 504, 78, 42, 34, 9, (60, 86, 110))
    Glow(image, 120, 40, 130, 90, (250, 190, 110), 0.34)
    Glow(image, 520, 40, 130, 90, (250, 190, 110), 0.34)
    Lamp(d, 120, 18, 10); Lamp(d, 520, 18, 10)
    Desk(image, d, 216)
    return image


def FoundryRoom():
    image = Image.new("RGB", (640, 360))
    d = ImageDraw.Draw(image)
    Desk(image, d, 0)
    d.rectangle((0, 0, 640, 26), fill=WOOD_DARK)
    Glow(image, 210, 150, 330, 210, (250, 190, 110), 0.16)
    return image


def TitleRoom():
    """The shop front at night, with the sign left blank for the letters."""
    image = Image.new("RGB", (640, 360))
    d = ImageDraw.Draw(image)
    d.rectangle((0, 250, 640, 300), fill=(28, 25, 48))
    Sky(d, image, (0, 0, 640, 250), (610, 62, 20), 21)
    Roofs(d, 0, 639, 262, 31, (40, 36, 66), (206, 160, 98))
    Roofs(d, 0, 639, 290, 14, (28, 25, 48), (244, 196, 104))
    d.rectangle((0, 300, 640, 360), fill=(38, 34, 56))      # Cobbles
    rng = random.Random(2)
    for y in range(302, 360, 7):
        for x in range(-6 + (y % 2) * 6, 640, 13):
            shade = rng.choice([(46, 42, 68), (52, 48, 76), (42, 38, 62)])
            d.rounded_rectangle((x, y, x + 11, y + 5), 2, fill=shade)
    # Shop front
    d.rectangle((70, 60, 570, 304), fill=INK)
    d.rectangle((72, 62, 568, 302), fill=(60, 38, 52))
    for y in range(66, 300, 9):
        for x in range(74 + (y // 9 % 2) * 9, 566, 18):
            d.rectangle((x, y, min(x + 15, 566), y + 6), fill=rng.choice([(70, 44, 58), (66, 41, 55), (76, 48, 60)]))
    d.rectangle((58, 34, 582, 112), fill=INK)               # Sign board
    d.rectangle((60, 36, 580, 110), fill=WOOD_LIGHT)
    d.rectangle((63, 39, 577, 107), fill=WOOD_DARK)
    d.rectangle((66, 42, 574, 104), fill=(44, 28, 42))
    # Windows, warm inside
    for x0, x1 in ((96, 232), (408, 544)):
        d.rectangle((x0 - 5, 142, x1 + 5, 278), fill=INK)
        d.rectangle((x0 - 4, 143, x1 + 4, 277), fill=WOOD_LIGHT)
        d.rectangle((x0, 147, x1, 273), fill=(196, 122, 66))
        Glow(image, (x0 + x1) // 2, 190, 80, 70, (255, 224, 150), 0.8)
        d.rectangle((x0 - 9, 278, x1 + 9, 284), fill=WOOD_HI, outline=INK)
    Press(d, 118, 152)
    for x, y, w in ((414, 176, 124), (414, 208, 124)):
        Shelf(d, x, y, w, x + y)
    for i in range(3):                                      # Type cabinet
        for j in range(3):
            d.rectangle((416 + j * 41, 218 + i * 18, 454 + j * 41, 233 + i * 18), fill=WOOD_LIGHT, outline=INK)
            d.rectangle((430 + j * 41, 225 + i * 18, 439 + j * 41, 227 + i * 18), fill=GOLD)
    for x0, x1 in ((96, 232), (408, 544)):
        d.rectangle(((x0 + x1) // 2 - 1, 147, (x0 + x1) // 2 + 1, 273), fill=WOOD)
    # Door, mostly behind the menu
    d.rectangle((258, 132, 382, 304), fill=INK)
    d.rectangle((260, 134, 380, 304), fill=(46, 82, 76))
    d.rectangle((266, 140, 374, 300), fill=(38, 68, 66))
    d.rectangle((248, 300, 392, 308), fill=(88, 82, 112), outline=INK)
    Glow(image, 164, 312, 110, 30, (250, 190, 110), 0.3)
    Glow(image, 476, 312, 110, 30, (250, 190, 110), 0.3)
    # Awning
    for i in range(18):
        x = 74 + i * 27.4
        d.polygon([(x, 113), (x + 27, 113), (x + 27, 128), (x, 128)], fill=RED if i % 2 else PAPER)
        d.pieslice((x, 120, x + 27, 136), 0, 180, fill=RED_DARK if i % 2 else PAPER_DARK)
    d.line((72, 113, 568, 113), fill=INK)
    return image


# ------------------------------------------------------------------ Small things

def Cat(frame):
    """Asleep, with a slow tail and breathing. Frame 4 is awake."""
    image = Image.new("RGBA", (44, 30))
    d = ImageDraw.Draw(image)
    fur, light, dark = (60, 54, 78), (92, 84, 114), (30, 26, 42)
    rise = [0, 0, 1, 1, 0][frame]
    d.ellipse((6, 11 - rise, 34, 29), fill=fur, outline=dark)
    d.arc((9, 13 - rise, 30, 27), 200, 290, fill=light)
    hx, hy = (24, 10) if frame < 4 else (24, 5)
    d.ellipse((hx, hy, hx + 16, hy + 14), fill=fur, outline=dark)
    for ex in (hx + 1, hx + 10):
        d.polygon([(ex, hy + 4), (ex + 2, hy - 3), (ex + 5, hy + 2)], fill=fur, outline=dark)
        d.point((ex + 2, hy + 1), fill=(214, 130, 140))
    if frame < 4:
        d.line((hx + 3, hy + 8, hx + 5, hy + 8), fill=GOLD); d.line((hx + 10, hy + 8, hx + 12, hy + 8), fill=GOLD)
    else:
        for ex in (hx + 3, hx + 10):
            d.rectangle((ex, hy + 6, ex + 2, hy + 9), fill=GOLD); d.line((ex + 1, hy + 6, ex + 1, hy + 9), fill=INK)
    d.rectangle((hx + 7, hy + 10, hx + 8, hy + 10), fill=(214, 130, 140))
    tail = [[(8, 24), (2, 20), (3, 14)], [(8, 24), (2, 21), (2, 15)], [(8, 24), (1, 22), (1, 16)], [(8, 24), (2, 21), (2, 15)],
            [(8, 24), (2, 16), (5, 6)]][frame]
    d.line(tail, fill=dark, width=5, joint="curve"); d.line(tail, fill=fur, width=3, joint="curve")
    d.rectangle((14, 26, 32, 28), fill=light)
    return image


def Icon(name):
    image = Image.new("RGBA", (20, 20))
    d = ImageDraw.Draw(image)
    if name == "cat":
        d.polygon([(3, 8), (4, 1), (9, 6), (11, 6), (15, 1), (17, 8)], fill=(92, 84, 114), outline=INK)
        d.ellipse((2, 5, 17, 18), fill=(92, 84, 114), outline=INK)
        d.rectangle((6, 10, 7, 12), fill=GOLD); d.rectangle((12, 10, 13, 12), fill=GOLD)
        d.rectangle((9, 14, 10, 14), fill=(230, 140, 150))
    elif name == "stool":
        d.ellipse((2, 4, 17, 9), fill=WOOD_HI, outline=INK)
        for a, b in ((5, 3), (10, 10), (14, 16)):
            d.line((a, 9, b, 18), fill=INK, width=3); d.line((a, 9, b, 17), fill=WOOD_LIGHT)
    elif name == "tea":
        d.ellipse((13, 7, 18, 13), outline=INK, width=2)
        d.pieslice((2, 0, 15, 17), 0, 180, fill=PAPER, outline=INK); d.rectangle((3, 8, 14, 9), fill=(170, 90, 50))
        d.rectangle((1, 17, 16, 18), fill=PAPER_DARK, outline=INK)
        d.line((6, 5, 7, 2), fill=WHITE); d.line((10, 5, 11, 2), fill=WHITE)
    elif name == "blanks":
        for x, y in ((1, 6), (6, 3), (11, 6)):
            d.rectangle((x, y, x + 7, y + 11), fill=LEAD_LIGHT, outline=INK); d.rectangle((x + 1, y + 9, x + 6, y + 10), fill=LEAD)
    elif name == "lamp":
        d.line((10, 0, 10, 5), fill=INK, width=2)
        d.polygon([(7, 5), (12, 5), (18, 12), (1, 12)], fill=(70, 140, 120), outline=INK)
        d.ellipse((6, 10, 13, 17), fill=(255, 236, 160), outline=GOLD_DARK)
    elif name == "caster":
        d.rectangle((3, 8, 16, 17), fill=LEAD, outline=INK); d.polygon([(5, 8), (2, 2), (17, 2), (14, 8)], fill=LEAD_LIGHT, outline=INK)
        d.rectangle((7, 11, 12, 15), fill=(255, 150, 60)); d.rectangle((9, 12, 10, 14), fill=(255, 236, 160))
    elif name == "pairs":
        for x in (1, 10):
            d.rectangle((x, 3, x + 8, 16), fill=GOLD, outline=INK); d.rectangle((x + 3, 6, x + 4, 12), fill=INK)
            d.line((x + 3, 12, x + 6, 12), fill=INK)
    elif name == "gilt":
        d.rectangle((3, 7, 16, 18), fill=GOLD, outline=INK); d.rectangle((5, 3, 14, 7), fill=WOOD_LIGHT, outline=INK)
        d.rectangle((5, 9, 6, 15), fill=WHITE); d.rectangle((9, 11, 14, 14), fill=GOLD_DARK)
    elif name == "candle":
        d.rectangle((7, 8, 12, 18), fill=PAPER, outline=INK); d.line((9, 6, 9, 8), fill=INK)
        d.ellipse((7, 0, 12, 7), fill=GOLD); d.rectangle((9, 3, 10, 6), fill=WHITE)
    elif name == "candleout":
        d.rectangle((7, 10, 12, 18), fill=LEAD, outline=INK); d.line((9, 8, 9, 10), fill=INK)
        d.point([(9, 6), (10, 5), (9, 4), (8, 3), (9, 2)], fill=LEAD_LIGHT)
    return image


ICONS = ["cat", "stool", "tea", "blanks", "lamp", "caster", "pairs", "gilt", "candle", "candleout"]


def Strip(images):
    w, h = images[0].size
    sheet = Image.new("RGBA", (w * len(images), h))
    for i, image in enumerate(images):
        sheet.paste(image, (i * w, 0))
    return sheet


def Main():
    OUT.mkdir(exist_ok=True)
    for kind in SKINS:      # Columns are frames, rows are moods
        rows = [Strip([Ghost(kind, mood, f) for f in range(4)]) for mood in ("calm", "happy", "upset")]
        sheet = Image.new("RGBA", (FW * 4, FH * 3))
        for i, row in enumerate(rows):
            sheet.paste(row, (0, i * FH))
        sheet.save(OUT / f"ghost_{kind}.png")
    Strip([Hat(h) for h in HATS]).save(OUT / "hats.png")
    Strip([Cat(f) for f in range(5)]).save(OUT / "cat.png")
    Strip([Icon(i) for i in ICONS]).save(OUT / "icons.png")
    ShopRoom().save(OUT / "bg_shop.png")
    FoundryRoom().save(OUT / "bg_foundry.png")
    TitleRoom().save(OUT / "bg_title.png")

    icon = Image.new("RGBA", (32, 32))
    d = ImageDraw.Draw(icon)
    d.rectangle((2, 0, 29, 31), fill=LEAD_DARK, outline=INK); d.rectangle((3, 1, 28, 25), fill=LEAD_LIGHT)
    d.rectangle((9, 4, 13, 22), fill=INK); d.rectangle((7, 4, 23, 6), fill=INK); d.rectangle((7, 20, 23, 22), fill=INK)
    d.rectangle((9, 12, 19, 14), fill=INK); d.rectangle((22, 4, 23, 9), fill=INK); d.rectangle((22, 17, 23, 22), fill=INK)
    icon.save(OUT / "icon.png")


if __name__ == "__main__":
    Main()
