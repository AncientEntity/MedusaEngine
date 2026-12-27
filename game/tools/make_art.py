"""Draws every picture in game/art. Needs Pillow and numpy:  python game/tools/make_art.py"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "art"
T = 24

INK = (14, 11, 22)
NIGHT = (26, 20, 38)
PLUM = (42, 32, 56)
DUSK = (65, 48, 77)
MAUVE = (98, 77, 101)
UMBER = (84, 54, 48)
WOOD = (124, 82, 58)
OAK = (163, 113, 72)
TAN = (199, 152, 98)
BONE = (236, 219, 180)
LAMP = (255, 203, 106)
RED = (178, 48, 60)
DARKRED = (104, 30, 48)
PALE = (206, 217, 205)
PALESHADE = (146, 163, 162)
PALEDARK = (92, 106, 116)
TEAL = (60, 100, 104)
MOSS = (84, 110, 78)
SKIN = (232, 184, 142)
SKINSHADE = (184, 126, 102)

SONS = [  # scarf, scarf shade
    ((206, 62, 62), (138, 34, 52)), ((232, 176, 64), (170, 110, 40)), ((92, 164, 110), (50, 106, 82)),
    ((90, 142, 206), (54, 86, 150)), ((178, 112, 190), (114, 66, 134)),
    ((226, 226, 214), (150, 150, 158)), ((226, 132, 70), (158, 78, 48)), ((110, 196, 196), (62, 128, 140)),
]


def New(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def Save(image, name):
    image.save(OUT / f"{name}.png")


def Rect(d, x, y, w, h, fill):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=fill)


def Box(d, x, y, w, h, fill, line=INK):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=fill, outline=line)


def Outline(image, colour=INK):
    """A one pixel dark line around whatever is drawn, which keeps things readable on a dark floor."""
    pixels = np.array(image)
    solid = pixels[..., 3] > 0
    padded = np.pad(solid, 1)
    near = padded[:-2, 1:-1] | padded[2:, 1:-1] | padded[1:-1, :-2] | padded[1:-1, 2:]
    pixels[near & ~solid] = (*colour, 255)
    return Image.fromarray(pixels)


def Mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- floors and walls
THEMES = {
    # floor light, floor mid, floor gap, paper, paper pattern, wainscot, wainscot light, wall top
    "down": ((120, 80, 62), (105, 69, 57), (66, 43, 45), (72, 86, 82), (92, 108, 98), (76, 48, 46), (108, 70, 58), (30, 23, 40)),
    "up": ((94, 82, 100), (82, 71, 91), (52, 44, 66), (106, 60, 74), (130, 78, 86), (66, 50, 68), (96, 74, 90), (27, 22, 42)),
    "attic": ((104, 98, 90), (91, 85, 82), (55, 50, 58), (76, 70, 72), (76, 70, 72), (76, 70, 72), (100, 92, 88), (24, 22, 34)),
}


def Floors():
    for theme, (light, mid, gap, *_) in THEMES.items():
        for variant in range(4):
            rng = random.Random(f"{theme}{variant}")
            image = Image.new("RGBA", (T, T), (*mid, 255))
            d = ImageDraw.Draw(image)
            for plank in range(4):
                y = plank * 6
                tone = Mix(mid, light, rng.random())
                Rect(d, 0, y, T, 6, tone)
                Rect(d, 0, y, T, 1, Mix(tone, light, 0.7))
                Rect(d, 0, y + 5, T, 1, gap)
                seam = (plank * 9 + variant * 5 + 3) % T
                if (plank + variant) % 2:
                    Rect(d, seam, y, 1, 5, gap)
                    image.putpixel(((seam + 2) % T, y + 2), (*gap, 255))
                    image.putpixel(((seam - 2) % T, y + 2), (*gap, 255))
                for _ in range(2):  # Grain
                    x = rng.randrange(T - 7)
                    Rect(d, x, y + rng.randint(2, 3), rng.randint(3, 6), 1, Mix(tone, gap, 0.35))
            Save(image, f"floor_{theme}_{variant}")

        # The boards that complain: sprung, cracked and paler than the rest
        image = Image.open(OUT / f"floor_{theme}_0.png")
        d = ImageDraw.Draw(image)
        pale = Mix(light, BONE, 0.42)
        for y, shift in ((2, 1), (9, -1), (16, 1)):
            Rect(d, 2 + shift, y + 1, 20, 6, INK)
            Rect(d, 2 + shift, y, 20, 5, pale)
            Rect(d, 2 + shift, y, 20, 1, Mix(pale, BONE, 0.5))
            for x in (4, 19):
                image.putpixel((x + shift, y + 2), (*INK, 255))
        d.line((6, 4, 10, 2, 13, 5, 17, 3), fill=INK)
        d.line((8, 19, 12, 17, 14, 20, 19, 18), fill=INK)
        d.line((9, 11, 12, 13, 16, 10), fill=gap)
        Save(image, f"creak_{theme}")


def Walls():
    for theme, (light, mid, gap, paper, pattern, wains, wainsLight, top) in THEMES.items():
        for variant in range(3):
            rng = random.Random(f"w{theme}{variant}")
            image = Image.new("RGBA", (T, T), (*paper, 255))
            d = ImageDraw.Draw(image)
            Rect(d, 0, 0, T, 2, Mix(top, INK, 0.3))
            if theme == "attic":  # Bare upright boards
                for x in range(0, T, 6):
                    tone = Mix(paper, light, rng.random() * 0.5)
                    Rect(d, x, 2, 5, T - 2, tone)
                    Rect(d, x + 5, 2, 1, T - 2, gap)
                    image.putpixel((x + 2, 5), (*gap, 255))
                    image.putpixel((x + 2, 20), (*gap, 255))
                Rect(d, 0, 21, T, 3, gap)
            else:
                for x in range(0, T, 8):
                    if theme == "down":  # Stripes with a small leaf
                        Rect(d, x + 1, 2, 2, 12, pattern)
                        for y in (5, 10):
                            image.putpixel((x + 5, y), (*pattern, 255))
                            image.putpixel((x + 4, y - 1), (*pattern, 255))
                            image.putpixel((x + 6, y - 1), (*pattern, 255))
                    else:  # Damask
                        for y in (4, 10):
                            ox = x + (4 if y == 10 else 0)
                            for dx, dy in ((1, 0), (0, 1), (2, 1), (1, 2), (1, 1)):
                                image.putpixel(((ox + dx) % T, y + dy), (*pattern, 255))
                Rect(d, 0, 14, T, 1, wainsLight)
                Rect(d, 0, 15, T, 9, wains)
                for x in range(0, T, 12):
                    Box(d, x + 1, 17, 10, 5, Mix(wains, wainsLight, 0.35), Mix(wains, INK, 0.5))
                Rect(d, 0, 23, T, 1, INK)
                if variant == 1:  # Peeling paper
                    d.polygon((14, 2, 20, 2, 17, 9), fill=Mix(paper, INK, 0.45))
                    d.line((14, 2, 17, 9), fill=pattern)
                if variant == 2:  # Damp
                    for _ in range(14):
                        image.putpixel((rng.randrange(4, 18), rng.randrange(3, 12)), (*Mix(paper, INK, 0.3), 255))
            Save(image, f"wall_{theme}_{variant}")


def Decorations():
    # Hung on wall faces
    image = New(T, T)
    d = ImageDraw.Draw(image)
    Box(d, 6, 2, 12, 12, OAK)
    Rect(d, 8, 4, 8, 8, PLUM)
    Rect(d, 10, 5, 4, 4, PALE)     # A sitter with nothing on the front of their head
    Rect(d, 9, 9, 6, 3, INK)
    Save(image, "decor_portrait")

    image = New(T, T)
    d = ImageDraw.Draw(image)
    Box(d, 5, 2, 14, 12, WOOD)
    Rect(d, 7, 4, 10, 8, (92, 124, 150))
    Rect(d, 7, 4, 10, 3, (138, 172, 186))
    Rect(d, 11, 3, 2, 10, WOOD)
    Rect(d, 6, 7, 12, 1, WOOD)
    Rect(d, 4, 13, 16, 2, OAK)
    Save(image, "decor_window")

    image = New(T, T)
    d = ImageDraw.Draw(image)
    Rect(d, 11, 7, 2, 6, TAN)
    Rect(d, 9, 11, 6, 2, OAK)
    Rect(d, 11, 3, 2, 4, LAMP)
    image.putpixel((11, 2), (*BONE, 255))
    Save(image, "decor_sconce")

    image = New(T, T)
    d = ImageDraw.Draw(image)
    Box(d, 4, 4, 16, 8, UMBER)
    for x, colour in ((5, RED), (7, MOSS), (10, TAN), (12, TEAL), (14, MAUVE), (16, BONE)):
        Rect(d, x, 5, 2, 6, colour)
    Save(image, "decor_shelf")

    image = New(T, T)  # Five long scratches
    d = ImageDraw.Draw(image)
    for x in (6, 9, 12, 15):
        d.line((x, 3 + x % 3, x + 3, 14 + x % 4), fill=INK)
    Save(image, "decor_scratch")


def Rugs():
    for theme, base, trim, dark in (("down", (132, 44, 54), TAN, (96, 30, 46)), ("up", (52, 92, 98), BONE, (36, 66, 78)),
                                    ("attic", (110, 88, 56), (170, 146, 100), (84, 64, 46))):
        image = Image.new("RGBA", (T, T), (*base, 255))
        d = ImageDraw.Draw(image)
        for y in range(0, T, 2):
            Rect(d, 0, y, T, 1, Mix(base, dark, 0.35))
        d.polygon((12, 5, 19, 12, 12, 19, 5, 12), fill=dark, outline=trim)
        d.polygon((12, 9, 15, 12, 12, 15, 9, 12), fill=trim)
        for x, y in ((0, 0), (23, 0), (0, 23), (23, 23)):
            Rect(d, x - 1, y - 1, 3, 3, trim)
        Save(image, f"rug_{theme}")
        # The left edge. The game turns it for the other sides
        edge = New(T, T)
        d = ImageDraw.Draw(edge)
        Rect(d, 0, 0, 4, T, dark)
        Rect(d, 3, 0, 1, T, trim)
        for y in range(1, T, 3):
            Rect(d, 0, y, 1, 2, trim)
        Save(edge, f"rugedge_{theme}")


def Marks():
    for name, colour in (("mark", BONE), ("markred", (236, 84, 84))):
        for done in (0, 1):
            rng = random.Random(4)
            image = New(T, T)
            c = colour if not done else (LAMP if name == "mark" else (255, 130, 110))
            def Chalk(x, y):
                if done or rng.random() < 0.86:
                    image.putpixel((x, y), (*c, 255 if done or rng.random() < 0.75 else 150))
            for i in range(2, 22):
                if done or i % 6 != 1:
                    for j in (1, 2):
                        Chalk(i, j); Chalk(i, 23 - j); Chalk(j, i); Chalk(23 - j, i)
            if name == "mark":
                for i in range(7, 17):
                    Chalk(i, i); Chalk(i, 23 - i); Chalk(i + 1 if i < 16 else i, i)
            else:  # A chalk outline of somebody
                d = ImageDraw.Draw(image)
                d.ellipse((9, 4, 14, 9), outline=c)
                d.line((8, 19, 8, 12, 10, 10, 13, 10, 15, 12, 15, 19), fill=c)
                d.line((8, 19, 15, 19), fill=c)
            Save(image, name + ("_done" if done else ""))


def Door():
    # Looking down on the front door, which is always in the bottom wall
    shut = Image.new("RGBA", (T, T), (*INK, 255))
    d = ImageDraw.Draw(shut)
    Rect(d, 1, 0, 22, 13, UMBER)
    for x in (1, 8, 15):
        Rect(d, x, 1, 7, 11, WOOD)
        Rect(d, x + 6, 1, 1, 11, UMBER)
    Rect(d, 2, 3, 20, 2, PLUM)
    Rect(d, 2, 9, 20, 2, PLUM)
    Box(d, 9, 4, 6, 6, TAN)
    Rect(d, 11, 6, 2, 3, INK)
    Save(shut, "door_shut")
    opened = Image.new("RGBA", (T, T), (*INK, 255))
    d = ImageDraw.Draw(opened)
    Rect(d, 1, 0, 22, T, (110, 122, 140))
    for y in range(0, T, 6):
        Rect(d, 1, y + 5, 22, 1, (76, 86, 108))
    Rect(d, 1, 0, 3, 15, WOOD)
    Rect(d, 20, 0, 3, 15, WOOD)
    d.polygon((8, 7, 16, 7, 12, 13), fill=LAMP)
    Rect(d, 10, 2, 4, 5, LAMP)
    Save(opened, "door_open")


# ---------------------------------------------------------------- furniture. 24 wide, 36 tall, standing on the bottom
def Item(name, draw):
    image = New(T, 36)
    draw(ImageDraw.Draw(image), image)
    Save(Outline(image), f"item_{name}")


def Furniture():
    def Armchair(d, i):
        Rect(d, 4, 12, 16, 12, (128, 52, 62))
        Rect(d, 5, 11, 14, 1, (168, 76, 78))
        for x, y in ((8, 15), (14, 15), (11, 18)):
            Rect(d, x, y, 2, 2, (88, 34, 50))
        Rect(d, 6, 22, 12, 6, (168, 76, 78))
        Rect(d, 6, 27, 12, 5, (110, 42, 56))
        for x in (2, 18):
            Rect(d, x, 19, 4, 13, (146, 62, 68))
            Rect(d, x, 18, 4, 2, (192, 96, 90))
        for x in (3, 19):
            Rect(d, x, 32, 2, 2, UMBER)
    Item("armchair", Armchair)

    def Crate(d, i):
        Rect(d, 2, 13, 20, 6, TAN)
        Rect(d, 2, 19, 20, 15, OAK)
        for y in (19, 24, 29):
            Rect(d, 2, y, 20, 1, UMBER)
        Rect(d, 2, 13, 2, 21, (184, 134, 84))
        Rect(d, 20, 13, 2, 21, WOOD)
        d.line((5, 32, 18, 21), fill=WOOD, width=2)
        Rect(d, 8, 14, 8, 3, BONE)      # Label
        Rect(d, 9, 15, 5, 1, UMBER)
    Item("crate", Crate)

    def Drawers(d, i):
        Rect(d, 2, 11, 20, 5, OAK)
        Rect(d, 2, 11, 20, 1, TAN)
        Rect(d, 3, 16, 18, 16, WOOD)
        for y in (17, 22, 27):
            Box(d, 4, y, 16, 5, (142, 95, 64), UMBER)
            Rect(d, 8, y + 2, 2, 1, LAMP)
            Rect(d, 14, y + 2, 2, 1, LAMP)
        Rect(d, 3, 32, 3, 2, UMBER)
        Rect(d, 18, 32, 3, 2, UMBER)
        Rect(d, 13, 7, 4, 4, TEAL)      # Vase
        Rect(d, 14, 5, 2, 2, TEAL)
    Item("drawers", Drawers)

    def Trunk(d, i):
        Rect(d, 2, 16, 20, 7, (70, 104, 100))
        Rect(d, 3, 15, 18, 1, (104, 140, 128))
        Rect(d, 2, 23, 20, 10, (52, 80, 84))
        for x in (5, 16):
            Rect(d, x, 15, 3, 18, TAN)
            Rect(d, x, 15, 1, 18, OAK)
        Rect(d, 2, 22, 20, 1, INK)
        Rect(d, 10, 21, 4, 5, LAMP)
        Rect(d, 11, 23, 2, 2, INK)
    Item("trunk", Trunk)

    def Gramophone(d, i):
        Rect(d, 4, 23, 16, 9, WOOD)
        Rect(d, 4, 21, 16, 3, OAK)
        Rect(d, 5, 32, 2, 2, UMBER)
        Rect(d, 17, 32, 2, 2, UMBER)
        Rect(d, 7, 20, 10, 2, INK)
        d.polygon((2, 5, 14, 3, 20, 12, 12, 16), fill=(206, 150, 66))
        d.polygon((2, 5, 14, 3, 11, 11), fill=UMBER)
        d.line((2, 5, 11, 11, 14, 3), fill=LAMP)
        d.line((16, 13, 17, 20), fill=(206, 150, 66), width=2)
        Rect(d, 9, 26, 6, 1, LAMP)
    Item("gramophone", Gramophone)

    def Clock(d, i):
        Rect(d, 6, 3, 12, 9, WOOD)
        d.polygon((5, 3, 12, 0, 18, 3), fill=OAK)
        d.ellipse((7, 3, 16, 12), fill=BONE, outline=UMBER)
        Rect(d, 8, 13, 8, 14, WOOD)
        Rect(d, 9, 14, 6, 12, INK)
        Rect(d, 11, 14, 2, 7, TAN)
        d.ellipse((9, 20, 14, 25), fill=LAMP)
        Rect(d, 5, 27, 14, 7, OAK)
        Rect(d, 7, 29, 10, 3, WOOD)
    Item("clock", Clock)

    def WardrobeOpen(d, i):
        Rect(d, 3, 4, 18, 30, WOOD)
        Rect(d, 2, 3, 20, 3, OAK)
        Rect(d, 6, 8, 12, 24, INK)
        Rect(d, 6, 9, 12, 1, TAN)
        d.line((9, 10, 8, 14), fill=MAUVE)
        d.line((13, 10, 14, 14), fill=MAUVE)
        for x in (0, 19):               # Doors, standing ajar
            Rect(d, x, 7, 5, 26, OAK)
            Rect(d, x + 1, 9, 3, 10, WOOD)
            Rect(d, x + 1, 21, 3, 10, WOOD)
        Rect(d, 4, 19, 1, 2, LAMP)
        Rect(d, 19, 19, 1, 2, LAMP)
    Item("wardrobe", WardrobeOpen)

    def WardrobeFull(d, i):
        Rect(d, 3, 4, 18, 30, WOOD)
        Rect(d, 2, 3, 20, 3, OAK)
        for x in (4, 12):
            Rect(d, x, 7, 8, 26, OAK)
            Box(d, x + 1, 9, 6, 10, WOOD, UMBER)
            Box(d, x + 1, 21, 6, 10, WOOD, UMBER)
        Rect(d, 11, 7, 2, 26, UMBER)
        Rect(d, 10, 18, 1, 3, LAMP)
        Rect(d, 13, 18, 1, 3, LAMP)
        Rect(d, 10, 25, 3, 6, PALE)     # A caught hem, and fingers
        Rect(d, 10, 31, 2, 2, PALESHADE)
        for y in (11, 13, 15):
            Rect(d, 10, y, 3, 1, PALE)
    Item("wardrobefull", WardrobeFull)


# ---------------------------------------------------------------- people
def SonFrame(facing, frame, scarf, shade):
    """24 x 32, feet at the bottom. frame: 0 stand, 1 and 2 walk, 3 and 4 shove"""
    image = New(24, 32)
    d = ImageDraw.Draw(image)
    coat, coatLight, trousers, boots = (74, 82, 104), (104, 114, 134), (62, 50, 66), (38, 28, 40)
    cap, capLight = (96, 76, 66), (134, 108, 86)
    shove = frame >= 3
    step = {0: 0, 1: 1, 2: -1, 3: 1, 4: -1}[frame]
    bob = 1 if frame in (1, 2) else 0
    y = 1 - bob
    if facing in ("down", "up"):
        Rect(d, 8, 25, 3, 5 - max(0, step), trousers)
        Rect(d, 13, 25, 3, 5 - max(0, -step), trousers)
        Rect(d, 7, 29 - max(0, step), 4, 2, boots)
        Rect(d, 13, 29 - max(0, -step), 4, 2, boots)
        Rect(d, 6, 16 + y, 12, 10, coat)
        Rect(d, 6, 16 + y, 2, 10, coatLight)
        lift = -3 if shove else 0
        Rect(d, 4, 17 + y + lift, 3, 7, coat)
        Rect(d, 17, 17 + y + lift, 3, 7, coat)
        handY = 24 + y if not shove else (24 if facing == "down" else 12)
        Rect(d, 4, handY, 3, 2, SKIN)
        Rect(d, 17, handY, 3, 2, SKIN)
        Rect(d, 7, 7 + y, 10, 8, SKIN)
        if facing == "down":
            Rect(d, 11, 18 + y, 1, 7, INK)
            Rect(d, 7, 14 + y, 10, 1, SKINSHADE)
            Rect(d, 9, 10 + y, 1, 2, INK)
            Rect(d, 14, 10 + y, 1, 2, INK)
            Rect(d, 11, 12 + y, 2, 1, SKINSHADE)
            Rect(d, 6, 15 + y, 12, 3, scarf)
            Rect(d, 13, 17 + y, 3, 6, scarf)
            Rect(d, 13, 21 + y, 3, 1, shade)
            Rect(d, 6, 17 + y, 7, 1, shade)
            Rect(d, 6, 4 + y, 12, 4, cap)
            Rect(d, 7, 3 + y, 10, 1, capLight)
            Rect(d, 6, 8 + y, 12, 1, boots)
        else:
            Rect(d, 7, 7 + y, 10, 8, (92, 60, 50))
            Rect(d, 6, 15 + y, 12, 3, scarf)
            Rect(d, 6, 17 + y, 12, 1, shade)
            Rect(d, 6, 3 + y, 12, 6, cap)
            Rect(d, 7, 3 + y, 10, 1, capLight)
    else:  # Facing right
        lean = 2 if shove else 0
        Rect(d, 9 - step * 2, 25, 4, 5, trousers)
        Rect(d, 11 + step * 2, 25, 4, 5, trousers)
        Rect(d, 9 - step * 2, 29, 5, 2, boots)
        Rect(d, 11 + step * 2, 29, 5, 2, boots)
        Rect(d, 7 + lean // 2, 16 + y, 10, 10, coat)
        Rect(d, 7 + lean // 2, 16 + y, 2, 10, coatLight)
        Rect(d, 7 + lean, 7 + y, 10, 8, SKIN)
        Rect(d, 7 + lean, 8 + y, 4, 6, (92, 60, 50))
        Rect(d, 14 + lean, 10 + y, 1, 2, INK)
        Rect(d, 17 + lean, 11 + y, 1, 2, SKIN)
        Rect(d, 7 + lean, 15 + y, 10, 3, scarf)
        Rect(d, 7 + lean, 17 + y, 10, 1, shade)
        Rect(d, 4 + lean, 16 + y + (1 if step else 0), 4, 3, scarf)
        Rect(d, 6 + lean, 3 + y, 11, 5, cap)
        Rect(d, 7 + lean, 3 + y, 9, 1, capLight)
        Rect(d, 15 + lean, 7 + y, 5, 1, boots)
        if shove:
            Rect(d, 13, 18 + y, 8, 3, coatLight)
            Rect(d, 20, 17 + y, 3, 4, SKIN)
        else:
            Rect(d, 11 + step, 18 + y, 3, 6, coatLight)
            Rect(d, 11 + step, 24 + y, 3, 2, SKIN)
    return Outline(image)


def Sons():
    for index, (scarf, shade) in enumerate(SONS):
        sheet = New(24 * 5, 32 * 3)
        for row, facing in enumerate(("down", "up", "right")):
            for frame in range(5):
                sheet.paste(SonFrame(facing, frame, scarf, shade), (24 * frame, 32 * row))
        Save(sheet, f"son_{index}")
        # His cap and scarf on a hook, for the docket and the van
        hook = New(16, 20)
        d = ImageDraw.Draw(hook)
        Rect(d, 3, 2, 10, 4, (96, 76, 66))
        Rect(d, 4, 1, 8, 1, (134, 108, 86))
        Rect(d, 2, 5, 12, 1, (38, 28, 40))
        Rect(d, 5, 6, 3, 11, scarf)
        Rect(d, 9, 6, 3, 9, scarf)
        Rect(d, 5, 14, 3, 1, shade)
        Rect(d, 9, 12, 3, 1, shade)
        Rect(d, 8, 6, 1, 7, shade)
        Save(Outline(hook), f"cap_{index}")
    empty = New(16, 20)
    d = ImageDraw.Draw(empty)
    Rect(d, 7, 2, 2, 5, OAK)
    Rect(d, 7, 6, 4, 2, OAK)
    Rect(d, 10, 4, 1, 3, OAK)
    Save(empty, "cap_none")


def TenantFrame(facing, frame, grope=False):
    """32 x 48, feet at the bottom. Too tall, no eyes, large ears."""
    image = New(32, 48)
    d = ImageDraw.Draw(image)
    gown, gownShade, gownDark = (190, 184, 164), (138, 130, 128), (92, 84, 98)
    sway = (0, 1, 0, -1)[frame % 4]
    side = facing == "side"
    # Gown
    d.polygon((11, 17, 20, 17, 24, 45, 8 + (2 if side else 0), 45), fill=gown)
    d.polygon((17, 18, 20, 18, 24, 45, 19, 45), fill=gownShade)
    for x in (11, 15, 20):
        d.line((x, 28, x - 1 + sway, 45), fill=gownShade)
    for x in range(8, 25, 3):           # Torn hem
        Rect(d, x, 44 + (x + frame) % 3, 2, 3 - (x + frame) % 3, gownDark)
    Rect(d, 11 + sway, 45, 3, 2, PALESHADE)
    Rect(d, 18 - sway, 45, 3, 2, PALESHADE)
    # Arms
    if grope:
        reach = 1 if frame % 2 else 0
        for sx in (-1, 1):
            cx = 15.5
            points = [(cx + sx * 5, 19), (cx + sx * (11 + reach), 22 - reach), (cx + sx * (13 + reach), 27)]
            d.line(points, fill=gownShade, width=3)
            for f in range(3):
                hx = cx + sx * (12 + reach) + sx * (f - 1)
                d.line((hx, 27, hx + sx * (f - 1) * 0.6, 34 - f % 2), fill=PALE)
    elif side:
        d.line((15, 20, 21, 24 + sway, 27, 21 + sway), fill=gownShade, width=3)
        for f in range(3):
            d.line((27, 20 + f * 2 + sway, 31, 19 + f * 2 + sway), fill=PALE)
    else:
        for sx in (-1, 1):
            x = 15.5 + sx * 6
            d.line((15.5 + sx * 4, 19, x, 26, x + sx, 35 + sway * sx), fill=gownShade, width=2)
            for f in range(3):
                d.line((x + f - 1, 35 + sway * sx, x + f - 1 + sx, 40 + sway * sx), fill=PALE)
    # Head
    hx = 15 + (2 if side else 0) + (sway if not grope else 0)
    d.ellipse((hx - 5, 2, hx + 5, 17), fill=PALE)
    d.ellipse((hx + 1, 4, hx + 5, 16), fill=PALESHADE)
    Rect(d, hx - 2, 16, 5, 3, PALESHADE)
    if facing != "back":
        fx = hx + (2 if side else 0)
        Rect(d, fx - 3, 8, 2, 2, PALESHADE)      # Where the eyes ought to be
        Rect(d, fx + 1, 8, 2, 2, PALEDARK)
        if grope:
            Rect(d, fx - 2, 12, 4, 4, INK)
        else:
            Rect(d, fx - 2, 13, 4, 1, INK)
    else:
        Rect(d, hx - 4, 3, 9, 6, PALESHADE)
        for x in range(hx - 4, hx + 5, 2):
            Rect(d, x, 8, 1, 5, PALEDARK)
    for ex in ((hx - 7, hx + 5) if not side else (hx - 3,)):
        Rect(d, ex, 7, 3, 6, PALE)
        Rect(d, ex + 1, 8, 1, 3, SKINSHADE)
    return Outline(image)


def Tenant():
    sheet = New(32 * 4, 48 * 4)
    for row, (facing, grope) in enumerate((("front", False), ("back", False), ("side", False), ("front", True))):
        for frame in range(4):
            sheet.paste(TenantFrame(facing, frame, grope), (32 * frame, 48 * row))
    Save(sheet, "tenant")


# ---------------------------------------------------------------- shaded pictures, dithered down to the palette
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


def Ramp(value, colours):
    """value 0 to 1 in a 2D array, turned into the nearest two colours with an ordered dither."""
    h, w = value.shape
    threshold = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    index = np.clip(np.round(value * (len(colours) - 1) + threshold * 0.9), 0, len(colours) - 1).astype(int)
    return np.array(colours, dtype=np.uint8)[index]


def Face():
    n = 200
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x - 100) / 100, (y - 100) / 100
    width = 0.52 - 0.13 * np.clip(v, 0, 1) - 0.06 * np.clip(-v - 0.4, 0, 1)
    r = np.sqrt((u / width) ** 2 + (v / 0.88) ** 2)
    shape = np.sqrt(np.clip(1 - r ** 2, 0, 1))
    light = shape * 0.85 - u * 0.35 - v * 0.16 + 0.02
    def Blob(cx, cy, sx, sy):
        return np.exp(-(((u - cx) / sx) ** 2 + ((v - cy) / sy) ** 2))
    for side in (-1, 1):  # Skin grown over the sockets
        light -= 0.62 * Blob(side * 0.21, -0.14, 0.13, 0.11)
        light += 0.18 * Blob(side * 0.21, -0.10, 0.07, 0.05)
        light += 0.10 * Blob(side * 0.24, -0.33, 0.12, 0.05)
        light -= 0.22 * Blob(side * 0.30, 0.26, 0.07, 0.20)
    light += 0.24 * Blob(-0.02, 0.06, 0.05, 0.16)
    light -= 0.4 * Blob(-0.05, 0.19, 0.03, 0.03) + 0.4 * Blob(0.05, 0.19, 0.03, 0.03)
    grain = np.random.default_rng(2)
    veins = np.sin(u * 37 + np.sin(v * 13) * 3) * np.sin(v * 21 + u * 9)
    light -= 0.09 * (veins > 0.86)
    mouth = ((u / 0.17) ** 2 + ((v - 0.5) / 0.25) ** 2)
    light -= 0.35 * np.exp(-((mouth - 1) / 0.35) ** 2) * (mouth > 1)
    light = np.clip(light, 0, 1)
    pixels = Ramp(light, [INK, (30, 26, 44), (56, 58, 76), PALEDARK, PALESHADE, PALE, (238, 242, 226)])
    pixels[mouth < 1] = INK
    alpha = np.where(r < 1, 255, 0).astype(np.uint8)
    face = Image.fromarray(np.dstack([pixels, alpha]))
    d = ImageDraw.Draw(face)
    for i in range(-4, 5):  # Teeth, far too long
        x = 100 + i * 4
        long = 9 + (i * 7) % 5 - abs(i)
        if abs(i) < 4:
            d.polygon((x - 1, 128 + abs(i) * 2, x + 2, 128 + abs(i) * 2, x + 1, 128 + abs(i) * 2 + long), fill=(196, 180, 140))
            d.polygon((x - 1, 171 - abs(i) * 2, x + 2, 171 - abs(i) * 2, x, 171 - abs(i) * 2 - long + 2), fill=(158, 140, 116))
    ears = New(n, n)
    d = ImageDraw.Draw(ears)
    for s in (-1, 1):
        cx = 100 + s * 55
        d.ellipse((cx - 17, 62, cx + 17, 128), fill=PALESHADE if s > 0 else PALE, outline=INK)
        d.ellipse((cx - 10, 72, cx + 10, 116), fill=PALEDARK)
        d.ellipse((cx - 6 - s * 2, 80, cx + 6 - s * 2, 108), fill=INK)
    ears.alpha_composite(face)
    Save(ears, "face")


def Lights():
    for name, size, colour, power in (("warm", 300, (255, 214, 150), 1.25), ("cold", 150, (120, 190, 196), 1.1),
                                      ("small", 110, (255, 190, 100), 1.2), ("moon", 150, (90, 116, 170), 1.2), ("red", 120, (220, 50, 50), 1.1), ("glow", 110, (120, 76, 44), 1.2)):
        y, x = np.mgrid[0:size, 0:size]
        r = np.sqrt((x - size / 2 + 0.5) ** 2 + (y - size / 2 + 0.5) ** 2) / (size / 2)
        value = np.clip(1 - r, 0, 1) ** power
        threshold = np.tile(BAYER, (size // 4 + 1, size // 4 + 1))[:size, :size]
        value = np.clip(np.round(value * 14 + threshold) / 14, 0, 1)
        Image.fromarray((value[..., None] * np.array(colour)).astype(np.uint8)).save(OUT / f"light_{name}.png")


def Paper():
    """The docket down the left hand side"""
    w, h = 126, 320
    rng = np.random.default_rng(5)
    value = np.full((h, w), 0.72) + rng.normal(0, 0.045, (h, w))
    y, x = np.mgrid[0:h, 0:w]
    value -= 0.35 * (np.exp(-x / 5) + np.exp(-(w - x) / 6) + np.exp(-y / 6) + np.exp(-(h - y) / 7))
    ring = np.abs(np.hypot(x - 94, y - 258) - 19)  # Where somebody put their tea down
    value -= 0.13 * (ring < 1.6)
    pixels = Ramp(np.clip(value, 0, 1), [UMBER, (150, 112, 82), (196, 164, 116), (222, 198, 150), (232, 212, 168)])
    image = Image.fromarray(pixels).convert("RGBA")
    d = ImageDraw.Draw(image)
    for px in range(0, w, 7):  # Torn off a pad
        d.polygon((px, 0, px + 7, 0, px + 3, 3 + px % 3), fill=(*INK, 255))
    Rect(d, w - 2, 0, 2, h, INK)
    Save(image, "docket")


def Flask():
    image = New(14, 22)
    d = ImageDraw.Draw(image)
    Rect(d, 4, 1, 6, 4, RED)
    Rect(d, 3, 5, 8, 15, (70, 104, 100))
    Rect(d, 3, 5, 2, 15, (120, 158, 146))
    Rect(d, 3, 9, 8, 1, BONE)
    Rect(d, 3, 15, 8, 1, BONE)
    Save(Outline(image), "flask")


# ---------------------------------------------------------------- the lettering on the van
def Stroke(d, points, width, fill, scale):
    """Follows a Catmull-Rom curve through (x, y, thickness) points, like a signwriter's brush."""
    pts = [points[0], *points, points[-1]]
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = (np.array(p, float) for p in pts[i - 1:i + 3])
        for step in range(60):
            t = step / 60
            p = 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
            r = p[2] * width * scale / 2
            d.ellipse((p[0] * scale - r, p[1] * scale - r, p[0] * scale + r, p[1] * scale + r), fill=fill)


def Letter(name, k):
    """A letter in a 40 x 56 box, drawn k times too large. Returns a mask."""
    image = Image.new("L", (64 * k, 64 * k), 0)
    d = ImageDraw.Draw(image)
    def S(points, width=9):
        Stroke(d, points, width, 255, k)
    def P(*xy):
        d.polygon([v * k for v in xy], fill=255)
    if name == "&":
        S([(48, 52, .9), (38, 44, 1.1), (22, 26, 1.2), (15, 14, 1), (22, 5, .6), (31, 10, .9), (28, 20, .7), (12, 32, .9), (7, 43, 1.1), (16, 54, .8), (30, 51, .6), (41, 38, .6), (45, 29, .8), (50, 29, .5)])
    elif name == "S":
        S([(33, 15, .35), (30, 8, .6), (20, 5, .6), (10, 9, 1), (9, 19, 1.35), (20, 28, 1.5), (31, 37, 1.4), (31, 48, 1), (20, 54, .6), (9, 51, .6), (5, 43, .35)])
        P(32, 5, 35, 5, 35, 18, 32, 14)
        P(4, 54, 7, 54, 7, 44, 4, 41)
    elif name == "O":
        d.ellipse((4 * k, 4 * k, 42 * k, 56 * k), fill=255)
        d.ellipse((13 * k, 8 * k, 33 * k, 52 * k), fill=0)
    elif name == "N":
        P(7, 5, 12, 5, 12, 55, 8, 55, 8, 5)
        P(33, 5, 37, 5, 37, 55, 33, 55)
        P(7, 5, 16, 5, 37, 50, 37, 56, 34, 56)
        for x in (3, 28):
            P(x, 52 if x == 3 else 4, x + 14, 52 if x == 3 else 4, x + 14, 56 if x == 3 else 8, x, 56 if x == 3 else 8)
        P(2, 4, 14, 4, 14, 8, 2, 8)
    elif name == "G":
        S([(34, 15, .35), (29, 7, .6), (20, 5, .6), (9, 14, 1.2), (7, 30, 1.5), (10, 46, 1.2), (21, 55, .6), (30, 53, .7)])
        P(29, 34, 37, 34, 37, 54, 29, 54)
        P(24, 32, 41, 32, 41, 36, 24, 36)
        P(33, 5, 36, 5, 36, 18, 33, 14)
    elif name in "RB":
        P(7, 5, 15, 5, 15, 55, 7, 55)
        P(3, 4, 18, 4, 18, 8, 3, 8)
        P(3, 52, 19, 52, 19, 56, 3, 56)
        S([(14, 6, .4), (26, 6, .5), (33, 11, 1), (33, 21, 1), (25, 28, .5), (14, 28, .4)])
        if name == "R":
            S([(20, 28, .6), (27, 36, 1.1), (33, 50, 1.1), (39, 54, .5)])
        else:
            S([(14, 28, .4), (27, 29, .5), (36, 36, 1.1), (35, 47, 1.1), (27, 54, .5), (14, 54, .4)])
    elif name == "U":
        S([(10, 5, .9), (10, 25, .9), (11, 44, .95), (20, 54, .7), (30, 50, .5), (33, 40, .45), (33, 5, .45)])
        P(3, 4, 18, 4, 18, 8, 3, 8)
        P(27, 4, 39, 4, 39, 8, 27, 8)
    return image


WIDTHS = {"&": 54, "S": 40, "O": 46, "N": 43, "G": 43, "R": 41, "B": 41, "U": 41, " ": 16}


def Lettering(text, height, face, shade, deep):
    k = 8
    width = sum(WIDTHS[c] for c in text)
    mask = Image.new("L", (width * k + 16 * k, 62 * k), 0)
    x = 2
    for char in text:
        if char != " ":
            glyph = Letter(char, k)
            mask.paste(255, (x * k, k), glyph)
        x += WIDTHS[char]
    scale = height / 62
    small = mask.resize((int(mask.width / k * scale), height), Image.BOX)
    solid = np.array(small) > 118
    h, w = solid.shape
    depth = max(2, height // 16)
    pixels = np.zeros((h + depth + 2, w + depth + 2, 4), np.uint8)
    for step in range(depth, 0, -1):
        area = pixels[1 + step:1 + step + h, 1 + step:1 + step + w]
        area[solid] = (*(deep if step > depth // 2 else shade), 255)
    top = pixels[1:1 + h, 1:1 + w]
    top[solid] = (*face, 255)
    yy = np.mgrid[0:h, 0:w][0]
    top[solid & (yy > h * 0.55) & ((yy + np.mgrid[0:h, 0:w][1]) % 2 == 0)] = (*Mix(face, shade, 0.5), 255)
    top[solid & (yy > h * 0.78)] = (*Mix(face, shade, 0.5), 255)
    return Outline(Image.fromarray(pixels))


def Signs():
    Save(Lettering("& SONS", 84, LAMP, (178, 92, 58), DARKRED), "logo")
    Save(Lettering("GRUBB", 40, BONE, (150, 112, 92), UMBER), "sign_grubb")
    Save(Lettering("& SONS", 40, LAMP, (178, 92, 58), DARKRED), "sign_sons")
    Save(Lettering("& SON", 40, LAMP, (178, 92, 58), DARKRED), "sign_son")


# ---------------------------------------------------------------- full screen pictures
def House():
    w, h = 480, 320
    y, x = np.mgrid[0:h, 0:w]
    moon = np.hypot(x - 392, y - 62)
    sky = 0.10 + 0.42 * (y / h) ** 1.4 + 0.55 * np.exp(-moon / 62) + 0.05 * np.sin(x / 41 + y / 9) * np.sin(y / 13)
    image = Image.fromarray(Ramp(np.clip(sky, 0, 1), [INK, NIGHT, (36, 32, 60), (54, 52, 86), (82, 82, 116), (126, 130, 152)])).convert("RGBA")
    d = ImageDraw.Draw(image)
    d.ellipse((374, 44, 410, 80), fill=(232, 226, 200))
    d.ellipse((381, 50, 389, 58), fill=(206, 200, 182))
    d.ellipse((394, 63, 403, 72), fill=(206, 200, 182))
    d.ellipse((392, 49, 397, 54), fill=(206, 200, 182))
    rng = random.Random(8)
    for _ in range(50):
        px, py = rng.randrange(w), rng.randrange(130)
        if math.hypot(px - 392, py - 62) > 70:
            image.putpixel((px, py), (*Mix(BONE, DUSK, rng.random() * 0.8), 255))
    # Hill
    d.polygon([(0, 262)] + [(px, 262 - 26 * math.exp(-((px - 330) / 130) ** 2) + 2 * math.sin(px / 17)) for px in range(0, w + 8, 8)] + [(w, 320), (0, 320)], fill=(20, 16, 30))
    wall, edge, roof = (44, 36, 60), (60, 50, 78), (24, 18, 36)
    # House: tall, thin and slightly wrong
    d.polygon((262, 240, 262, 132, 402, 132, 402, 240), fill=wall)
    d.polygon((300, 240, 300, 92, 356, 92, 356, 240), fill=edge)
    d.polygon((252, 134, 270, 104, 398, 104, 412, 134), fill=roof)
    d.polygon((292, 96, 328, 44, 364, 96), fill=roof)
    Rect(d, 276, 78, 12, 32, roof)
    Rect(d, 274, 76, 16, 4, edge)
    Rect(d, 380, 84, 10, 24, roof)
    d.line((328, 44, 328, 30), fill=roof, width=2)
    d.line((323, 35, 334, 35), fill=roof)
    for yy in range(140, 240, 6):
        d.line((262, yy, 299, yy), fill=(36, 29, 50))
        d.line((357, yy, 402, yy), fill=(36, 29, 50))
    d.polygon((286, 200, 328, 184, 370, 200), fill=roof)
    for px in (290, 364):
        Rect(d, px, 200, 3, 40, roof)
    Rect(d, 319, 206, 18, 34, INK)
    Rect(d, 316, 238, 24, 4, edge)
    Rect(d, 310, 242, 36, 3, wall)
    # Bare trees
    def Branch(px, py, angle, length, thick):
        if length < 4:
            return
        ex, ey = px + math.cos(angle) * length, py + math.sin(angle) * length
        d.line((px, py, ex, ey), fill=(13, 10, 20), width=max(1, thick))
        for turn in (-0.5, 0.42):
            Branch(ex, ey, angle + turn + rng.uniform(-0.2, 0.2), length * rng.uniform(0.62, 0.78), thick - 1)
    Branch(446, 262, -1.65, 38, 5)
    Branch(226, 256, -1.45, 26, 4)
    for px in range(0, w, 9):  # Railings
        if not 306 < px < 350:
            Rect(d, px, 246, 1, 22, (13, 10, 20))
            image.putpixel((px, 245), (13, 10, 20, 255))
    Rect(d, 0, 250, 306, 1, (13, 10, 20))
    Rect(d, 350, 250, 130, 1, (13, 10, 20))
    Rect(d, 0, 268, w, 52, (18, 14, 26))
    for yy in range(270, 320, 3):
        for _ in range(14):
            px = rng.randrange(w)
            Rect(d, px, yy, rng.randint(3, 12), 1, (28, 23, 40))
    Save(image, "title_house")

    # Windows that light up one at a time. Each is drawn by the menu from this pair.
    for name, colour in (("window_lit", LAMP), ("window_dark", (20, 16, 32))):
        window = New(14, 20)
        d = ImageDraw.Draw(window)
        Rect(d, 0, 0, 14, 20, INK)
        Rect(d, 1, 1, 12, 18, colour)
        Rect(d, 6, 1, 2, 18, INK)
        Rect(d, 1, 8, 12, 1, INK)
        Save(window, name)

    van = New(150, 84)
    d = ImageDraw.Draw(van)
    Rect(d, 6, 6, 98, 58, (92, 36, 46))
    Rect(d, 6, 6, 98, 4, (142, 62, 62))
    Rect(d, 6, 58, 98, 6, (62, 24, 40))
    Box(d, 12, 15, 86, 36, (62, 24, 40), TAN)
    d.polygon((104, 22, 126, 22, 134, 42, 144, 46, 144, 64, 104, 64), fill=(92, 36, 46))
    d.polygon((109, 26, 123, 26, 129, 41, 109, 41), fill=(50, 62, 86))
    d.polygon((109, 26, 116, 26, 109, 34), fill=(110, 130, 150))
    Rect(d, 4, 62, 142, 4, INK)
    Rect(d, 140, 48, 5, 6, LAMP)
    Rect(d, 109, 46, 6, 1, LAMP)
    for cx in (30, 122):
        d.ellipse((cx - 13, 54, cx + 13, 80), fill=INK)
        d.ellipse((cx - 7, 60, cx + 7, 74), fill=MAUVE)
        d.ellipse((cx - 3, 64, cx + 3, 70), fill=TAN)
    Save(Outline(van), "van")

    fog = np.zeros((90, 480, 4), np.uint8)
    y, x = np.mgrid[0:90, 0:480]
    t = x / 480 * 2 * np.pi
    value = 0.5 + 0.28 * np.sin(t * 2 + np.sin(y / 11)) + 0.22 * np.sin(t * 5 + y / 15) + 0.12 * np.sin(t * 9 - y / 8)
    value *= np.sin(np.clip(y / 90, 0, 1) * np.pi)
    threshold = np.tile(BAYER, (23, 120))[:90, :480]
    level = np.clip(np.round(value * 4 + threshold), 0, 4)
    fog[..., :3] = (120, 122, 150)
    fog[..., 3] = level * 17
    Image.fromarray(fog).save(OUT / "fog.png")


def VanInside():
    """Where the firm drinks its tea. Hooks for caps go along the rail."""
    w, h = 480, 320
    image = Image.new("RGBA", (w, h), (*INK, 255))
    d = ImageDraw.Draw(image)
    Rect(d, 40, 20, 400, 236, (74, 44, 50))
    for x in range(40, 440, 25):
        Rect(d, x, 20, 24, 236, Mix((78, 46, 52), (94, 58, 58), (x * 7 % 11) / 11))
        Rect(d, x + 24, 20, 1, 236, (46, 27, 40))
    Rect(d, 40, 20, 400, 8, (54, 32, 44))
    Rect(d, 56, 60, 368, 8, OAK)
    Rect(d, 56, 60, 368, 2, TAN)
    Rect(d, 56, 67, 368, 1, UMBER)
    Rect(d, 24, 256, 432, 40, (56, 36, 46))
    Rect(d, 24, 256, 432, 3, WOOD)
    for x in range(30, 420, 37):
        Rect(d, x, 262, 30, 1, (40, 25, 38))
        Rect(d, x + 12, 274, 24, 1, (40, 25, 38))
    # A tea chest, a primus, and the big pot
    Rect(d, 356, 206, 70, 52, OAK)
    Rect(d, 356, 206, 70, 6, TAN)
    for y in (224, 240):
        Rect(d, 356, y, 70, 1, UMBER)
    Rect(d, 356, 206, 3, 52, WOOD)
    Rect(d, 423, 206, 3, 52, WOOD)
    pot = New(60, 40)
    p = ImageDraw.Draw(pot)
    p.ellipse((14, 10, 46, 36), fill=(70, 104, 100))
    p.ellipse((18, 13, 30, 24), fill=(120, 158, 146))
    Rect(p, 24, 6, 12, 5, (52, 80, 84))
    Rect(p, 28, 3, 4, 4, LAMP)
    p.line((44, 24, 52, 16, 56, 14), fill=(70, 104, 100), width=4)
    p.arc((4, 12, 22, 32), 60, 300, fill=(52, 80, 84), width=3)
    image.alpha_composite(Outline(pot), (362, 171))
    # Rolled rug, ropes and a stack of dust sheets
    Rect(d, 52, 176, 18, 82, (132, 44, 54))
    Rect(d, 52, 176, 5, 82, (168, 76, 78))
    d.ellipse((52, 170, 69, 182), fill=DARKRED, outline=TAN)
    d.ellipse((57, 173, 64, 179), outline=TAN)
    for i, tone in enumerate((BONE, (206, 190, 160), (178, 160, 142))):
        Rect(d, 78 + i, 246 - i * 9, 50 - i * 3, 9, tone)
        Rect(d, 78 + i, 253 - i * 9, 50 - i * 3, 1, UMBER)
    Save(image, "van_inside")

    # Mr Grubb himself
    grubb = New(64, 92)
    d = ImageDraw.Draw(grubb)
    Rect(d, 14, 74, 14, 16, (62, 50, 66))
    Rect(d, 36, 74, 14, 16, (62, 50, 66))
    Rect(d, 11, 86, 18, 5, (38, 28, 40))
    Rect(d, 35, 86, 18, 5, (38, 28, 40))
    d.ellipse((6, 38, 57, 84), fill=(96, 84, 74))
    Rect(d, 28, 42, 8, 38, BONE)
    d.ellipse((6, 38, 24, 80), fill=(118, 104, 88))
    for y in (52, 62, 72):
        Rect(d, 24, y, 2, 2, LAMP)
    d.ellipse((17, 10, 46, 42), fill=SKIN)
    Rect(d, 14, 24, 4, 7, SKINSHADE)
    Rect(d, 46, 24, 4, 7, SKINSHADE)
    d.ellipse((27, 22, 37, 32), fill=(222, 142, 118))
    Rect(d, 24, 21, 2, 3, INK)
    Rect(d, 38, 21, 2, 3, INK)
    d.polygon((18, 31, 31, 28, 45, 31, 47, 38, 36, 35, 31, 37, 27, 35, 16, 38), fill=(214, 208, 196))
    Rect(d, 15, 9, 33, 9, (74, 58, 58))
    Rect(d, 18, 5, 27, 5, (96, 76, 66))
    Rect(d, 12, 17, 39, 2, (38, 28, 40))
    d.line((12, 52, 6, 62, 18, 66), fill=(118, 104, 88), width=7)
    Rect(d, 16, 60, 10, 10, BONE)
    Rect(d, 25, 62, 4, 5, BONE)
    Rect(d, 17, 60, 8, 2, (120, 72, 48))
    Save(Outline(grubb), "grubb")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for make in (Floors, Walls, Decorations, Rugs, Marks, Door, Furniture, Sons, Tenant, Face, Lights, Paper, Flask, Signs, House, VanInside):
        make()
    print(f"{len(list(OUT.glob('*.png')))} pictures in {OUT}")
