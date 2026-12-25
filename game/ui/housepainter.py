"""Paints a night's floors and walls onto two surfaces, once, when the night loads."""
import random

import pygame

from game.assets import Art
from game.constants import COLS, ROWS, TILE, INK, INDIGO, NAVY, NIGHT

WALL_TOP = (58, 54, 96)
WALL_EDGE = (92, 88, 146)
WALL_FACE = {"tile": (112, 134, 170), "wood": (128, 92, 98), "rug": (138, 74, 92), "stone": (96, 100, 126),
             "grass": (92, 84, 110)}
SKIRTING = (44, 38, 66)


def PaintHouse(grid):
    """(floor, walls), with the night already painted over them. The haze goes between the two."""
    floor, walls, shade = PaintFloor(grid), PaintWalls(grid), PaintShade(grid)
    floor.blit(shade, (0, 0))
    mask = walls.copy()     # Shade only the walls, not the holes between them
    mask.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
    shade.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    walls.blit(shade, (0, 0))
    return floor.convert(), walls.convert_alpha()


def PaintFloor(grid):
    surface = pygame.Surface((COLS * TILE, ROWS * TILE), pygame.SRCALPHA)
    pick = random.Random(grid.level.name)
    for y in range(ROWS):
        for x in range(COLS):
            tile = (x, y)
            if grid.Char(tile) == " ":
                surface.blit(Art("garden" + str(pick.choice((0, 0, 0, 1, 2)))), (x * TILE, y * TILE))
            elif tile not in grid.walls:
                style = grid.floors.get(tile, "tile")
                surface.blit(Art(f"floor_{style}{(x + y) % 2}"), (x * TILE, y * TILE))
                if (x, y - 1) in grid.walls:    # Shadow at the foot of the wall
                    surface.fill((150, 140, 175), (x * TILE, y * TILE, TILE, 3), pygame.BLEND_RGB_MULT)
                if (x - 1, y) in grid.walls:
                    surface.fill((190, 180, 210), (x * TILE, y * TILE, 2, TILE), pygame.BLEND_RGB_MULT)
    for x, y in grid.beds:
        surface.blit(Art("bed"), (x * TILE - 4, y * TILE))
    for name, tile in (("vent_in", grid.intake), ("vent_out", grid.outlet)):
        if tile:
            surface.blit(Art(name), (tile[0] * TILE, tile[1] * TILE))
    return surface


def PaintWalls(grid):
    surface = pygame.Surface((COLS * TILE, ROWS * TILE), pygame.SRCALPHA)
    for x, y in grid.walls:
        if grid.Char((x, y)) == " ":
            continue
        px, py = x * TILE, y * TILE
        below = (x, y + 1)
        surface.fill(WALL_TOP, (px, py, TILE, TILE))
        isFacing = y + 1 < ROWS and below not in grid.walls
        if isFacing:
            style = grid.floors.get(below) or "tile"
            face = WALL_FACE[style]
            surface.fill(face, (px, py + 5, TILE, 11))
            dark = tuple(int(c * 0.86) for c in face)
            if style in ("tile", "stone"):
                for row in range(3):
                    surface.fill(dark, (px, py + 8 + row * 4, TILE, 1))
                    surface.fill(dark, (px + (4 if row % 2 else 11), py + 5 + row * 4, 1, 4))
            else:
                for stripe in range(2, TILE, 5):
                    surface.fill(dark, (px + stripe, py + 5, 2, 9))
            surface.fill(SKIRTING, (px, py + 14, TILE, 2))
            surface.fill(WALL_EDGE, (px, py + 4, TILE, 1))
        # Light edge wherever the wall top meets a room
        for dx, dy, rect in ((-1, 0, (0, 0, 1, TILE)), (1, 0, (TILE - 1, 0, 1, TILE)), (0, -1, (0, 0, TILE, 1))):
            n = (x + dx, y + dy)
            if 0 <= n[0] < COLS and 0 <= n[1] < ROWS and (n not in grid.walls or grid.Char(n) == " "):
                if dy or not isFacing:
                    surface.fill(WALL_EDGE, (px + rect[0], py + rect[1], rect[2], rect[3]))
                else:
                    surface.fill(WALL_EDGE, (px + rect[0], py, 1, 5))
    if grid.hatch:
        surface.blit(Art("hatch"), (grid.hatch[0] * TILE - 4, grid.hatch[1] * TILE))
    return surface


def PaintShade(grid):
    """Night over the whole house, with pools of light around lamps, stoves and the hatch."""
    size = (COLS * TILE, ROWS * TILE)
    lights = [(tile, 46) for kind, tile, _ in grid.stations if kind in ("stove", "hatch")]
    lights += [((x, y), 58) for y in range(ROWS) for x in range(COLS) if grid.Char((x, y)) == "L"]
    small = pygame.Surface((COLS * 2, ROWS * 2), pygame.SRCALPHA)
    for y in range(ROWS * 2):
        for x in range(COLS * 2):
            alpha = 74
            for (lx, ly), radius in lights:
                distance = (((x / 2 - lx - 0.25) * TILE) ** 2 + ((y / 2 - ly - 0.6) * TILE) ** 2) ** 0.5
                alpha -= max(0, 1 - distance / radius) * 82
            small.set_at((x, y), (16, 14, 52, max(0, int(alpha))))
    return pygame.transform.smoothscale(small, size)
