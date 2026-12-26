"""Art lookups. Everything lives on one sheet, built by game/hushpuppies/tools/makeart.py."""
import pygame

from engine.datatypes.spritesheet import SpriteSheet

_sheet = SpriteSheet("game/hushpuppies/art/sprites.png", -1, "game/hushpuppies/art/sprites.txt")
_cache = {}


def Art(name, flip=False, white=False):
    """A sprite as a surface in the display's format. Shared, so never draw onto it."""
    key = (name, flip, white)
    if key not in _cache:
        surface = _sheet[name].convert_alpha()
        if flip:
            surface = pygame.transform.flip(surface, True, False)
        if white:
            surface.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
        _cache[key] = surface
    return _cache[key]


def HasArt(name):
    return name in _sheet.sprites
