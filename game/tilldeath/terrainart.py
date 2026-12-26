import pygame

from game.tilldeath.assets import INK, Frames
from game.tilldeath.logic.movement import COLUMNS, ROWS, TILE

NAMES = ["fill0", "fill1", "fill2", "fill3", "top0", "top1", "top2", "soil", "plank", "crumble", "ice", "thornUp", "thornDown",
         "thornLeft", "thornRight"]
ABOVE = 6       # Each tile image has this much room above it, for grass.


def TileImage(season, name):
    return Frames(f"tiles{season}", len(NAMES))[NAMES.index(name)]


def DrawTerrain(terrain, season):
    """The whole field as one surface, with outlines wherever earth meets air. Crumbling clods are left out, as they move."""
    surface = pygame.Surface((COLUMNS * TILE, ROWS * TILE), pygame.SRCALPHA)
    order = []
    for r in range(ROWS):
        for c in range(COLUMNS):
            char = terrain.TileAt(c, r)
            seed = (c * 7919 + r * 104729 + c * r * 31) % 97
            open_ = r > 0 and not terrain.IsSolid(c, r - 1)
            if char == "#":
                if open_:
                    name = f"top{seed % 3}"
                else:
                    name = "fill2" if seed < 4 else "fill3" if seed < 9 else f"fill{seed % 2}"
                order.append((1, name, c, r))
            elif char in "SI=":
                order.append((1, {"S": "soil", "I": "ice", "=": "plank"}[char], c, r))
            elif char in "^v<>":
                order.append((0, {"^": "thornUp", "v": "thornDown", "<": "thornLeft", ">": "thornRight"}[char], c, r))
    for _, name, c, r in sorted(order, key=lambda entry: entry[0]):
        surface.blit(TileImage(season, name), (c * TILE, r * TILE - ABOVE))

    # Outlines, and darker earth deeper down so that surfaces stand out.
    shade = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    for r in range(ROWS):
        for c in range(COLUMNS):
            if not terrain.IsSolid(c, r) or terrain.TileAt(c, r) != "#":
                continue
            depth = next((d for d in range(1, 5) if not terrain.IsSolid(c, r - d)), 5)
            if depth > 1:
                shade.fill(INK + (min(110, 26 * (depth - 1)),))
                surface.blit(shade, (c * TILE, r * TILE))
    for r in range(ROWS):
        for c in range(COLUMNS):
            if not terrain.IsSolid(c, r):
                continue
            x, y = c * TILE, r * TILE
            if c > 0 and not terrain.IsSolid(c - 1, r):
                pygame.draw.line(surface, INK, (x, y), (x, y + TILE - 1))
            if c < COLUMNS - 1 and not terrain.IsSolid(c + 1, r):
                pygame.draw.line(surface, INK, (x + TILE - 1, y), (x + TILE - 1, y + TILE - 1))
            if r < ROWS - 1 and not terrain.IsSolid(c, r + 1):
                pygame.draw.line(surface, INK, (x, y + TILE - 1), (x + TILE - 1, y + TILE - 1))
    return surface.convert_alpha()


SEASON_COLORS = [((95, 160, 74), (109, 69, 52), (125, 132, 180)), ((240, 192, 80), (109, 69, 52), (210, 122, 98)),
                 ((238, 123, 48), (75, 44, 57), (113, 63, 108)), ((238, 250, 255), (74, 72, 102), (52, 74, 122))]


def DrawThumbnail(terrain, season, scale=3):
    """A little map of the field, for the almanac."""
    top, earth, sky = SEASON_COLORS[season]
    surface = pygame.Surface((COLUMNS * scale, ROWS * scale))
    surface.fill(sky)
    for r in range(ROWS):
        for c in range(COLUMNS):
            char = terrain.TileAt(c, r)
            box = (c * scale, r * scale, scale, scale)
            if char in "#I":
                surface.fill(earth, box)
                if not terrain.IsSolid(c, r - 1):
                    surface.fill(top, (box[0], box[1], scale, 1))
            elif char == "S":
                surface.fill((244, 234, 208), box)
            elif char in "=~":
                surface.fill((150, 101, 74), (box[0], box[1], scale, 1))
            elif char in "^v<>":
                surface.fill((224, 113, 143), (box[0] + 1, box[1] + 1, scale - 2, scale - 1))
            elif char == "C":
                surface.fill((255, 226, 122), box)
            elif char == "G":
                surface.fill((185, 192, 212), box)
    return surface.convert()
