"""Draws the arcade, and shrinks the clips make_clips.py recorded. Needs Pillow. Run from the repo root:
    python game/arcade/tools/make_art.py"""
import glob
import os
import random

import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.getcwd())
from game.arcade.catalog import CATALOG

OUT = "game/arcade/art/"
CLEAR = (0, 0, 0, 0)
OUTLINE = (16, 12, 28)
W, H = 480, 270
FLOOR = 192


def Mix(a, b, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def Room():
    random.seed(4)
    image = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(image)
    top, bottom = (22, 15, 44), (52, 30, 82)
    bayer = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
    for y in range(FLOOR):
        for x in range(W):
            level = y / FLOOR * 7 + bayer[(x % 4) + (y % 4) * 4] / 16
            image.putpixel((x, y), Mix(top, bottom, int(level) / 7))
    # Wall panels and a stripe of old arcade carpet pattern
    for x in range(0, W, 48):
        d.line((x, 0, x, FLOOR), fill=(26, 17, 50))
        d.line((x + 1, 0, x + 1, FLOOR), fill=(60, 38, 94))
    d.rectangle((0, FLOOR - 6, W, FLOOR - 1), fill=(30, 20, 54))
    d.line((0, FLOOR - 6, W, FLOOR - 6), fill=(92, 58, 130))
    # Carpet
    d.rectangle((0, FLOOR, W, H), fill=(28, 18, 48))
    for _ in range(230):
        x, y = random.randrange(W), random.randrange(FLOOR + 3, H)
        if abs(x - W // 2) < 150 and y > FLOOR + 8:
            continue   # Calm behind the text
        color = random.choice([(66, 40, 104), (40, 74, 112), (104, 44, 92), (92, 80, 60)])
        shape = random.randrange(3)
        if shape == 0:
            d.line((x, y, x + 4, y - 2), fill=color)
        elif shape == 1:
            d.point([(x, y), (x + 1, y + 1), (x + 2, y)], fill=color)
        else:
            d.rectangle((x, y, x + 1, y + 1), fill=color)
    image.save(OUT + "room.png")


def Cabinet(entry):
    """84 x 138. The screen is a 72 x 40 hole at (6, 34)."""
    c = entry.color
    dark, mid, light = Mix(c, OUTLINE, 0.72), Mix(c, OUTLINE, 0.42), Mix(c, (255, 255, 255), 0.35)
    image = Image.new("RGBA", (84, 138), CLEAR)
    d = ImageDraw.Draw(image)
    d.polygon([(3, 0), (80, 0), (83, 5), (83, 78), (80, 92), (80, 137), (3, 137), (3, 92), (0, 78), (0, 5)], fill=OUTLINE)
    d.polygon([(4, 1), (79, 1), (82, 5), (82, 78), (79, 91), (79, 135), (4, 135), (4, 91), (1, 78), (1, 5)], fill=dark)
    d.line((1, 6, 1, 78), fill=mid)
    d.line((82, 6, 82, 78), fill=mid)
    # Marquee, where the selector writes the name
    d.rectangle((4, 4, 79, 24), fill=OUTLINE)
    d.rectangle((5, 5, 78, 23), fill=mid)
    d.line((5, 5, 78, 5), fill=light)
    # Bezel and screen
    d.rectangle((3, 28, 80, 78), fill=(20, 16, 32))
    d.rectangle((3, 28, 80, 28), fill=(58, 48, 84))
    d.rectangle((6, 34, 77, 73), fill=CLEAR)
    # Control panel
    d.polygon([(1, 80), (82, 80), (79, 94), (4, 94)], fill=mid)
    d.line((1, 80, 82, 80), fill=light)
    d.line((22, 83, 22, 87), fill=(210, 210, 220))
    d.rectangle((20, 80, 24, 83), fill=(226, 62, 70))
    d.point((21, 81), fill=(255, 190, 190))
    d.line((18, 88, 26, 88), fill=OUTLINE)
    for i, color in enumerate(((250, 214, 84), (92, 208, 232), (240, 240, 244))):
        x = 46 + i * 9
        d.rectangle((x, 85, x + 4, 87), fill=OUTLINE)
        d.rectangle((x, 84, x + 4, 86), fill=color)
    # Body, side art and coin door
    for i in range(3):
        d.line((8 + i * 5, 134, 26 + i * 5, 98), fill=mid)
        d.line((76 - i * 5, 134, 58 - i * 5, 98), fill=mid)
    d.rectangle((31, 102, 52, 128), fill=OUTLINE)
    d.rectangle((32, 103, 51, 127), fill=(54, 48, 72))
    for x in (35, 44):
        d.rectangle((x, 107, x + 4, 113), fill=(236, 92, 60))
        d.line((x + 2, 108, x + 2, 112), fill=(255, 220, 150))
    d.rectangle((36, 118, 47, 124), fill=(24, 20, 36))
    d.line((4, 135, 79, 135), fill=Mix(dark, OUTLINE, 0.5))
    image.save(OUT + f"cabinet_{entry.key}.png")


Room()
for item in CATALOG:
    Cabinet(item)
for path in glob.glob(OUT + "clip_*.png"):
    clip = Image.open(path)
    if clip.mode != "P":
        clip.convert("RGB").quantize(96, dither=Image.Dither.NONE).save(path, optimize=True)
