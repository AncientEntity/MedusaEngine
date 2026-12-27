"""Palette, pixel text and small drawing helpers. Layout everywhere uses pixels from the top left of a 640x360 screen."""
from functools import lru_cache

import pygame

from game.core.fontdata import SMALL, BIG

W, H = 640, 360

INK = (20, 18, 31)
NIGHT = (35, 31, 58)
PLUM = (59, 47, 85)
WOOD_DARK = (58, 36, 48)
WOOD = (95, 58, 53)
WOOD_LIGHT = (142, 90, 63)
WOOD_HI = (185, 127, 80)
PAPER = (240, 226, 192)
PAPER_DARK = (205, 180, 139)
PAPER_INK = (52, 38, 50)
FADED = (128, 104, 96)
RED = (200, 65, 47)
RED_DARK = (138, 42, 51)
GOLD = (234, 176, 74)
GHOST = (214, 240, 230)
GHOST_MID = (143, 199, 196)
GHOST_DARK = (79, 135, 150)
LEAD_LIGHT = (184, 190, 202)
LEAD = (122, 129, 146)
LEAD_DARK = (71, 74, 94)
GREEN = (74, 138, 92)
WHITE = (255, 250, 238)

SMALL_LINE = 11   # Comfortable distance between lines of small text


def _Rows(font, char):
    source = BIG if font == "big" else SMALL
    if font == "big":
        char = char.upper()     # It only has capitals
    return source.get(char, source["?"]).split(" ")


@lru_cache(maxsize=None)
def _GlyphWidth(font, char):
    return len(_Rows(font, char)[0])


@lru_cache(maxsize=None)
def _Glyph(font, char, color):
    rows = _Rows(font, char)
    surface = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row):
            if pixel == "X":
                surface.set_at((x, y), color)
    return surface


def TextWidth(text, font="small"):
    if not text:
        return 0
    return sum(_GlyphWidth(font, c) + 1 for c in text) - 1


# align: 0 is left, 0.5 centre and 1 right of x. Returns the x after the text.
def Text(surface, text, x, y, color=PAPER_INK, font="small", align=0, shadow=None):
    x = int(x - TextWidth(text, font) * align)
    if shadow:
        Text(surface, text, x + 1, y + 1, shadow, font)
    for char in text:
        surface.blit(_Glyph(font, char, color), (x, y))
        x += _GlyphWidth(font, char) + 1
    return x


@lru_cache(maxsize=512)
def Wrap(text, width, font="small"):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            attempt = f"{line} {word}" if line else word
            if TextWidth(attempt, font) > width and line:
                lines.append(line)
                line = word
            else:
                line = attempt
        lines.append(line)
    return tuple(lines)


def TextBlock(surface, text, x, y, width, color=PAPER_INK, align=0, lineHeight=SMALL_LINE):
    for line in Wrap(text, width):
        Text(surface, line, x + width * align, y, color, align=align)
        y += lineHeight
    return y


# A finished surface with text on it, optionally enlarged. The outline keeps it readable over anything.
def TextSurface(text, color, font="small", scale=1, outline=None):
    height = 12 if font == "big" else 10
    surface = pygame.Surface((TextWidth(text, font) + 4, height + 2), pygame.SRCALPHA)
    if outline:
        for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (2, 2), (0, 2), (2, 0)):
            Text(surface, text, dx, dy, outline, font)
    Text(surface, text, 1, 1, color, font)
    return pygame.transform.scale_by(surface, scale) if scale != 1 else surface


def Paper(surface, rect, fill=PAPER, edge=PAPER_DARK, shadow=True):
    x, y, w, h = rect
    if shadow:
        pygame.draw.rect(surface, (*INK, 110), (x + 2, y + 2, w, h))
    pygame.draw.rect(surface, fill, (x + 1, y, w - 2, h))
    pygame.draw.rect(surface, fill, (x, y + 1, w, h - 2))
    pygame.draw.line(surface, edge, (x + 1, y + h - 1), (x + w - 2, y + h - 1))
    pygame.draw.line(surface, edge, (x + w - 1, y + 1), (x + w - 1, y + h - 2))


def WoodPanel(surface, rect, fill=WOOD, light=WOOD_LIGHT, dark=WOOD_DARK):
    x, y, w, h = rect
    pygame.draw.rect(surface, INK, rect)
    pygame.draw.rect(surface, dark, (x + 1, y + 1, w - 2, h - 2))
    pygame.draw.rect(surface, light, (x + 1, y + 1, w - 3, h - 3))
    pygame.draw.rect(surface, fill, (x + 2, y + 2, w - 4, h - 4))


# One piece of metal type, seen from its printing face.
def Sort(surface, char, x, y, w=17, h=20, face=LEAD_LIGHT, body=LEAD, dark=LEAD_DARK, ink=INK):
    pygame.draw.rect(surface, INK, (x, y, w, h))
    pygame.draw.rect(surface, dark, (x + 1, y + 1, w - 2, h - 2))
    pygame.draw.rect(surface, face, (x + 1, y + 1, w - 3, h - 5))
    pygame.draw.rect(surface, body, (x + 1, y + h - 4, w - 3, 2))
    if char:
        glyph = _Glyph("big", char, ink)
        surface.blit(glyph, (x + (w - 1 - glyph.get_width()) // 2, y + (h - 3 - 10) // 2 + 1))


def Coin(surface, x, y):
    pygame.draw.rect(surface, (158, 104, 44), (x + 1, y, 4, 7))
    pygame.draw.rect(surface, (158, 104, 44), (x, y + 1, 6, 5))
    pygame.draw.rect(surface, GOLD, (x + 1, y + 1, 4, 5))
    pygame.draw.rect(surface, WHITE, (x + 2, y + 2, 1, 2))


# Label of a key on the keyboard, returns the x after it.
def KeyCap(surface, label, x, y):
    w = TextWidth(label) + 8
    pygame.draw.rect(surface, INK, (x, y, w, 13))
    pygame.draw.rect(surface, PAPER_DARK, (x + 1, y + 1, w - 2, 11))
    pygame.draw.rect(surface, PAPER, (x + 1, y + 1, w - 2, 9))
    Text(surface, label, x + 4, y + 2, PAPER_INK)
    return x + w


# Entity position (centre based, as the engine wants it) for a top left corner and size.
def Place(x, y, w, h):
    return [x + w / 2 - W / 2, y + h / 2 - H / 2]
