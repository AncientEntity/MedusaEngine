"""Cached access to game/tilldeath/art. Everything here needs the display to exist, so call it from scenes and systems only."""
from functools import lru_cache

import pygame

INK = (26, 18, 40)
NIGHT = (43, 29, 63)
VIOLET = (67, 48, 94)
DUSK = (107, 75, 130)
MAUVE = (160, 122, 164)
BONE = (244, 234, 208)
BONE_DARK = (205, 181, 146)
STRAW = (240, 192, 80)
STRAW_DARK = (181, 122, 44)
YELLOW = (255, 226, 122)
WHITE = (255, 250, 240)
RED = (216, 69, 63)
RED_DARK = (125, 39, 64)
ORANGE = (238, 123, 48)
GREEN = (95, 160, 74)
GREEN_LIGHT = (168, 212, 94)
EARTH = (109, 69, 52)
EARTH_LIGHT = (150, 101, 74)
PINK = (224, 113, 143)
ICE = (169, 220, 234)

SCREEN_WIDTH, SCREEN_HEIGHT = 480, 270


@lru_cache(maxsize=None)
def Art(name):
    image = pygame.image.load(f"game/tilldeath/art/{name}.png")
    return image.convert() if name.startswith("sky") else image.convert_alpha()     # Skies are opaque, and faster that way.


@lru_cache(maxsize=None)
def Frames(name, count):
    sheet = Art(name)
    width = sheet.get_width() // count
    return [sheet.subsurface((i * width, 0, width, sheet.get_height())).copy() for i in range(count)]


@lru_cache(maxsize=512)
def Flipped(surface):
    return pygame.transform.flip(surface, True, False)


@lru_cache(maxsize=512)
def _Scaled(surface, width, height):
    return pygame.transform.scale(surface, (width, height))


def Scaled(surface, scaleX, scaleY):
    """Rounds the size, so an animation only ever makes a handful of cached images."""
    return _Scaled(surface, max(1, round(surface.get_width() * scaleX)), max(1, round(surface.get_height() * scaleY)))


@lru_cache(maxsize=256)
def Rotated(surface, degrees):
    return pygame.transform.rotate(surface, degrees)


@lru_cache(maxsize=64)
def Panel(width, height, fill=NIGHT, border=BONE_DARK, alpha=235):
    """A stitched wooden-sign sort of panel."""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.rect(surface, INK + (alpha,), (1, 0, width - 2, height))
    pygame.draw.rect(surface, INK + (alpha,), (0, 1, width, height - 2))
    pygame.draw.rect(surface, border, (1, 1, width - 2, height - 2))
    pygame.draw.rect(surface, fill + (alpha,), (2, 2, width - 4, height - 4))
    for x, y in ((1, 1), (width - 2, 1), (1, height - 2), (width - 2, height - 2)):
        surface.set_at((x, y), INK)
    return surface.convert_alpha()
