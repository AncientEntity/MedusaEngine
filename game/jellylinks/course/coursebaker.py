"""Draws a course once, and works out which pixels belong to which piece of it.

Pieces that stand in front of the ball are then drawn again on top of it, so it can roll behind hills.
"""
import math

import pygame

from game.jellylinks.assets import Frames, Image
from game.jellylinks.course.coursemap import LEVEL, SHAPE_ORDER

HALF_WIDTH, HALF_DEPTH, HEIGHT = 32, 16, 40     # Pixels on screen for one tile unit
CELL = (64, 52)
CELL_ORIGIN = (32, 20)
WALL_TOP = 160          # Row of the wall texture that is height zero
SKIRT = 44
MARGIN = 60

# Has to match ROWS in game/jellylinks/tools/make_tiles.py
SURFACE_ROWS = {"grass": 0, "sand": 2, "ice": 3, "spring": 4, "hazard": 5}
DIRECTION_ORDER = ((0, -1), (0, 1), (-1, 0), (1, 0))
ANIMATION_FRAMES = 4

RAIL_COLORS = {
    "coral": ((255, 246, 223), (255, 178, 140), (190, 92, 108)),
    "glacier": ((255, 255, 255), (150, 176, 246), (76, 88, 180)),
    "ember": ((255, 214, 130), (206, 112, 72), (96, 42, 60)),
}
RAIL_PIXELS = 7


def ToScreen(x, y, z):
    return (x - y) * HALF_WIDTH, (x + y) * HALF_DEPTH - z * HEIGHT


class Piece:
    """Some of the baked course, as a box in the world and the pixels of it that can be seen."""
    __slots__ = ("x0", "y0", "x1", "y1", "top", "tile", "rect", "image", "frames", "id")

    def __init__(self, x0, y0, x1, y1, top, tile):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.top = top
        self.tile = tile        # Only for the ground, where the height depends on the position
        self.rect = None
        self.image = None
        self.frames = None


class BakedCourse:
    def __init__(self, course, theme):
        self.course = course
        self.theme = theme
        corners = [ToScreen(tile.x + dx, tile.y + dy, z) for tile in course.tiles.values()
                   for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1)) for z in (0, tile.top + LEVEL)]
        left = min(x for x, _ in corners) - MARGIN
        top = min(y for _, y in corners) - MARGIN
        right = max(x for x, _ in corners) + MARGIN
        bottom = max(y for _, y in corners) + MARGIN + SKIRT
        self.offset = (-left, -top)     # Add to ToScreen for a position on the surface
        self.surface = pygame.Surface((right - left, bottom - top), pygame.SRCALPHA)
        self._ids = pygame.Surface(self.surface.get_size())
        self.pieces = []
        self.animated = []
        self._cells = Frames("tiles_" + theme, *CELL)
        self._wall = Image("walls_" + theme)
        self._skirts = [self._SkirtLengths(side) for side in (0, 1)]
        self._Bake()
        self._ids = None

    def _SkirtLengths(self, side):
        mask = pygame.mask.from_surface(self._wall)
        lengths = []
        for column in range(32):
            length = 0
            while length < SKIRT and mask.get_at((side * 32 + column, WALL_TOP + length)):
                length += 1
            lengths.append(length)
        return lengths

    def _NewPiece(self, *box):
        piece = Piece(*box)
        self.pieces.append(piece)
        piece.id = (len(self.pieces) & 255, len(self.pieces) >> 8, 128)
        return piece

    def _Mark(self, piece, rect):
        piece.rect = rect.copy() if piece.rect is None else piece.rect.union(rect)

    def _Bake(self):
        course = self.course
        for tile in sorted(course.tiles.values(), key=lambda t: (t.x + t.y, t.x)):
            for side in "nw":
                if (tile.x, tile.y, side) in course.rails:
                    self._Rail(tile, side)
            self._Sides(tile)
            self._Top(tile)
            for side in "se":
                if (tile.x, tile.y, side) in course.rails:
                    self._Rail(tile, side)
        kept = []
        for piece in self.pieces:
            if piece.rect is None:
                continue
            piece.rect = piece.rect.clip(self.surface.get_rect())
            mask = pygame.mask.from_threshold(self._ids.subsurface(piece.rect), piece.id, (1, 1, 1, 255))
            if mask.count() == 0:
                continue
            piece.image = mask.to_surface(setsurface=self.surface.subsurface(piece.rect), unsetcolor=(0, 0, 0, 0)).convert_alpha()
            if piece.frames:
                x, y = piece.rect.topleft
                frames = []
                for cell, position in piece.frames:
                    whole = pygame.Surface(piece.rect.size, pygame.SRCALPHA)
                    whole.blit(cell, (position[0] - x, position[1] - y))
                    frames.append(mask.to_surface(setsurface=whole, unsetcolor=(0, 0, 0, 0)).convert_alpha())
                piece.frames = frames
                self.animated.append(piece)
            kept.append(piece)
        self.pieces = kept

    def _Top(self, tile):
        rows = []
        if tile.surface in ("current", "boost"):
            first = 9 + (16 if tile.surface == "boost" else 0) + DIRECTION_ORDER.index(tile.direction) * ANIMATION_FRAMES
            rows = list(range(first, first + ANIMATION_FRAMES))
        elif tile.surface == "hazard":
            rows = list(range(5, 5 + ANIMATION_FRAMES))
        else:
            rows = [SURFACE_ROWS[tile.surface] + ((tile.x + tile.y) % 2 if tile.surface == "grass" else 0)]
        column = SHAPE_ORDER.index(tile.shape)
        cells = [self._cells[row * len(SHAPE_ORDER) + column] for row in rows]
        x, y = ToScreen(tile.x, tile.y, tile.level * LEVEL)
        position = (x - CELL_ORIGIN[0] + self.offset[0], y - CELL_ORIGIN[1] + self.offset[1])
        piece = self._NewPiece(tile.x, tile.y, tile.x + 1, tile.y + 1, tile.top, tile)
        self.surface.blit(cells[0], position)
        self._ids.blit(pygame.mask.from_surface(cells[0]).to_surface(setcolor=(*piece.id, 255), unsetcolor=None), position)
        self._Mark(piece, pygame.Rect(position, CELL))
        if len(cells) > 1:
            piece.frames = [(cell, position) for cell in cells]

    def _Sides(self, tile):
        """The cliffs on the two sides that face the camera."""
        nw, ne, se, sw = tile.corners
        x, y = ToScreen(tile.x, tile.y, 0)
        x, y = x + self.offset[0], y + self.offset[1]
        for side in (0, 1):
            if side == 0:       # South, on the left
                neighbour = self.course.tiles.get((tile.x, tile.y + 1))
                start, end = sw, se
                below = (neighbour.corners[0], neighbour.corners[1]) if neighbour else None
                left, lineY, lineSlope = x - 32, y + 16, 0.5
            else:               # East, on the right
                neighbour = self.course.tiles.get((tile.x + 1, tile.y))
                start, end = se, ne
                below = (neighbour.corners[3], neighbour.corners[0]) if neighbour else None
                left, lineY, lineSlope = x, y + 32, -0.5
            piece = None
            for column in range(32):
                t = (column + 0.5) / 32
                top = start + (end - start) * t
                bottom = below[0] + (below[1] - below[0]) * t if below else 0.0
                if below and bottom >= top - 0.001:
                    continue
                baseY = math.floor(lineY + lineSlope * (column + 0.5))
                topY = math.floor(baseY - top * HEIGHT)
                length = math.ceil((top - bottom) * HEIGHT) + (0 if below else self._skirts[side][column])
                source = pygame.Rect(side * 32 + column, WALL_TOP - (baseY - topY), 1, length)
                if piece is None:
                    piece = self._NewPiece(tile.x, tile.y, tile.x + 1, tile.y + 1, tile.top, tile)
                self.surface.blit(self._wall, (left + column, topY), source)
                strip = pygame.Rect(left + column, topY, 1, length)
                self._ids.fill(piece.id, strip)
                self._Mark(piece, strip)

    def _Rail(self, tile, side):
        light, middle, dark = RAIL_COLORS[self.theme]
        nw, ne, se, sw = tile.corners
        x, y = ToScreen(tile.x, tile.y, 0)
        x, y = x + self.offset[0], y + self.offset[1]
        left, lineY, slope, start, end, box = {
            "s": (x - 32, y + 16, 0.5, sw, se, (0, 1, 1, 1)), "e": (x, y + 32, -0.5, se, ne, (1, 0, 1, 1)),
            "n": (x, y, 0.5, nw, ne, (0, 0, 1, 0)), "w": (x - 32, y + 16, -0.5, sw, nw, (0, 0, 0, 1)),
        }[side]
        piece = self._NewPiece(tile.x + box[0], tile.y + box[1], tile.x + box[2], tile.y + box[3],
                               max(start, end) + RAIL_PIXELS / HEIGHT, None)
        for column in range(32):
            t = (column + 0.5) / 32
            height = start + (end - start) * t
            bottom = math.floor(lineY + slope * (column + 0.5) - height * HEIGHT) + 1
            post = column < 2 or column > 29
            top = bottom - RAIL_PIXELS - (3 if post else 0)
            strip = pygame.Rect(left + column, top, 1, bottom - top)
            self.surface.fill(middle, strip)
            self.surface.fill(light, (strip.x, top, 1, 2))
            self.surface.fill(dark, (strip.x, bottom - 2, 1, 2))
            self._ids.fill(piece.id, strip)
            self._Mark(piece, strip)

    def PiecesInFront(self, x, y, z, radius=0.0):
        """Pieces that can hide something standing at a point. They still need checking for overlap on screen."""
        found = []
        for piece in self.pieces:
            if x >= piece.x1 or y >= piece.y1 or z + 0.03 >= piece.top:
                continue
            tile = piece.tile
            if tile is not None:
                if x >= piece.x0 and y >= piece.y0:
                    continue    # Standing on it
                nearX, nearY = min(1.0, max(0.0, x - tile.x)), min(1.0, max(0.0, y - tile.y))
                if tile.HeightAt(nearX, nearY) <= z + 0.03:
                    continue
            found.append(piece)
        return found
