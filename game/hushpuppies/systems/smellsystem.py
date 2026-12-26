"""Smell: a gas that spreads from hot food through open doors, and that dogs can follow."""
import math
import random

from engine.ecs import EntitySystem, Scene
from game.hushpuppies.components.actors import CatComponent, ItemComponent
from game.hushpuppies.components.kitchen import StationComponent
from game.hushpuppies.constants import COLS, ROWS, TileAt

STEP = 1 / 15           # Seconds per simulation step
FALLOFF = 0.865         # Smell left after each tile, so a smell of 1 reaches about 12 tiles
RISE = 0.18             # How quickly a tile fills...
CLEAR = 0.17            # ...and airs out, as a share of the difference per step
FAN_REACH = 7           # The fan takes the smell of anything this many tiles from its intake
FAN_LEFT = 0.12         # Share it fails to catch

NOTICE = 0.16           # An ordinary nose notices this much. The haze is drawn from here up.


class SmellSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.field = {}
        self.links = {}
        self.timer = 0.0
        self.version = 0        # Goes up each step, so the haze knows when to redraw
        self._doorState = None

    def OnEnable(self, currentScene : Scene):
        grid = currentScene.grid
        self.field = {(x, y): 0.0 for y in range(ROWS) for x in range(COLS) if (x, y) not in grid.walls}

    def At(self, tile):
        return self.field.get(tile, 0.0)

    def Relink(self, grid):
        """Which tiles air moves between. Only changes when a door does."""
        state = tuple(grid.doors.values())
        if state == self._doorState:
            return
        self._doorState = state
        self.links = {}
        for tile in self.field:
            if grid.HoldsSmell(tile):
                self.links[tile] = [n for n in grid.Neighbours(tile) if n in self.field and grid.HoldsSmell(n)]

    def Sources(self, currentScene):
        """(tile, strength) for everything that smells right now."""
        found = []
        for station in currentScene.components[StationComponent]:
            smell = station.Smell() + (station.item.smell if station.item else 0)
            if smell > 0:
                found.append((station.tile, smell))
        for item in currentScene.components[ItemComponent]:
            if item.item.smell > 0:
                found.append((TileAt(item.parentEntity.position), item.item.smell))
        for cat in currentScene.components[CatComponent]:
            if cat.item and cat.item.smell > 0:
                found.append((TileAt(cat.parentEntity.position), cat.item.smell))
        return found

    def Update(self, currentScene : Scene):
        self.timer += self.game.deltaTime
        while self.timer >= STEP:
            self.timer -= STEP
            self.Step(currentScene)

    def Step(self, currentScene):
        """Each tile drifts towards the strongest of its neighbours, less a bit. So smell fills the house at a steady
        pace, always gets weaker with walking distance, and always leads back to where it came from."""
        grid = currentScene.grid
        self.Relink(grid)
        sources = {}
        for tile, strength in self.Sources(currentScene):
            if currentScene.fanOn and grid.outlet and math.dist(tile, grid.intake) < FAN_REACH:
                sources[grid.outlet] = max(sources.get(grid.outlet, 0), strength)
                strength *= FAN_LEFT
            sources[tile] = max(sources.get(tile, 0), strength)

        old = self.field
        new = dict.fromkeys(old, 0.0)
        for tile, links in self.links.items():
            here = old[tile]
            target = sources.get(tile, 0.0)
            for link in links:
                drift = old[link] * FALLOFF
                if drift > target:
                    target = drift
            here += (target - here) * (RISE if target > here else CLEAR)
            if here > 0.01:
                new[tile] = here
        self.field = new
        self.version += 1

        # Wisps, so that the haze reads as something in the air.
        for _ in range(3):
            tile = random.choice(grid.floor)
            if new.get(tile, 0) > NOTICE:
                currentScene.fx.Wisp(tile, new[tile])
