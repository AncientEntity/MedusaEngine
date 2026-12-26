"""A 5x7 pixel font, stored as columns with the lowest bit at the top. Drawn at the game's own resolution, so it stays crisp."""
from functools import lru_cache

import pygame

from game.tilldeath.assets import INK

_COLUMNS = {
    "!": "5F", '"': "07 00 07", "#": "14 7F 14 7F 14", "$": "24 2A 7F 2A 12", "%": "23 13 08 64 62", "&": "36 49 56 20 50",
    "'": "07", "(": "1C 22 41", ")": "41 22 1C", "*": "2A 1C 7F 1C 2A", "+": "08 08 3E 08 08", ",": "80 60", "-": "08 08 08 08",
    ".": "60 60", "/": "60 10 08 04 03", "0": "3E 51 49 45 3E", "1": "42 7F 40", "2": "62 51 49 49 46", "3": "22 41 49 49 36",
    "4": "18 14 12 7F 10", "5": "27 45 45 45 39", "6": "3C 4A 49 49 30", "7": "01 71 09 05 03", "8": "36 49 49 49 36",
    "9": "06 49 49 29 1E", ":": "36 36", ";": "80 76 36", "<": "08 14 22 41", "=": "14 14 14 14", ">": "41 22 14 08",
    "?": "02 01 51 09 06", "@": "32 49 79 41 3E", "A": "7E 11 11 11 7E", "B": "7F 49 49 49 36", "C": "3E 41 41 41 22",
    "D": "7F 41 41 22 1C", "E": "7F 49 49 49 41", "F": "7F 09 09 09 01", "G": "3E 41 49 49 7A", "H": "7F 08 08 08 7F",
    "I": "41 7F 41", "J": "20 40 41 3F 01", "K": "7F 08 14 22 41", "L": "7F 40 40 40 40", "M": "7F 02 0C 02 7F",
    "N": "7F 04 08 10 7F", "O": "3E 41 41 41 3E", "P": "7F 09 09 09 06", "Q": "3E 41 51 21 5E", "R": "7F 09 19 29 46",
    "S": "46 49 49 49 31", "T": "01 01 7F 01 01", "U": "3F 40 40 40 3F", "V": "1F 20 40 20 1F", "W": "3F 40 38 40 3F",
    "X": "63 14 08 14 63", "Y": "07 08 70 08 07", "Z": "61 51 49 45 43", "[": "7F 41 41", "]": "41 41 7F", "_": "40 40 40 40",
    "a": "20 54 54 54 78", "b": "7F 48 44 44 38", "c": "38 44 44 44 20", "d": "38 44 44 48 7F", "e": "38 54 54 54 18",
    "f": "08 7E 09 01", "g": "18 A4 A4 A4 7C", "h": "7F 08 04 04 78", "i": "44 7D 40", "j": "80 84 7D", "k": "7F 10 28 44",
    "l": "41 7F 40", "m": "7C 04 18 04 78", "n": "7C 08 04 04 78", "o": "38 44 44 44 38", "p": "FC 24 24 24 18",
    "q": "18 24 24 18 FC", "r": "7C 08 04 04 08", "s": "48 54 54 54 20", "t": "04 3F 44 40 20", "u": "3C 40 40 20 7C",
    "v": "1C 20 40 20 1C", "w": "3C 40 30 40 3C", "x": "44 28 10 28 44", "y": "1C A0 A0 A0 7C", "z": "44 64 54 4C 44",
    "|": "7F", "~": "08 04 08 10 08", " ": "00 00 00",
    "\u2190": "08 1C 3E 08 08", "\u2192": "08 08 3E 1C 08", "\u2191": "08 0C 7E 0C 08", "\u2193": "08 18 3F 18 08",
}
_GLYPHS = {char: [int(column, 16) for column in columns.split()] for char, columns in _COLUMNS.items()}
LINE_HEIGHT = 10


def TextWidth(text):
    return sum(len(_GLYPHS.get(char, _GLYPHS["?"])) + 1 for char in text) - 1


def Wrap(text, width):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            attempt = f"{line} {word}" if line else word
            if line and TextWidth(attempt) > width:
                lines.append(line)
                line = word
            else:
                line = attempt
        lines.append(line)
    return lines


@lru_cache(maxsize=1024)
def RenderText(text, color=(255, 250, 240), scale=1, outline=INK, wrap=None, align="center"):
    """Returns a surface. Cached, so asking for the same text every frame costs nothing."""
    lines = Wrap(text, wrap) if wrap else text.split("\n")
    width = max(1, max(TextWidth(line) for line in lines))
    base = pygame.Surface((width, len(lines) * LINE_HEIGHT - 2), pygame.SRCALPHA)
    for row, line in enumerate(lines):
        spare = width - TextWidth(line)
        x = {"center": spare // 2, "left": 0, "right": spare}[align]
        for char in line:
            glyph = _GLYPHS.get(char, _GLYPHS["?"])
            for column, bits in enumerate(glyph):
                for y in range(8):
                    if bits >> y & 1:
                        base.set_at((x + column, row * LINE_HEIGHT + y), color)
            x += len(glyph) + 1
    if scale != 1:
        base = pygame.transform.scale(base, (base.get_width() * scale, base.get_height() * scale))
    if outline is None:
        return base.convert_alpha()
    shape = pygame.mask.from_surface(base).to_surface(setcolor=outline, unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((base.get_width() + 2, base.get_height() + 2 + (scale - 1)), pygame.SRCALPHA)
    for dx in (0, 1, 2):
        for dy in range(0, 3 + scale - 1):
            out.blit(shape, (dx, dy))
    out.blit(base, (1, 1))
    return out.convert_alpha()
