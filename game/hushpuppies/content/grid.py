"""A night's map: what blocks walking, sight and smell, plus pathfinding for dogs."""
from collections import deque

from game.hushpuppies.constants import COLS, ROWS
from game.hushpuppies.content.levels import CRATES

WALKABLE = set("@.b^v")
FURNITURE = {"C": "counter", "H": "shelf", "P": "plant", "T": "table", "Q": "sofa", "L": "lamp"}
STATIONS = {"S": "stove", "C": "counter", "B": "board", "X": "box", "F": "fan", "W": "hatch"}


class Grid:
    def __init__(self, level):
        self.level = level
        self.offsetY = (ROWS - len(level.rows)) // 2
        blank = " " * COLS
        self.rows = [blank] * self.offsetY + level.rows
        self.rows += [blank] * (ROWS - len(self.rows))

        self.walls = set()      # Blocks everything.
        self.solids = set()     # Blocks walking and sight. Smell drifts over it.
        self.doors = {}         # tile -> is it open
        self.stations = []      # (kind, tile, ingredient or None)
        self.intake = None
        self.outlet = None
        self.beds = []
        self.start = None
        self.hatch = None

        for y, row in enumerate(self.rows):
            for x, char in enumerate(row):
                tile = (x, y)
                if char in "# W":
                    self.walls.add(tile)
                elif char in "Dd":
                    self.doors[tile] = char == "d"
                elif char not in WALKABLE:
                    self.solids.add(tile)
                if char in STATIONS:
                    self.stations.append((STATIONS[char], tile, None))
                elif char in CRATES:
                    self.stations.append(("crate", tile, CRATES[char]))
                if char == "v":
                    self.intake = tile
                elif char == "^":
                    self.outlet = tile
                elif char == "b":
                    self.beds.append(tile)
                elif char == "@":
                    self.start = tile
                elif char == "W":
                    self.hatch = tile

        self.floor = [(x, y) for y in range(ROWS) for x in range(COLS)
                      if (x, y) not in self.walls and (x, y) not in self.solids]
        if self.start is None:
            self.start = next(tile for tile in self.Neighbours(self.hatch) if self.Walkable(tile))
        self.floors = self._FillRooms()

    def Shift(self, tile):
        """Level data counts rows from the map's own top."""
        return tile[0], tile[1] + self.offsetY

    def Char(self, tile):
        x, y = tile
        return self.rows[y][x] if 0 <= x < COLS and 0 <= y < ROWS else " "

    @staticmethod
    def Neighbours(tile):
        x, y = tile
        return (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)

    def Walkable(self, tile):
        """Doors count as walkable, because anyone can push one."""
        return 0 <= tile[0] < COLS and 0 <= tile[1] < ROWS and tile not in self.walls and tile not in self.solids

    def BlocksSight(self, tile):
        return tile in self.walls or tile in self.solids or self.doors.get(tile) is False

    def HoldsSmell(self, tile):
        return tile not in self.walls and self.doors.get(tile) is not False

    def _FillRooms(self):
        floors = {}
        for x, y, style in self.level.rooms:
            queue = deque([self.Shift((x, y))])
            while queue:
                tile = queue.popleft()
                if tile in floors or tile in self.walls or tile in self.doors:
                    continue
                floors[tile] = style
                queue.extend(self.Neighbours(tile))
        for door in self.doors:
            floors[door] = next((floors[n] for n in self.Neighbours(door) if n in floors), "tile")
        return floors

    def Flood(self, start, limit=999):
        """Walking distance from start to every tile within limit, and the tile each was reached from."""
        distance = {start: 0}
        previous = {start: None}
        queue = deque([start])
        while queue:
            tile = queue.popleft()
            if distance[tile] >= limit:
                continue
            for nextTile in self.Neighbours(tile):
                if nextTile not in distance and self.Walkable(nextTile):
                    distance[nextTile] = distance[tile] + 1
                    previous[nextTile] = tile
                    queue.append(nextTile)
        return distance, previous

    @staticmethod
    def Trace(previous, goal):
        path = []
        while goal is not None:
            path.append(goal)
            goal = previous[goal]
        return path[::-1]

    def Path(self, start, goal):
        """Tiles from start to goal. If goal is solid, ends beside it. None if there's no way."""
        distance, previous = self.Flood(start)
        if goal not in distance:
            beside = [tile for tile in self.Neighbours(goal) if tile in distance]
            if not beside:
                return None
            goal = min(beside, key=distance.get)
        return self.Trace(previous, goal)
