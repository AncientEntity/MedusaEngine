"""The Kiln: magma that climbs the shaft. Drives the pace of the whole run and the danger layer of the music."""
import math
import random

import pygame

from engine.ecs import EntitySystem
from game.undermost.assets import RED, MINT
from game.undermost.components.gamecomponents import BuildingComponent, CanvasRenderer
from game.undermost.constants import *
from game.undermost.sound import Sound


class MagmaSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.time = 0.0
        self.surgeTimer = SURGE_PERIOD * 1.4 # The first one comes later
        self.surging = 0.0
        self.warned = False
        self.speed = 0.0        # Tiles per second right now, for the HUD
        self.crust = 0.0        # 0 to 1, how cooled the surface looks

    def OnEnable(self, currentScene):
        currentScene.CreateEntity("Magma", [0, 0], [CanvasRenderer(self.Draw, DRAW_MAGMA)])
        self.scene = currentScene

    # ---------------------------------------------------------------- pace
    def ChillFactor(self, currentScene):
        factor = 1.0
        for building in currentScene.components[BuildingComponent]:
            if building.kind == "chiller" and building.Works():
                factor *= 1 - 0.30 * self.ChillPower(currentScene, building)
        return max(0.35, factor)

    @staticmethod
    def ChillPower(currentScene, building):
        distance = currentScene.magmaY / TILE - (building.y + 2)
        return min(1.0, max(0.25, 1.25 - distance / 24))

    def Update(self, currentScene):
        dt = currentScene.dt
        self.time += self.game.deltaTime if not currentScene.frozen else 0
        run = currentScene.run
        self.crust += ((1.0 if currentScene.stall > 0 else 0.0) - self.crust) * min(1, dt * 3)
        self.speed = 0.0
        if dt and run and currentScene.magmaAwake and not run.won:
            self.Rise(currentScene, run, dt)
        if dt:
            self.Cool(currentScene)
            self.Burn(currentScene)
            if random.random() < dt * 14:
                x = random.uniform(16, FIELD_W - 16)
                currentScene.fx.Emit(x, self.SurfaceAt(currentScene.magmaY, x), 1, ((255, 200, 80), (255, 140, 50)), 20, 1.3, 2, -26, 30, 0)
            if run:
                self.DriveMusic(currentScene, dt)

    def Rise(self, currentScene, run, dt):
        speed = MAGMA_SPEED[min(run.stage, 2)] * DIFFICULTIES[run.difficulty][1]
        if "frost" in run.boons:
            speed *= 0.85
        # Never so far behind that it stops mattering
        gap = currentScene.magmaY / TILE - currentScene.city.TopRow()
        if gap > 20:
            speed *= min(2.8, 1 + (gap - 20) * 0.11)
        speed *= self.ChillFactor(currentScene)

        self.surgeTimer -= dt
        if self.surgeTimer <= SURGE_WARNING and not self.warned:
            self.warned = True
            Sound.Play("alarm", 0.8)
            currentScene.Toast("The Kiln heaves! A surge is coming.", RED)
        if self.surgeTimer <= 0 and self.surging <= 0:
            self.surging = SURGE_TIME
            self.surgeTimer = SURGE_PERIOD
            self.warned = False
            Sound.Play("rumble", 1.0)
        if self.surging > 0:
            self.surging -= dt
            speed += SURGE_TILES[min(run.stage, 2)] / SURGE_TIME * (0.4 if currentScene.stall > 0 else 1.0)
            currentScene.fx.Shake(3)
        elif currentScene.stall > 0:
            speed = 0.0
        currentScene.stall = max(0.0, currentScene.stall - dt)
        self.speed = speed
        currentScene.magmaY = max(SURFACE_ROW * TILE + 40, currentScene.magmaY - speed * TILE * dt)

    def Cool(self, currentScene):
        world = currentScene.world
        count = 0
        for i in list(world.water):
            x, y = i % MAP_W, i // MAP_W
            if y * TILE + 10 >= currentScene.magmaY:
                world.Set(x, y, AIR)
                count += 1
                currentScene.fx.Steam(x * TILE + 8, currentScene.magmaY, 6, 70)
        if count:
            if currentScene.stall <= 0 and currentScene.run:
                currentScene.Toast("Water crusts the magma over. It holds still!", MINT)
            currentScene.stall = min(STALL_MAX, currentScene.stall + count * WATER_STALL)
            currentScene.magmaY += count * WATER_PUSH
            if currentScene.run:
                currentScene.run.cooled += count
            Sound.Play("fizz", 0.7, 0.12)

    def Burn(self, currentScene):
        for building in currentScene.components[BuildingComponent][:]:
            bottom = (building.y + building.blueprint.size[1]) * TILE
            if currentScene.magmaY < bottom - 7:
                currentScene.city.BurnDown(building)

    def DriveMusic(self, currentScene, dt):
        gap = (currentScene.magmaY - currentScene.player.position[1]) / TILE
        heat = max(0.0, min(1.0, 1.35 - gap / 11))
        if self.surging > 0 or self.warned:
            heat = max(heat, 0.9)
        if not currentScene.magmaAwake:
            heat = 0.0
        layer = Sound.GetLayer(1)
        Sound.SetLayer(1, layer + (heat - layer) * min(1, dt * 1.2))

    # ---------------------------------------------------------------- drawing
    def SurfaceAt(self, magmaY, x):
        t, calm = self.time, 1 - self.crust * 0.8
        return magmaY + (math.sin(x * 0.045 + t * 1.3) * 2.2 + math.sin(x * 0.11 - t * 2.1) * 1.3) * calm

    def Draw(self, target, rendering):
        ox, oy = rendering.Origin()
        magmaY = self.scene.magmaY
        if magmaY - oy > SCREEN[1] + 12:
            return
        left = -ox
        points = [(left + x, self.SurfaceAt(magmaY, x) - oy) for x in range(0, FIELD_W + 1, 8)]
        def Band(offset, color, height=None):
            floor = SCREEN[1] + 20
            pygame.draw.polygon(target, color, [(x, y + offset) for x, y in points] + [(left + FIELD_W, floor), (left, floor)])
        crust = self.crust
        def Mix(hot, cold):
            return tuple(int(a + (b - a) * crust) for a, b in zip(hot, cold))
        Band(-2, Mix((255, 236, 150), (92, 74, 84)))
        Band(1, Mix((255, 168, 54), (62, 48, 60)))
        Band(6, Mix((238, 100, 40), (150, 62, 44)))
        Band(17, (196, 58, 36))
        Band(38, (134, 34, 40))
        for i in range(16): # Slow blobs
            phase = self.time * (0.10 + i % 5 * 0.03) + i * 0.37
            y = magmaY - oy + 60 - (phase % 1) * 52
            x = left + (i * 97 % FIELD_W) + math.sin(phase * 5) * 6
            r = 2 + i % 4
            pygame.draw.circle(target, (255, 150, 60) if i % 3 else (238, 100, 40), (x, y), r)
        if crust > 0.3:
            for i in range(0, FIELD_W, 26):
                pygame.draw.ellipse(target, (74, 58, 70), (left + i + (i * 7 % 13), self.SurfaceAt(magmaY, i) - oy - 2, 17, 5))
