"""Loads art on first use, since sprites need the display. Everything returned is shared, so never tint it in place."""
import pygame

from engine.datatypes.sprites import Sprite
from engine.datatypes.spritesheet import SpriteSheet

ART = "game/flipcrawl/art/"
_cache = {}


def _Cached(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


def Surface(name):
    return _Cached(("surface", name), lambda: pygame.image.load(f"{ART}{name}.png").convert_alpha())


def Picture(name):
    return _Cached(("picture", name), lambda: Sprite(Surface(name)))


def Frame(name, index, width):
    """One frame of a horizontal strip."""
    def Make():
        sheet = Surface(name)
        return Sprite(sheet.subsurface((index * width, 0, width, sheet.get_height())))
    return _Cached((name, index), Make)


def _Sheet(name):
    return _Cached(("sheet", name), lambda: SpriteSheet(f"{ART}{name}.png", -1, f"{ART}{name}.txt"))


def _Variant(make, style):
    sprite = Sprite(make())
    if style == "flash":
        sprite.SetColor((255, 252, 240))
    elif style == "faint":
        sprite.SetAlpha(90)
    elif style == "frost":
        sprite.SetTint((10, 60, 90))
    elif style == "dim":
        sprite.SetAlpha(70)
    return sprite


def Monster(name, frame, style=None):
    if name.startswith("boss_"):
        make = lambda: Frame(name, frame, Surface(name).get_width() // 2).GetSprite()
    else:
        make = lambda: _Sheet("monsters")[f"{name}_{frame}"]
    return _Cached(("monster", name, frame, style), lambda: _Variant(make, style))


def Icon(name, style=None):
    return _Cached(("icon", name, style), lambda: _Variant(lambda: _Sheet("icons")[name], style))


def Styled(name, style):
    return _Cached(("styled", name, style), lambda: _Variant(lambda: Surface(name), style))


def Flipper(side, frame, isLong):
    def Make():
        sprite = Sprite(Frame("flipper_long" if isLong else "flipper", frame, 96).GetSprite())
        sprite.SetFlipX(side > 0)
        return sprite
    return _Cached(("flipper", side, frame, isLong), Make)
