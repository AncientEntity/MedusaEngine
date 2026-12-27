"""The shape of a hole: a grid of tiles with a height at each corner.

A hole is written as rows of three character tokens, "height shape thing":
    height  0-9, in levels of half a tile. "..." is empty space.
    shape   .       flat
            ^ v < > slope that rises one level towards the north, south, west or east
            1 2 3 4 only the NW, NE, SE or SW corner is raised
            5 6 7 8 all corners are raised except the NW, NE, SE or SW one
    thing   .       nothing
            surfaces: s sand, i ice, w hazard, b spring, u d l r current, U D L R booster
            actors:   see THING_ACTORS
North is up in the text, which is up and to the right on screen.
"""
import math

LEVEL = 0.5
RAIL_HEIGHT = 0.3
NO_GROUND = -100.0

# Raised corners: NW, NE, SE, SW
SHAPES = {
    ".": (0, 0, 0, 0),
    "^": (1, 1, 0, 0), "v": (0, 0, 1, 1), "<": (1, 0, 0, 1), ">": (0, 1, 1, 0),
    "1": (1, 0, 0, 0), "2": (0, 1, 0, 0), "3": (0, 0, 1, 0), "4": (0, 0, 0, 1),
    "5": (0, 1, 1, 1), "6": (1, 0, 1, 1), "7": (1, 1, 0, 1), "8": (1, 1, 1, 0),
}
SHAPE_ORDER = ".^v<>12345678"

SURFACES = {
    "s": "sand", "i": "ice", "w": "hazard", "b": "spring",
    "u": "current_n", "d": "current_s", "l": "current_w", "r": "current_e",
    "U": "boost_n", "D": "boost_s", "L": "boost_w", "R": "boost_e",
}
SURFACE_DIRECTIONS = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0)}

THING_ACTORS = {
    "C": "clam", "K": "crab", "X": "urchin", "P": "puffer", "E": "eel", "A": "anchor", "N": "nautilus",
    "o": "pearl", "B": "bumper", "T": "coral", "S": "switch", "G": "gate",
    "1": "portal", "2": "portal",
}


class Tile:
    __slots__ = ("x", "y", "corners", "shape", "level", "surface", "direction", "flat", "top", "gate")

    def __init__(self, x, y, level, shape, surface):
        self.x, self.y = x, y
        self.level = level
        self.shape = shape
        self.corners = tuple((level + raised) * LEVEL for raised in SHAPES[shape])
        self.top = max(self.corners)
        self.flat = shape == "."
        self.direction = None
        self.gate = False
        if surface and surface[:-1] in ("current_", "boost_"):
            self.direction = SURFACE_DIRECTIONS[surface[-1]]
            surface = surface[:-2]
        self.surface = surface or "grass"

    def HeightAt(self, fx, fy):
        """fx and fy go from 0 to 1 across the tile."""
        if self.flat:
            return self.corners[0]
        nw, ne, se, sw = self.corners
        return (nw * (1 - fx) + ne * fx) * (1 - fy) + (sw * (1 - fx) + se * fx) * fy

    def GradientAt(self, fx, fy):
        if self.flat:
            return 0.0, 0.0
        nw, ne, se, sw = self.corners
        return (ne - nw) * (1 - fy) + (se - sw) * fy, (sw - nw) * (1 - fx) + (se - ne) * fx


class CourseMap:
    def __init__(self, hole):
        rows = [row.split() for row in hole["map"].strip().split("\n")]
        self.width = max(len(row) for row in rows)
        self.height = len(rows)
        self.tiles = {}
        self.things = []    # (kind, x, y, z, thing character)
        self.start = None
        self.openGates = False

        for y, row in enumerate(rows):
            for x, token in enumerate(row):
                if token == "...":
                    continue
                if len(token) != 3 or token[1] not in SHAPES:
                    raise ValueError(f"{hole['name']}: bad tile {token} at {x},{y}")
                thing = token[2]
                tile = Tile(x, y, int(token[0]), token[1], SURFACES.get(thing))
                self.tiles[(x, y)] = tile
                centre = (x + 0.5, y + 0.5, tile.HeightAt(0.5, 0.5))
                if thing == "@":
                    self.start = centre
                elif thing in THING_ACTORS:
                    self.things.append((THING_ACTORS[thing], *centre, thing))
                    if thing == "G":
                        tile.gate = True
                elif thing != "." and thing not in SURFACES:
                    raise ValueError(f"{hole['name']}: unknown thing {token} at {x},{y}")
        if self.start is None:
            raise ValueError(f"{hole['name']}: no start")

        # Rails stop the ball rolling off. "open" lists the tile edges without one, as "x,y,side".
        self.rails = set()
        if hole.get("rails", True):
            opened = set(hole.get("open", "").split())
            for (x, y) in self.tiles:
                for side, (dx, dy) in SURFACE_DIRECTIONS.items():
                    if (x + dx, y + dy) not in self.tiles and f"{x},{y},{side}" not in opened:
                        self.rails.add((x, y, side))
        self.solids = {}    # (x, y) of a tile: list of (x, y) of walls next to its edges, filled on demand

    def TileAt(self, x, y):
        return self.tiles.get((math.floor(x), math.floor(y)))

    def IsGateUp(self, tile):
        return tile.gate and not self.openGates

    def HeightAt(self, x, y):
        tile = self.tiles.get((math.floor(x), math.floor(y)))
        if tile is None:
            return NO_GROUND
        height = tile.HeightAt(x - tile.x, y - tile.y)
        return height + LEVEL if tile.gate and not self.openGates else height

    def TileHeightNear(self, tile, x, y):
        """Height of the part of a tile that is closest to a point, which may be outside of it."""
        height = tile.HeightAt(min(1.0, max(0.0, x - tile.x)), min(1.0, max(0.0, y - tile.y)))
        return height + LEVEL if tile.gate and not self.openGates else height

    def BlocksAcross(self, tile, side, x, y, z):
        """Whether something at the edge of a tile stops a ball at height z from leaving over it."""
        dx, dy = SURFACE_DIRECTIONS[side]
        if (tile.x, tile.y, side) in self.rails:
            return z < self.TileHeightNear(tile, x, y) + RAIL_HEIGHT
        neighbour = self.tiles.get((tile.x + dx, tile.y + dy))
        if neighbour is None:
            return False
        return self.TileHeightNear(neighbour, x, y) > z + 0.1
