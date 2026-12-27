"""The tile grid: generation, queries and mining progress. No rendering or engine code."""
import random

from game.undermost.constants import *


class World:
    def __init__(self, seed=None):
        self.seed = random.randrange(10 ** 6) if seed is None else seed
        self.random = random.Random(self.seed)
        self.tiles = [ROCK] * (MAP_W * MAP_H)
        self.damage = {}        # index -> progress, 0 to 1
        self.buildingAt = {}    # index -> BuildingComponent
        self.pods = []          # top left (x, y) of survivors' capsules
        self.changed = []       # indexes changed since the systems last looked
        self.water = {}         # index -> [direction, sideways steps left]
        self.sealsOpen = 0
        self._Generate()
        self.changed.clear()

    # ---------------------------------------------------------------- queries
    def Get(self, x, y):
        if x < 0 or x >= MAP_W or y >= MAP_H:
            return BEDROCK
        if y < 0:
            return AIR
        return self.tiles[y * MAP_W + x]

    def Set(self, x, y, tile):
        if 0 <= x < MAP_W and 0 <= y < MAP_H:
            i = y * MAP_W + x
            self.tiles[i] = tile
            self.damage.pop(i, None)
            if tile == WATER:
                self.water.setdefault(i, [self.random.choice((-1, 1)), 70])
            else:
                self.water.pop(i, None)
            self.changed.append(i)

    def Solid(self, x, y):
        return self.Get(x, y) in SOLID

    def Building(self, x, y):
        return self.buildingAt.get(y * MAP_W + x) if 0 <= x < MAP_W else None

    # Something with a flat top you can stand on but jump through
    def Platform(self, x, y):
        if self.Get(x, y) == SCAFFOLD:
            return True
        building = self.Building(x, y)
        return bool(building and building.kind != "lantern" and building.y == y)

    def Climbable(self, x, y):
        if self.Get(x, y) == SCAFFOLD:
            return True
        building = self.Building(x, y)
        return bool(building and building.kind != "lantern")

    def Supports(self, x, y):
        return self.Solid(x, y) or self.Platform(x, y)

    @staticmethod
    def Stratum(y):
        return 0 if y >= SEAL_ROWS[0] else 1 if y >= SEAL_ROWS[1] else 2

    # ---------------------------------------------------------------- generation
    def _Generate(self):
        r = self.random
        for y in range(SURFACE_ROW):
            for x in range(MAP_W):
                self.Set(x, y, AIR)
        for y in range(SURFACE_ROW, MAP_H):
            self.Set(0, y, BEDROCK)
            self.Set(MAP_W - 1, y, BEDROCK)

        # stratum: (top, bottom, iron veins, glow veins, gas, boulders, pools, caves, pods)
        for top, bottom, iron, glow, gas, boulders, pools, caves, pods in (
                (71, 107, 13, 4, 3, 5, 2, 2, 2), (41, 66, 12, 9, 8, 10, 4, 4, 2), (11, 36, 12, 9, 13, 15, 4, 4, 2)):
            for _ in range(iron):
                self._Vein(IRON, top, bottom, r.randint(3, 6))
            for _ in range(glow):
                self._Vein(GLOW, top, bottom, r.randint(3, 5))
            for i in range(caves):
                x, y = r.randint(5, MAP_W - 6), r.randint(top + 3, bottom - 3)
                self._Blob(AIR, x, y, r.uniform(2.5, 4.5), r.uniform(1.2, 2.0))
                if i % 2 == 0:
                    while y < bottom and self.Get(x, y + 1) == AIR:
                        y += 1
                    self.Set(x, y, CHEST)
            for _ in range(pools):
                x, y = r.randint(4, MAP_W - 5), r.randint(top + 2, bottom - 4)
                self._Blob(WATER, x, y, r.uniform(1.8, 3.0), r.uniform(1.0, 1.7))
            self._Scatter(GAS, top, bottom, gas)
            self._Scatter(BOULDER, top, bottom, boulders)
            for i in range(pods):
                for _ in range(200):
                    x = r.randint(2, 10) if i % 2 == 0 else r.randint(MAP_W - 12, MAP_W - 4)
                    y = r.randint(top + 1, bottom - 3)
                    if y < 84 and all(self.Get(x + dx, y + dy) == ROCK for dx in range(-1, 3) for dy in range(-1, 3)):
                        self.pods.append((x, y))
                        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                            self.Set(x + dx, y + dy, POD)
                        break

        # The town's first hollow, with nothing nasty close by and some iron in easy reach
        for y in range(82, 100):
            for x in range(4, MAP_W - 4):
                if self.Get(x, y) in (GAS, BOULDER, WATER, AIR, CHEST, POD):
                    self.Set(x, y, ROCK)
        for y in range(89, START_FLOOR):
            inset = {89: 3, 90: 1}.get(y, 0)
            for x in range(8 + inset, 24 - inset):
                self.Set(x, y, AIR)
        for x, y in ((9, 87), (10, 87), (10, 86), (20, 87), (21, 87), (21, 86), (25, 91), (25, 92), (26, 92)):
            self.Set(x, y, IRON)
        for x, y in ((6, 90), (6, 91), (15, 85), (16, 85)):
            self.Set(x, y, GLOW)

        # Bulkheads, with a layer of plain rock on both sides
        for row in SEAL_ROWS:
            for x in range(1, MAP_W - 1):
                for y in (row - 2, row - 1, row + 2, row + 3):
                    if y >= SURFACE_ROW and self.Get(x, y) not in (IRON, POD, AIR):
                        self.Set(x, y, ROCK)
                self.Set(x, row, SEAL)
                self.Set(x, row + 1, SEAL)

        # Water that isn't boxed in would run off before the player ever sees it
        for i in list(self.water):
            x, y = i % MAP_W, i // MAP_W
            for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                if self.Get(x + dx, y + dy) == AIR:
                    self.Set(x + dx, y + dy, ROCK)

    def _Free(self, x, y, top, bottom):
        return 1 < x < MAP_W - 2 and top <= y <= bottom and self.Get(x, y) == ROCK

    def _Vein(self, tile, top, bottom, length):
        r = self.random
        x, y = r.randint(2, MAP_W - 3), r.randint(top, bottom)
        for _ in range(length * 3):
            if self._Free(x, y, top, bottom):
                self.Set(x, y, tile)
                length -= 1
                if length <= 0:
                    return
            dx, dy = r.choice(((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)))
            x, y = min(MAP_W - 3, max(2, x + dx)), min(bottom, max(top, y + dy))

    def _Blob(self, tile, cx, cy, rx, ry):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 and 1 < x < MAP_W - 2 and self.Get(x, y) != BEDROCK:
                    self.Set(x, y, tile)

    def _Scatter(self, tile, top, bottom, count):
        for _ in range(count * 6):
            x, y = self.random.randint(2, MAP_W - 3), self.random.randint(top, bottom)
            if self._Free(x, y, top, bottom) and self.Solid(x, y + 1) and self.Get(x, y + 1) != BOULDER:
                self.Set(x, y, tile)
                count -= 1
                if count <= 0:
                    return
