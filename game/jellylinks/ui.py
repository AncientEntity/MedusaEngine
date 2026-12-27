"""Draws text, panels and icons in the game's own pixel font. Results are cached, so don't draw onto them."""
import pygame

from game.jellylinks.assets import Frames, Image

SCREEN_SIZE = (640, 360)

INK = (38, 24, 62)
WHITE = (255, 255, 255)
CREAM = (255, 246, 223)
GOLD = (255, 206, 84)
ORANGE = (255, 160, 72)
AQUA = (126, 236, 232)
PINK = (255, 134, 150)
GREY = (166, 156, 194)
GREEN = (124, 240, 146)

PANEL, PANEL_DARK, BUTTON, BUTTON_SELECTED, CARD, SLOT = range(6)

ICONS = ("bubble", "bubble_empty", "life", "pearl", "spike", "puff", "dash", "anchor", "whirl",
         "gold", "silver", "bronze", "star", "lock", "check", "shot0", "shot1", "shot2")
EFFECTS = ("bubble", "bubble_small", "white", "mist", "spark", "glint", "ember", "drop", "pop")

FONT_ROWS = {1: 0, 2: 9, 4: 27}

_glyphs = {}
_textCache = {}
_panelCache = {}


def _LoadFont():
    sheet = Image("font")
    with open("game/jellylinks/art/font_map") as file:
        for line in file:
            size, character, x, width = (int(value) for value in line.split())
            _glyphs[(size, chr(character))] = sheet.subsurface((x, FONT_ROWS[size], width, 9 * size))


def TextWidth(text, size=1):
    if not _glyphs:
        _LoadFont()
    width = 0
    for character in text:
        glyph = _glyphs.get((size, character))
        width += (glyph.get_width() if glyph else 3 * size) + size
    return max(1, width - size)


def Text(text, size=1, color=WHITE, outline=INK) -> pygame.Surface:
    """size is 1, 2 or 4. The surface has a border for the outline, even without one."""
    key = (text, size, color, outline)
    if key in _textCache:
        return _textCache[key]
    if len(_textCache) > 600:
        _textCache.clear()
    border = 1 if size == 1 else 2
    plain = pygame.Surface((TextWidth(text, size) + border * 2, 9 * size + border * 2), pygame.SRCALPHA)
    x = border
    for character in text:
        glyph = _glyphs.get((size, character))
        if glyph:
            plain.blit(glyph, (x, border))
        x += (glyph.get_width() if glyph else 3 * size) + size
    mask = pygame.mask.from_surface(plain)
    result = pygame.Surface(plain.get_size(), pygame.SRCALPHA)
    if outline:
        edge = mask.to_surface(setcolor=outline, unsetcolor=(0, 0, 0, 0))
        for dx in range(-border, border + 1):
            for dy in range(-border, border + 1):
                if abs(dx) + abs(dy) <= border + (1 if size > 1 else 0):
                    result.blit(edge, (dx, dy))
    result.blit(mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0)), (0, 0))
    _textCache[key] = result
    return result


def DrawText(target, text, position, size=1, color=WHITE, outline=INK, align="center"):
    surface = Text(text, size, color, outline)
    x, y = position
    if align == "center":
        x -= surface.get_width() // 2
    elif align == "right":
        x -= surface.get_width()
    target.blit(surface, (round(x), round(y)))
    return surface.get_width()


def WrapText(text, width, size=1):
    lines, line = [], ""
    for word in text.split():
        longer = f"{line} {word}".strip()
        if line and TextWidth(longer, size) > width:
            lines.append(line)
            line = word
        else:
            line = longer
    return lines + [line]


def Panel(width, height, style=PANEL) -> pygame.Surface:
    key = (width, height, style)
    if key not in _panelCache:
        source = Image("panels").subsurface((style * 24, 0, 24, 24))
        result = pygame.Surface((width, height), pygame.SRCALPHA)
        spansX = ((0, 8, 0, 8), (8, 8, 8, width - 16), (16, 8, width - 8, 8))
        spansY = ((0, 8, 0, 8), (8, 8, 8, height - 16), (16, 8, height - 8, 8))
        for sx, sw, dx, dw in spansX:
            for sy, sh, dy, dh in spansY:
                if dw > 0 and dh > 0:
                    result.blit(pygame.transform.scale(source.subsurface((sx, sy, sw, sh)), (dw, dh)), (dx, dy))
        _panelCache[key] = result
    return _panelCache[key]


def Icon(name) -> pygame.Surface:
    return Frames("icons", 20, 20)[ICONS.index(name)]


def Effect(name) -> pygame.Surface:
    return Frames("effects", 16, 16)[EFFECTS.index(name)]


def DrawCentered(target, surface, position):
    target.blit(surface, (round(position[0] - surface.get_width() / 2), round(position[1] - surface.get_height() / 2)))
