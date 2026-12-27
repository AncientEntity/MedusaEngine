"""Draws the font, logo, panels, buttons and icons into game/jellylinks/art. Needs numpy and Pillow.

    python game/jellylinks/tools/make_ui.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")
INK = (38, 24, 62)

# Nine rows each: seven above the baseline and two below. Every glyph is as wide as its longest row.
GLYPHS = {
    "A": " ### |## ##|## ##|#####|## ##|## ##|## ##", "B": "#### |## ##|## ##|#### |## ##|## ##|#### ",
    "C": " ####|##   |##   |##   |##   |##   | ####", "D": "#### |## ##|## ##|## ##|## ##|## ##|#### ",
    "E": "#####|##   |##   |#### |##   |##   |#####", "F": "#####|##   |##   |#### |##   |##   |##   ",
    "G": " ####|##   |##   |## ##|## ##|## ##| ####", "H": "## ##|## ##|## ##|#####|## ##|## ##|## ##",
    "I": "####| ## | ## | ## | ## | ## |####", "J": "  ###|   ##|   ##|   ##|## ##|## ##| ### ",
    "K": "## ##|## ##|#### |###  |#### |## ##|## ##", "L": "##   |##   |##   |##   |##   |##   |#####",
    "M": "##   ##|### ###|#######|## # ##|##   ##|##   ##|##   ##", "N": "##  ##|### ##|######|## ###|##  ##|##  ##|##  ##",
    "O": " ### |## ##|## ##|## ##|## ##|## ##| ### ", "P": "#### |## ##|## ##|#### |##   |##   |##   ",
    "Q": " ### |## ##|## ##|## ##|## ##|## ##| ### |   ##", "R": "#### |## ##|## ##|#### |## ##|## ##|## ##",
    "S": " ####|##   |##   | ### |   ##|   ##|#### ", "T": "######|  ##  |  ##  |  ##  |  ##  |  ##  |  ##  ",
    "U": "## ##|## ##|## ##|## ##|## ##|## ##| ### ", "V": "## ##|## ##|## ##|## ##|## ##| ### |  #  ",
    "W": "##   ##|##   ##|##   ##|## # ##|#######|### ###|##   ##", "X": "## ##|## ##| ### |  #  | ### |## ##|## ##",
    "Y": "##  ##|##  ##|##  ##| #### |  ##  |  ##  |  ##  ", "Z": "#####|   ##|  ## | ##  |##   |##   |#####",
    "a": "     |     | ### |   ##| ####|## ##| ####", "b": "##   |##   |#### |## ##|## ##|## ##|#### ",
    "c": "    |    | ###|##  |##  |##  | ###", "d": "   ##|   ##| ####|## ##|## ##|## ##| ####",
    "e": "     |     | ### |## ##|#####|##   | ### ", "f": "  ##| ## |####| ## | ## | ## | ## ",
    "g": "     |     | ####|## ##|## ##|## ##| ####|   ##| ### ", "h": "##   |##   |#### |## ##|## ##|## ##|## ##",
    "i": "##|  |##|##|##|##|##", "j": "  ##|    |  ##|  ##|  ##|  ##|  ##|  ##|### ",
    "k": "##   |##   |## ##|#### |###  |#### |## ##", "l": "## |## |## |## |## |## | ##",
    "m": "       |       |###### |## # ##|## # ##|## # ##|## # ##", "n": "     |     |#### |## ##|## ##|## ##|## ##",
    "o": "     |     | ### |## ##|## ##|## ##| ### ", "p": "     |     |#### |## ##|## ##|## ##|#### |##   |##   ",
    "q": "     |     | ####|## ##|## ##|## ##| ####|   ##|   ##", "r": "    |    |## #|####|##  |##  |##  ",
    "s": "     |     | ####|##   | ### |   ##|#### ", "t": " ## | ## |####| ## | ## | ## |  ##",
    "u": "     |     |## ##|## ##|## ##|## ##| ####", "v": "     |     |## ##|## ##|## ##| ### |  #  ",
    "w": "       |       |##   ##|## # ##|## # ##|#######| ## ## ", "x": "     |     |## ##| ### |  #  | ### |## ##",
    "y": "     |     |## ##|## ##|## ##|## ##| ####|   ##| ### ", "z": "     |     |#####|  ## | ##  |##   |#####",
    "0": " ### |## ##|## ##|## ##|## ##|## ##| ### ", "1": " ## |### | ## | ## | ## | ## |####",
    "2": " ### |## ##|   ##|  ## | ##  |##   |#####", "3": "#### |   ##|   ##| ### |   ##|   ##|#### ",
    "4": "   ## |  ### | #### |## ## |######|   ## |   ## ", "5": "#####|##   |#### |   ##|   ##|## ##| ### ",
    "6": " ### |##   |##   |#### |## ##|## ##| ### ", "7": "#####|   ##|   ##|  ## |  ## | ##  | ##  ",
    "8": " ### |## ##|## ##| ### |## ##|## ##| ### ", "9": " ### |## ##|## ##| ####|   ##|   ##| ### ",
    ".": "  |  |  |  |  |##|##", ",": "  |  |  |  |  |##|##| #|# ", "!": "##|##|##|##|  |##|##", "?": " ### |## ##|   ##|  ## |  ## |     |  ## ",
    "'": "##|##|# ", '"': "## ##|## ##|#   #", ":": "  |##|##|  |##|##|  ", ";": "  |##|##|  |##|##| #|# ",
    "-": "    |    |    |####|    |    |    ", "+": "      |  ##  |  ##  |######|  ##  |  ##  |      ", "=": "     |     |#####|     |#####|     |     ",
    "/": "   ##|   ##|  ## |  ## | ##  | ##  |##   ", "(": " ##|## |## |## |## |## | ##", ")": "## | ##| ##| ##| ##| ##|## ",
    "%": "##  #|## ##|  ## | ##  |## ##|#  ##|     ", "&": " ##  |# ## | ##  |#### |# ## |# ## | ## #", "*": "     |# # #| ### |#####| ### |# # #|     ",
    "<": "   ##|  ## | ##  |##   | ##  |  ## |   ##", ">": "##   | ##  |  ## |   ##|  ## | ##  |##   ", "#": " # # |#####| # # | # # |#####| # # |     ",
    "[": "###|## |## |## |## |## |###", "]": "###| ##| ##| ##| ##| ##|###", "_": "     |     |     |     |     |     |#####",
}


def Pack(rgba, name):
    Image.fromarray(rgba.astype(np.uint8)).save(os.path.join(ART, name + ".png"), optimize=True)
    print(f"{name}.png {rgba.shape[1]}x{rgba.shape[0]}")


def GlyphArray(character):
    rows = GLYPHS[character].split("|")
    width = max(len(row) for row in rows)
    out = np.zeros((9, width), bool)
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            out[y, x] = mark == "#"
    return out


def Smooth(bitmap):
    """Doubles the size of a bitmap and rounds its corners off (the Scale2x rules)."""
    p = np.pad(bitmap, 1)
    e, b, d, f, h = p[1:-1, 1:-1], p[:-2, 1:-1], p[1:-1, :-2], p[1:-1, 2:], p[2:, 1:-1]
    out = np.zeros((bitmap.shape[0] * 2, bitmap.shape[1] * 2), bool)
    out[0::2, 0::2] = np.where((d == b) & (b != f) & (d != h), d, e)
    out[0::2, 1::2] = np.where((b == f) & (b != d) & (f != h), f, e)
    out[1::2, 0::2] = np.where((d == h) & (d != b) & (h != f), d, e)
    out[1::2, 1::2] = np.where((h == f) & (d != h) & (b != f), f, e)
    return out


def MakeFont():
    """One row per size. font_map lists "size character x width", and rows start at 0, 9 and 27."""
    lines, sheets = [], []
    for size in (1, 2, 4):
        x, parts = 0, []
        for character in GLYPHS:
            glyph = GlyphArray(character)
            if size >= 2:
                glyph = Smooth(glyph)
            if size == 4:
                glyph = Smooth(glyph)
            parts.append(np.pad(glyph, ((0, 0), (0, 1))))
            lines.append(f"{size} {ord(character)} {x} {glyph.shape[1]}")
            x += glyph.shape[1] + 1
        sheets.append(np.concatenate(parts, 1))
    width = max(sheet.shape[1] for sheet in sheets)
    bitmap = np.concatenate([np.pad(sheet, ((0, 0), (0, width - sheet.shape[1]))) for sheet in sheets])
    rgba = np.zeros(bitmap.shape + (4,), np.uint8)
    rgba[bitmap] = 255
    Pack(rgba, "font")
    with open(os.path.join(ART, "font_map"), "w") as file:
        file.write("\n".join(lines))


def Grow(mask, amount):
    out = mask.copy()
    for _ in range(amount):
        p = np.pad(out, 1)
        out = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return out


def MakeLogo():
    """The title, with each letter bobbing on a wave."""
    height, pad = 98, 10
    words, x = [], pad
    canvas = np.zeros((height, 520), bool)
    owner = np.zeros((height, 520), int)
    index = 0
    for character in "Jelly Links":
        if character == " ":
            x += 20
            continue
        glyph = GlyphArray(character)
        for _ in range(3):
            glyph = Smooth(glyph)
        y = int(round(12 + 6 * np.sin(index * 0.9)))
        h, w = glyph.shape
        h = min(h, height - y)
        canvas[y:y + h, x:x + w] |= glyph[:h]
        owner[y:y + h, x:x + w][glyph[:h]] = index + 1
        x += w + 5
        index += 1
    canvas, owner = canvas[:, :x + pad], owner[:, :x + pad]
    rgba = np.zeros(canvas.shape + (4,), np.uint8)
    drop = np.roll(Grow(canvas, 4), 4, 0)
    rgba[drop] = (24, 12, 48, 255)
    rgba[Grow(canvas, 4)] = (*INK, 255)
    rgba[Grow(canvas, 2)] = (255, 246, 223, 255)
    ys = np.mgrid[0:canvas.shape[0], 0:canvas.shape[1]][0]
    warm = [(255, 224, 110), (255, 184, 62), (255, 140, 66), (246, 94, 92)]
    cool = [(178, 255, 236), (96, 230, 220), (52, 184, 214), (62, 124, 210)]
    for i in range(1, index + 1):
        mine = owner == i
        if not mine.any():
            continue
        top, bottom = np.nonzero(mine)[0].min(), np.nonzero(mine)[0].max()
        ramp = cool if i > 5 else warm
        step = np.clip((ys - top) * len(ramp) // max(1, bottom - top + 1), 0, len(ramp) - 1)
        for s, color in enumerate(ramp):
            rgba[mine & (step == s)] = (*color, 255)
        inner = mine & ~np.roll(mine, 2, 0) & ~np.roll(mine, 2, 1)
        rgba[inner] = (255, 255, 255, 255)
    Pack(rgba, "logo")


def RoundRect(size, radius, fill, border=None, light=None, shade=None):
    n = 4
    w, h = size
    image = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, w * n - 1, h * n - 1), radius * n, fill=border or fill)
    if border:
        draw.rounded_rectangle((n, n, (w - 1) * n - 1, (h - 1) * n - 1), (radius - 1) * n, fill=light or fill)
        draw.rounded_rectangle((n, 2 * n, (w - 1) * n - 1, (h - 1) * n - 1), (radius - 1) * n, fill=shade or fill)
        draw.rounded_rectangle((n, 2 * n, (w - 1) * n - 1, (h - 3) * n - 1), (radius - 1) * n, fill=fill)
    return Harden(image, n)


def Harden(image, n):
    small = np.array(image.resize((image.width // n, image.height // n), Image.BOX)).astype(int)
    alpha = small[..., 3] >= 128
    return np.dstack([small[..., :3], alpha * 255]).astype(np.uint8)


def MakePanels():
    """Nine slices, 24x24 with 8 pixel corners: panel, dark panel, button, selected button, card, slot."""
    styles = [
        ((58, 42, 104, 255), (*INK, 255), (142, 118, 214, 255), (40, 28, 78, 255)),
        ((34, 24, 62, 255), (16, 10, 34, 255), (70, 54, 118, 255), (24, 16, 46, 255)),
        ((92, 74, 160, 255), (*INK, 255), (158, 138, 226, 255), (62, 48, 118, 255)),
        ((255, 178, 62, 255), (*INK, 255), (255, 232, 150, 255), (226, 118, 56, 255)),
        ((255, 246, 223, 255), (*INK, 255), (255, 255, 255, 255), (232, 208, 178, 255)),
        ((74, 66, 92, 255), (*INK, 255), (112, 102, 132, 255), (52, 46, 68, 255)),
    ]
    Pack(np.concatenate([RoundRect((24, 24), 7, fill, border, light, shade) for fill, border, light, shade in styles], 1), "panels")


def Icon(draw_function, size=20, outline=True):
    n = 8
    image = Image.new("RGBA", (size * n, size * n), (0, 0, 0, 0))
    draw_function(ImageDraw.Draw(image), size * n / 20)
    out = Harden(image, n)
    if outline:
        solid = out[..., 3] > 0
        edge = Grow(solid, 1) & ~solid
        out[edge] = (*INK, 255)
    return out


def Ellipse(draw, s, x, y, rx, ry, color):
    draw.ellipse(((x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s), fill=color)


def Poly(draw, s, points, color):
    draw.polygon([(x * s, y * s) for x, y in points], fill=color)


def Star(cx, cy, outer, inner, points=5, turn=-np.pi / 2):
    return [(cx + np.cos(turn + i * np.pi / points) * (outer if i % 2 == 0 else inner),
             cy + np.sin(turn + i * np.pi / points) * (outer if i % 2 == 0 else inner)) for i in range(points * 2)]


def MakeIcons():
    """20x20 each. The order has to match ICONS in game/jellylinks/ui.py."""
    def Bubble(full):
        def Draw(d, s):
            Ellipse(d, s, 10, 10, 7.6, 7.6, "#5ee0f0" if full else "#4b4370")
            Ellipse(d, s, 10, 11, 6.2, 5.8, "#28b0dc" if full else "#3a3358")
            if full:
                Ellipse(d, s, 7.4, 6.8, 2.2, 1.8, "#ffffff")
                Ellipse(d, s, 13, 14, 1.4, 1.2, "#b8f8ff")
        return Draw
    def Life(d, s):
        for x in (5.5, 10, 14.5):
            Ellipse(d, s, x, 15, 1.5, 3, "#ff7d4d")
        Ellipse(d, s, 10, 9, 7.5, 7, "#ffb03b")
        d.rectangle((2.4 * s, 11.5 * s, 17.6 * s, 14 * s), fill="#fff0c9")
        Ellipse(d, s, 7.6, 8.8, 1.2, 2, "#2b1b3d"); Ellipse(d, s, 12.4, 8.8, 1.2, 2, "#2b1b3d")
        Ellipse(d, s, 6.5, 4.6, 1.8, 1.2, "#fff6df")
    def Pearl(d, s):
        Ellipse(d, s, 10, 10, 6.5, 6.5, "#f7b8e0"); Ellipse(d, s, 9.6, 9, 5.6, 5.2, "#fff3fb"); Ellipse(d, s, 7.6, 7, 1.8, 1.4, "#ffffff")
    def Spike(d, s):
        Poly(d, s, Star(10, 10, 9, 4.6, 9), "#b58bff"); Ellipse(d, s, 10, 10, 4.6, 4.6, "#7a45d6"); Ellipse(d, s, 8.6, 8.4, 1.4, 1.2, "#ffffff")
    def Puff(d, s):
        for x, y, r in ((6, 11.5, 4), (14, 11.5, 4), (10, 9, 5.2), (10, 13, 4)):
            Ellipse(d, s, x, y, r, r, "#f4f9ff")
        for x in (6, 10, 14):
            Poly(d, s, ((x - 1, 18), (x + 1, 18), (x, 15.2)), "#8fd0ff")
        Ellipse(d, s, 8.4, 7.2, 2, 1.4, "#ffffff")
    def Dash(d, s):
        Poly(d, s, ((11.5, 1.5), (3.5, 11.5), (9, 11.5), (7, 18.5), (16.5, 8), (10.8, 8), (14, 1.5)), "#ffe23d")
        Poly(d, s, ((11.5, 1.5), (3.5, 11.5), (6, 11.5), (13, 1.5)), "#fffbd0")
    def Anchor(d, s):
        d.arc((3 * s, 5 * s, 17 * s, 18 * s), 10, 170, fill="#8ba3c9", width=int(2.8 * s))
        d.rectangle((8.8 * s, 6 * s, 11.2 * s, 17 * s), fill="#a9bfe0"); d.rectangle((5.5 * s, 7.2 * s, 14.5 * s, 9.2 * s), fill="#a9bfe0")
        Ellipse(d, s, 10, 4.4, 2.8, 2.8, "#a9bfe0"); Ellipse(d, s, 10, 4.4, 1.1, 1.1, "#26183e")
    def Whirl(d, s):
        Ellipse(d, s, 10, 10, 8, 8, "#158a95")
        points = [(10 + np.cos(a) * a * 0.62, 10 + np.sin(a) * a * 0.62) for a in np.linspace(0.4, 12, 90)]
        for x, y in points:
            Ellipse(d, s, x, y, 1.15, 1.15, "#b8fff2")
    def Medal(light, main, dark):
        def Draw(d, s):
            Poly(d, s, ((5, 1.5), (9, 1.5), (11.5, 8), (8, 9)), "#ff5d73"); Poly(d, s, ((15, 1.5), (11, 1.5), (8.5, 8), (12, 9)), "#5ec8ff")
            Ellipse(d, s, 10, 12, 6.4, 6.4, dark); Ellipse(d, s, 10, 11.6, 5.7, 5.7, main); Poly(d, s, Star(10, 11.8, 4.4, 1.9), light)
        return Draw
    def StarIcon(d, s):
        Poly(d, s, Star(10, 10.8, 9, 4.2), "#ffd23d"); Poly(d, s, Star(9.4, 9.8, 5.4, 2.6), "#fff3a8")
    def Lock(d, s):
        d.arc((5 * s, 2 * s, 15 * s, 13 * s), 180, 360, fill="#c9c2dd", width=int(2.4 * s))
        d.rounded_rectangle((3.5 * s, 8 * s, 16.5 * s, 18 * s), 2 * s, fill="#ffc53d"); Ellipse(d, s, 10, 12, 1.6, 1.6, "#26183e"); d.rectangle((9.3 * s, 12 * s, 10.7 * s, 15.5 * s), fill="#26183e")
    def Check(d, s):
        d.line([(4 * s, 10.5 * s), (8.4 * s, 15 * s), (16 * s, 5 * s)], fill="#6cf08a", width=int(3.2 * s), joint="curve")
    def ShotIcon(kind):
        def Draw(d, s):
            if kind == 0:
                d.line([(2.5 * s, 14.5 * s), (15 * s, 14.5 * s)], fill="#ffffff", width=int(2.2 * s))
                Poly(d, s, ((13, 10.6), (18.4, 14.5), (13, 18.4)), "#ffffff")
            else:
                peak = 9 if kind == 1 else 1.5
                points = [(3 + 11.5 * t, 16 - (16 - peak) * 4 * t * (1 - t)) for t in np.linspace(0, 0.93, 20)]
                d.line([(x * s, y * s) for x, y in points], fill="#ffffff", width=int(2.2 * s), joint="curve")
                Poly(d, s, ((10.4, 12.4), (17.4, 12), (14.6, 18.4)), "#ffffff")
        return Draw
    icons = [Bubble(True), Bubble(False), Life, Pearl, Spike, Puff, Dash, Anchor, Whirl,
             Medal("#fff6c0", "#ffcf3d", "#d8902a"), Medal("#ffffff", "#c8d2e8", "#8792b4"), Medal("#ffd9b0", "#e09458", "#a85c38"),
             StarIcon, Lock, Check, ShotIcon(0), ShotIcon(1), ShotIcon(2)]
    Pack(np.concatenate([Icon(icon) for icon in icons], 1), "icons")


def MakeEffects():
    """16x16 each. The order has to match EFFECTS in game/jellylinks/ui.py."""
    def BubbleRing(r):
        def Draw(d, s):
            Ellipse(d, s, 10, 10, r, r, "#c8f8ff"); Ellipse(d, s, 10, 10, r - 1.7, r - 1.7, (90, 190, 230, 255)); Ellipse(d, s, 10 - r * 0.35, 10 - r * 0.4, r * 0.28, r * 0.25, "#ffffff")
        return Draw
    def Dot(color, r):
        return lambda d, s: Ellipse(d, s, 10, 10, r, r, color)
    def Spark(color, size):
        return lambda d, s: Poly(d, s, Star(10, 10, size, size * 0.3, 4), color)
    effects = [BubbleRing(8), BubbleRing(5), Dot("#ffffff", 7), Dot("#e4f4ff", 4.5), Spark("#fff3a8", 9.5), Spark("#ffffff", 6),
               Dot("#ff9d2e", 5), Dot("#6cc8ff", 5), Dot("#ff5d73", 4)]
    Pack(np.concatenate([Icon(effect, 16, False) for effect in effects], 1), "effects")

    # Shadows, from high in the air to touching the ground
    shadows = []
    for size in (0.45, 0.65, 0.85, 1.0):
        n = 4
        image = Image.new("RGBA", (28 * n, 16 * n), (0, 0, 0, 0))
        w, h = 11 * size * n, 5.5 * size * n
        ImageDraw.Draw(image).ellipse((14 * n - w, 8 * n - h, 14 * n + w, 8 * n + h), fill=(20, 10, 40, 255))
        out = Harden(image, n)
        out[..., 3] = out[..., 3] * 0.42
        shadows.append(out)
    Pack(np.concatenate(shadows, 1), "shadow")


if __name__ == "__main__":
    MakeFont()
    MakeLogo()
    MakePanels()
    MakeIcons()
    MakeEffects()
