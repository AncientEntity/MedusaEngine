"""Puts a room's floor and walls together into one picture"""
import random

import pygame

from game.core import art

TILE = 24
TOPS = {"down": ((38, 28, 46), (64, 48, 66)), "up": ((34, 28, 52), (62, 52, 80)), "attic": ((32, 29, 42), (60, 56, 68))}
DECOR = {"down": ("portrait", "window", "sconce", "shelf", "portrait"), "up": ("window", "portrait", "sconce", "scratch"), "attic": ("scratch", "window", "scratch")}


def Build(level, theme, seed):
    """Returns the picture, and a list of (light, x, y) that belong to it"""
    rng = random.Random(seed * 7 + 1)
    picture = pygame.Surface((level.width * TILE, level.height * TILE), pygame.SRCALPHA)
    lights = []
    top, rim = TOPS[theme]
    lastDecor = None

    def Kind(x, y):
        if 0 <= x < level.width and 0 <= y < level.height:
            return level.floor[y * level.width + x]
        return "void"

    def IsRoom(x, y):
        return Kind(x, y) in ("floor", "rug", "creak")

    for y in range(level.height):
        for x in range(level.width):
            kind = Kind(x, y)
            spot = (x * TILE, y * TILE)
            if kind in ("floor", "rug", "creak"):
                if kind == "creak":
                    picture.blit(art.Get(f"creak_{theme}"), spot)
                elif kind == "rug":
                    picture.blit(art.Get(f"rug_{theme}"), spot)
                    edge = art.Get(f"rugedge_{theme}")
                    for dx, dy, turn in ((-1, 0, 0), (0, 1, 90), (1, 0, 180), (0, -1, 270)):
                        if Kind(x + dx, y + dy) != "rug":
                            piece = pygame.transform.rotate(edge, turn)
                            picture.blit(piece, (spot[0] + (TILE - piece.get_width() if dx == 1 else 0), spot[1] + (TILE - piece.get_height() if dy == 1 else 0)))
                else:
                    picture.blit(art.Get(f"floor_{theme}_{rng.randrange(4)}"), spot)
                if not IsRoom(x, y - 1):    # Shadow at the foot of the wall
                    shade = pygame.Surface((TILE, 5), pygame.SRCALPHA)
                    for row in range(5):
                        shade.fill((10, 8, 18, 130 - row * 26), (0, row, TILE, 1))
                    picture.blit(shade, spot)
            elif kind == "wall":
                if IsRoom(x, y + 1):
                    picture.blit(art.Get(f"wall_{theme}_{rng.choice((0, 0, 0, 1, 2))}"), spot)
                    if rng.random() < 0.38:
                        decor = rng.choice([d for d in DECOR[theme] if d != lastDecor and (d != "window" or y == 0)])
                        lastDecor = decor
                        picture.blit(art.Get(f"decor_{decor}"), spot)
                        if decor == "sconce":
                            lights.append(("small", spot[0] + 12, spot[1] + 8))
                        elif decor == "window":
                            lights.append(("moon", spot[0] + 12, spot[1] + 30))
                else:
                    pygame.draw.rect(picture, top, (*spot, TILE, TILE))
                    if IsRoom(x, y - 1):
                        pygame.draw.rect(picture, rim, (*spot, TILE, 2))
                for dx, edge in ((-1, 0), (1, TILE - 2)):
                    if IsRoom(x + dx, y):
                        pygame.draw.rect(picture, rim, (spot[0] + edge, spot[1], 2, TILE))
    return picture, lights
