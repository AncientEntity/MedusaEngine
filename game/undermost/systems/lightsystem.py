"""Lighting as one low resolution light map, multiplied over the world. The engine's LightingSystem can only darken with
per-pixel alpha and redraws every changed light, which is too slow for this many flickering lamps."""
import math

import pygame

from engine.ecs import EntitySystem
from game.undermost.assets import Art
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import *

SCALE = 4
AMBIENT = ((54, 40, 50), (36, 44, 62), (48, 46, 42))
WARM, LAMP, COOL, HOT = (255, 206, 150), (255, 226, 170), (150, 220, 255), (255, 130, 60)


class LightSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.time = 0.0
        self.cache = {}

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.map = pygame.Surface((SCREEN[0] // SCALE, SCREEN[1] // SCALE)).convert()
        self.full = pygame.Surface(SCREEN).convert()
        currentScene.CreateEntity("Light", [0, 0], [CanvasRenderer(self.Draw, DRAW_LIGHT)])

    def Update(self, currentScene):
        self.time += self.game.deltaTime

    def Glow(self, radius, color):
        size = max(4, int(radius * 2 / SCALE)) // 2 * 2
        key = (size, color)
        if key not in self.cache:
            surface = pygame.transform.smoothscale(Art.Image("light"), (size, size))
            surface.fill(color, special_flags=pygame.BLEND_RGB_MULT)
            self.cache[key] = surface
        return self.cache[key]

    def Add(self, x, y, radius, color):
        glow = self.Glow(radius, color)
        half = glow.get_width() / 2
        self.map.blit(glow, (x / SCALE - half, y / SCALE - half), special_flags=pygame.BLEND_RGB_ADD)

    def Draw(self, target, rendering):
        ox, oy = rendering.Origin()
        scene, light = self.scene, self.map
        light.fill(AMBIENT[scene.world.Stratum(int((oy + SCREEN[1] / 2) // TILE))])

        top = SURFACE_ROW * TILE - oy # Daylight
        if top > -60:
            light.fill((255, 250, 240), (0, 0, light.get_width(), max(0, top / SCALE)))
            for i in range(14):
                v = int(235 * (1 - i / 14))
                light.fill((v, int(v * 0.95), int(v * 0.85)), (0, top / SCALE + i, light.get_width(), 1), special_flags=pygame.BLEND_RGB_MAX)

        for building in scene.city.buildings:
            x, y = building.Center()
            radius = scene.city.LightRadius(building) * TILE * 1.25
            if -radius < y - oy < SCREEN[1] + radius:
                if building.broken:
                    radius *= 0.7
                flicker = int(math.sin(self.time * 7 + building.x) * 1.5) * SCALE
                color = LAMP if building.kind == "lantern" else COOL if building.kind == "chiller" else HOT if building.kind == "forge" else WARM
                self.Add(x - ox, y - oy, radius + flicker, color)
        for x, y in scene.world.pods:
            if -90 < y * TILE - oy < SCREEN[1] + 90:
                self.Add(x * TILE + 16 - ox, y * TILE + 16 - oy, 50 + int(math.sin(self.time * 3) * 2) * 4, (170, 140, 80))
        player = getattr(scene, "player", None)
        if player and scene.playerSystem.player and scene.playerSystem.player.dead <= 0:
            self.Add(player.position[0] - ox, player.position[1] - oy, 104, (255, 236, 200))

        level = scene.magmaY - oy
        if level < SCREEN[1] + 110:
            heat = 1 - scene.magma.crust * 0.6
            for i in range(28):
                v = (1 - i / 28) ** 1.5 * heat
                light.fill((int(255 * v), int(120 * v), int(55 * v)), (0, level / SCALE - i, light.get_width(), 1), special_flags=pygame.BLEND_RGB_ADD)
            light.fill((255, 240, 225), (0, level / SCALE, light.get_width(), light.get_height()))

        pygame.transform.smoothscale(light, SCREEN, self.full)
        target.blit(self.full, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
