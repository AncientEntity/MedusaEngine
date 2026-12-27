"""Puts ghosts together from a body and a hat."""
from functools import lru_cache

import pygame

HATS = ("none", "bonnet", "sailor", "bow", "chef", "veil", "miner", "straw", "cap", "turban", "tophat", "crown",
        "wizard", "feather", "nell")
MOODS = ("calm", "happy", "upset")
SIZE = (48, 56)


@lru_cache(maxsize=None)
def Image(name):
    return pygame.image.load(f"game/art/{name}.png").convert_alpha()


@lru_cache(maxsize=None)
def Frame(sheet, index, width):
    image = Image(sheet)
    return image.subsurface((index * width, 0, width, image.get_height()))


@lru_cache(maxsize=None)
def GhostFrame(kind, hat, mood, frame):
    body = Image(f"ghost_{kind}").subsurface((frame * SIZE[0], MOODS.index(mood) * SIZE[1], *SIZE)).copy()
    hatImage = Frame("hats", HATS.index(hat), SIZE[0])
    body.blit(hatImage, (0, 7 if kind == "child" else 0))
    return body


ICONS = ("cat", "stool", "tea", "blanks", "lamp", "caster", "pairs", "gilt", "candle", "candleout")


def Icon(name):
    return Frame("icons", ICONS.index(name), 20)
