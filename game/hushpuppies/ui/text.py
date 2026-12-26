"""Pixel text, cached as surfaces. Sizes are multiples of the font's own 10 pixel grid."""
import pygame

from game.hushpuppies.constants import CREAM, INK

FONT_PATH = "game/hushpuppies/art/hush.ttf"
_fonts = {}
_cache = {}


def Text(text, color=CREAM, scale=1, outline=None):
    key = (text, color, scale, outline)
    surface = _cache.get(key)
    if surface is not None:
        return surface
    if len(_cache) > 800:
        _cache.clear()
    if 1 not in _fonts:
        _fonts[1] = pygame.font.Font(FONT_PATH, 10)
    plain = _fonts[1].render(text, False, color).convert_alpha()
    if outline is not None:
        dark = _fonts[1].render(text, False, outline).convert_alpha()
        surface = pygame.Surface((plain.get_width() + 2, plain.get_height() + 2), pygame.SRCALPHA)
        for x, y in ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)):
            surface.blit(dark, (x, y))
        surface.blit(plain, (1, 1))
    else:
        surface = plain
    if scale != 1:
        surface = pygame.transform.scale(surface, (surface.get_width() * scale, surface.get_height() * scale))
    _cache[key] = surface
    return surface


def Draw(canvas, text, position, color=CREAM, scale=1, outline=None, align=0.0, alpha=None):
    """align is where position sits along the text: 0 left, 0.5 middle, 1 right. y is the top."""
    surface = Text(text, color, scale, outline)
    if alpha is not None and alpha < 255:
        surface = surface.copy()
        surface.set_alpha(alpha)
    x = round(position[0] - surface.get_width() * align)
    canvas.blit(surface, (x, round(position[1])))
    return surface.get_width()


def Width(text, scale=1):
    return Text(text, scale=scale).get_width()


def Panel(canvas, rect, fill, edge, shadow=True):
    """A rounded pixel box."""
    x, y, w, h = [int(v) for v in rect]
    if shadow:
        pygame.draw.rect(canvas, INK, (x + 1, y + 2, w, h), border_radius=3)
    pygame.draw.rect(canvas, edge, (x, y, w, h), border_radius=3)
    pygame.draw.rect(canvas, fill, (x + 1, y + 1, w - 2, h - 2), border_radius=2)
