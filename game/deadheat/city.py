"""The city at runtime: what surface is under a point, what is solid, and pushing cars out of walls."""
import json

import pygame

from game.deadheat.citymap import *

GRID_W, GRID_H = WORLD_W // CELL, WORLD_H // CELL
JUMP_NORTH, JUMP_SOUTH = RIVER[1] + 40, RIVER[1] + RIVER[3] - 40  # Broken ends of the old bridge.
JUMP_X = 2120


class City:
    _loaded = None

    def __init__(self):
        mask = pygame.image.load("game/deadheat/art/city_mask.png")
        self.cells = pygame.image.tobytes(mask, "P")
        with open("game/deadheat/art/city.json") as file:
            data = json.load(file)
        self.buildings = data["buildings"]
        self.trees = data["trees"]
        self.props = data["props"]
        self.lamps = data["lamps"]
        self.places = data["places"]
        self.barriers = []  # Rects that are solid in this case only, such as a raised bridge.
        self.closedRoads = []

    @staticmethod
    def Get():
        """Loaded once and shared by every scene."""
        if City._loaded is None:
            City._loaded = City()
        return City._loaded

    def SetBridgeRaised(self, raised):
        self.closedRoads = ["Swan Bridge"] if raised else []
        self.barriers = [pygame.Rect(824, RIVER[1] - 20, 112, 24), pygame.Rect(824, RIVER[1] + RIVER[3] - 4, 112, 24)] if raised else []

    def SurfaceAt(self, x, y):
        cx, cy = int(x) >> 3, int(y) >> 3
        if 0 <= cx < GRID_W and 0 <= cy < GRID_H:
            return self.cells[cy * GRID_W + cx]
        return S_WALL

    def IsSolid(self, x, y):
        return self.SurfaceAt(x, y) >= FIRST_SOLID or any(b.collidepoint(x, y) for b in self.barriers)

    def PushOut(self, x, y, radius):
        """Deepest overlap of a circle with anything solid, as (normalX, normalY, depth), or None."""
        best = None
        deepest = 0
        cells = self.cells
        for cy in range(int(y - radius) >> 3, (int(y + radius) >> 3) + 1):
            for cx in range(int(x - radius) >> 3, (int(x + radius) >> 3) + 1):
                if 0 <= cx < GRID_W and 0 <= cy < GRID_H and cells[cy * GRID_W + cx] < FIRST_SOLID:
                    continue
                hit = self._CircleBox(x, y, radius, cx * CELL, cy * CELL, CELL, CELL)
                if hit and hit[2] > deepest:
                    best, deepest = hit, hit[2]
        for b in self.barriers:
            hit = self._CircleBox(x, y, radius, b.x, b.y, b.w, b.h)
            if hit and hit[2] > deepest:
                best, deepest = hit, hit[2]
        return best

    @staticmethod
    def _CircleBox(x, y, radius, bx, by, bw, bh):
        nx, ny = min(max(x, bx), bx + bw), min(max(y, by), by + bh)
        dx, dy = x - nx, y - ny
        d2 = dx * dx + dy * dy
        if d2 >= radius * radius:
            return None
        if d2 > 0.0001:
            d = math.sqrt(d2)
            return dx / d, dy / d, radius - d
        # Centre is inside the box: leave by the nearest side.
        sides = ((x - bx, -1, 0), (bx + bw - x, 1, 0), (y - by, 0, -1), (by + bh - y, 0, 1))
        d, sx, sy = min(sides)
        return sx, sy, d + radius
