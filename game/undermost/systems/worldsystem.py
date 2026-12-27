"""Draws the tile map, and runs what lives in it: flowing water, loose boulders and gas."""
import math

import pygame

from engine.ecs import EntitySystem
from engine.components.rendering.spriterenderer import SpriteRenderer
from game.undermost.assets import Art
from game.undermost.components.gamecomponents import BoulderComponent, CanvasRenderer
from game.undermost.constants import *
from game.undermost.sound import Sound

WATER_STEP = 0.075
GAS_RADIUS = 2.5


class WorldSystem(EntitySystem):
    def __init__(self):
        super().__init__([BoulderComponent])
        self.surface = None
        self.waterTimer = 0.0
        self.fuses = []         # [x, y, seconds]
        self.time = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.world = currentScene.world
        self.surface = pygame.Surface((FIELD_W, (MAP_H - SURFACE_ROW) * TILE)).convert()
        for y in range(SURFACE_ROW, MAP_H):
            for x in range(MAP_W):
                self.BakeTile(x, y)
        self.sky = Art.Image("sky")
        currentScene.CreateEntity("Sky", [0, 0], [CanvasRenderer(self.DrawSky, DRAW_SKY)])
        currentScene.CreateEntity("World", [0, 0], [CanvasRenderer(self.Draw, DRAW_WORLD)])

    # ---------------------------------------------------------------- baking
    def BakeTile(self, x, y):
        if y < SURFACE_ROW or y >= MAP_H or x < 0 or x >= MAP_W:
            return
        world = self.world
        tile = world.Get(x, y)
        s = world.Stratum(y)
        px, py = x * TILE, (y - SURFACE_ROW) * TILE
        area = (x % 4 * TILE, y % 4 * TILE, TILE, TILE)
        blit = self.surface.blit

        if tile == BEDROCK:
            blit(Art.Get("bedrock"), (px, py))
            return
        if tile == SEAL:
            top = y if world.Get(x, y - 1) != SEAL else y - 1
            blit(Art.Get("seal"), (px, py), (x % 2 * TILE, (y - top) * TILE, TILE, TILE))
            return
        if tile in (AIR, SCAFFOLD, WATER, POD):
            blit(Art.Get(f"back{s}"), (px, py), area)
            if world.Solid(x, y - 1): # Shadow under a ceiling
                shade = pygame.Surface((TILE, 5))
                shade.set_alpha(90)
                blit(shade, (px, py))
            if tile == SCAFFOLD:
                blit(Art.Get("scaffold"), (px, py))
            elif tile == WATER:
                water = pygame.Surface((TILE, TILE))
                water.fill((64, 140, 214))
                if world.Get(x, y - 1) != WATER:
                    water.fill((170, 226, 250), (0, 0, TILE, 2))
                water.set_alpha(185)
                blit(water, (px, py))
            return

        if tile == CHEST:
            blit(Art.Get(f"back{s}"), (px, py), area)
            blit(Art.Get("chest"), (px, py))
            return
        blit(Art.Get(f"rock{s}"), (px, py), area)
        for dx, dy, side in ((-1, 0, "l"), (1, 0, "r"), (0, 1, "b"), (0, -1, "t")):
            neighbour = world.Get(x + dx, y + dy)
            if neighbour not in SOLID or neighbour == CHEST:
                blit(Art.Get(f"edge{s}_{side}"), (px, py))
        if tile == IRON:
            blit(Art.Get(f"iron{(x + y) % 2}"), (px, py))
        elif tile == GLOW:
            blit(Art.Get(f"glow{(x + y) % 2}"), (px, py))
        elif tile == GAS:
            blit(Art.Get("gas"), (px, py))
        elif tile == BOULDER:
            blit(Art.Get("boulder"), (px, py))
        damage = world.damage.get(y * MAP_W + x, 0)
        if damage > 0:
            blit(Art.Get(f"crack{min(2, int(damage * 3))}"), (px, py))

    # ---------------------------------------------------------------- simulation
    def Update(self, currentScene):
        dt = currentScene.dt
        self.time += dt
        if dt:
            self.UpdateBoulders(currentScene, dt)
            for fuse in self.fuses[:]:
                fuse[2] -= dt
                if fuse[2] <= 0:
                    self.fuses.remove(fuse)
                    self.Explode(fuse[0], fuse[1])
            self.waterTimer += dt
            if self.waterTimer >= WATER_STEP:
                self.waterTimer = 0
                self.StepWater()
        self.HandleChanges(currentScene)

    def HandleChanges(self, currentScene):
        world = self.world
        if not world.changed:
            return
        changed, world.changed = world.changed, []
        rebake = set()
        for i in set(changed):
            x, y = i % MAP_W, i // MAP_W
            rebake.update(((x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
            if world.Get(x, y - 1) == BOULDER and not world.Supports(x, y) and not world.Building(x, y):
                self.Loosen(currentScene, x, y - 1)
            for dx, dy in ((0, 0), (0, -1), (1, 0), (-1, 0)): # Water beside a change may move again
                j = (y + dy) * MAP_W + x + dx
                if j in world.water:
                    world.water[j][1] = max(world.water[j][1], 40)
        for x, y in rebake:
            self.BakeTile(x, y)

    def StepWater(self):
        world = self.world
        moved = set()
        for i in sorted(world.water, reverse=True): # Bottom first
            state = world.water.get(i)
            if state is None or state[1] <= 0 or i in moved:
                continue
            x, y = i % MAP_W, i // MAP_W
            below = y + 1
            while world.Get(x, below) == SCAFFOLD: # Runs straight through planks
                below += 1
            if world.Get(x, below) == AIR:
                moved.add(self.MoveWater(x, y, x, below, state))
                continue
            state[1] -= 1
            if state[1] <= 0 and world.Get(x, y - 1) != WATER and not (world.Solid(x - 1, y) and world.Solid(x + 1, y)):
                world.Set(x, y, AIR) # A puddle that has nowhere to go dries up
                continue
            for direction in (state[0], -state[0]):
                if world.Get(x + direction, y) == AIR:
                    state[0] = direction
                    moved.add(self.MoveWater(x, y, x + direction, y, state))
                    break

    def MoveWater(self, x, y, nx, ny, state):
        self.world.Set(x, y, AIR)
        self.world.water[ny * MAP_W + nx] = state
        self.world.Set(nx, ny, WATER)
        return ny * MAP_W + nx

    # ---------------------------------------------------------------- boulders
    def Loosen(self, currentScene, x, y):
        self.world.Set(x, y, AIR)
        currentScene.CreateEntity("Boulder", [x * TILE + 8, y * TILE + 8],
                                  [SpriteRenderer(Art.Sprite("boulder"), DRAW_BOULDER), BoulderComponent()])
        Sound.Play("rumble", 0.6, 0.3)

    def UpdateBoulders(self, currentScene, dt):
        world, fx = self.world, currentScene.fx
        for boulder in currentScene.components[BoulderComponent][:]:
            entity = boulder.parentEntity
            renderer = entity.GetComponent(SpriteRenderer)
            x = int(entity.position[0] // TILE)
            if boulder.shake > 0:
                boulder.shake -= dt
                renderer.offset = [math.sin(boulder.shake * 70) * 1.5, 0]
                if int(boulder.shake * 20) % 3 == 0:
                    fx.Rock(entity.position[0], entity.position[1] + 8, world.Stratum(int(entity.position[1] // TILE)), 1)
                continue
            renderer.offset = [0, 0]
            boulder.velocity = min(330, boulder.velocity + 620 * dt)
            entity.position[1] += boulder.velocity * dt
            bottom = entity.position[1] + 8
            y = int(bottom // TILE)
            currentScene.playerSystem.BoulderHit(entity.position, boulder.velocity)
            if world.Get(x, y) == SCAFFOLD:
                world.Set(x, y, AIR)
                fx.Emit(x * TILE + 8, y * TILE + 8, 6, ((199, 147, 85), (148, 101, 47)), 70)
            building = world.Building(x, y)
            if building:
                currentScene.city.Crack(building)
                self.Shatter(currentScene, entity)
            elif bottom > currentScene.magmaY + 10:
                fx.Sparks(entity.position[0], currentScene.magmaY, 14)
                Sound.Play("burn", 0.5)
                currentScene.DeleteEntity(entity)
            elif world.Solid(x, y):
                fx.Shake(3)
                Sound.Play("thud", 0.7)
                fx.Rock(entity.position[0], y * TILE, world.Stratum(y), 8)
                if world.Get(x, y - 1) in (AIR, WATER) and not world.Building(x, y - 1):
                    world.Set(x, y - 1, BOULDER)
                currentScene.DeleteEntity(entity)

    def Shatter(self, currentScene, entity):
        currentScene.fx.Emit(entity.position[0], entity.position[1], 14, ((143, 138, 152), (111, 106, 120), (74, 70, 84)), 110)
        currentScene.fx.Shake(4)
        Sound.Play("thud", 0.8)
        currentScene.DeleteEntity(entity)

    # ---------------------------------------------------------------- gas
    def Ignite(self, x, y, delay=0.55):
        if any(f[0] == x and f[1] == y for f in self.fuses):
            return
        self.fuses.append([x, y, delay])
        Sound.Play("hiss", 0.8)

    def Explode(self, cx, cy):
        world, scene = self.world, self.scene
        if world.Get(cx, cy) == GAS:
            world.Set(cx, cy, AIR)
        reach = int(GAS_RADIUS) + 1
        hit = set()
        for y in range(cy - reach, cy + reach + 1):
            for x in range(cx - reach, cx + reach + 1):
                distance = math.hypot(x - cx, y - cy)
                building = world.Building(x, y)
                if building and distance <= GAS_RADIUS:
                    hit.add(building)
                if distance > GAS_RADIUS:
                    continue
                tile = world.Get(x, y)
                if tile == GAS:
                    self.Ignite(x, y, 0.18)
                elif tile in (ROCK, IRON, GLOW, BOULDER, SCAFFOLD) and y >= SURFACE_ROW:
                    world.Set(x, y, AIR)
        for building in hit:
            scene.city.Crack(building)
        px, py = cx * TILE + 8, cy * TILE + 8
        scene.fx.Emit(px, py, 34, ((255, 240, 180), (168, 224, 74), (255, 160, 60), (90, 80, 95)), 190, 0.7, 4, 120, 20, 10)
        scene.fx.Ring(px, py, GAS_RADIUS * TILE + 10, (242, 255, 192))
        scene.fx.Shake(8)
        Sound.Play("boom", 0.9)
        scene.playerSystem.Blast(px, py, (GAS_RADIUS + 0.5) * TILE)

    # ---------------------------------------------------------------- drawing
    def DrawSky(self, target, rendering):
        ox, oy = rendering.Origin()
        if oy < SURFACE_ROW * TILE:
            target.blit(self.sky, (-ox, -64 - oy + max(0, oy + 64) * 0.35))

    def Draw(self, target, rendering):
        ox, oy = rendering.Origin()
        target.blit(self.surface, (-round(ox), SURFACE_ROW * TILE - round(oy)))
        if oy < SURFACE_ROW * TILE and self.world.Get(1, SURFACE_ROW) == SEAL: # Grass over the last seal
            grass = Art.Get("edge2_t")
            for x in range(MAP_W):
                if self.world.Get(x, SURFACE_ROW) != AIR:
                    target.blit(grass, (x * TILE - ox, SURFACE_ROW * TILE - oy - 2))
        pod = Art.Get("pod")
        for x, y in self.world.pods:
            if -32 < y * TILE - oy < SCREEN[1]:
                target.blit(pod, (x * TILE - ox, y * TILE - oy + (math.sin(self.time * 3) > 0.96)))
        for x, y, left in self.fuses:
            if int(left * 24) % 2:
                pygame.draw.circle(target, (242, 255, 192), (x * TILE + 8 - ox, y * TILE + 8 - oy), 10)
