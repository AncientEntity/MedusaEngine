import math

import pygame

from engine.ecs import EntitySystem
from game.components.canvas import CanvasRenderer
from game.core import art
from game.systems.stage import HEIGHT, WIDTH

AMBIENT = {"down": (122, 106, 124), "up": (112, 112, 142), "attic": (112, 112, 130)}


class LampSystem(EntitySystem):
    """Darkens the room, except where there is light. The engine's LightingSystem can only fade to black; multiplying
    lets the lantern be warm and whatever lives here be cold."""
    def __init__(self, theme):
        super().__init__([])
        self.removeOnHeadless = True
        self.ambient = AMBIENT[theme]
        self.map = None
        self.lights = []    # (name, x, y) in stage pixels, refilled by the room every frame

    def OnEnable(self, currentScene):
        self.map = pygame.Surface((WIDTH, HEIGHT))
        currentScene.CreateEntity("Darkness", [0, 0], [CanvasRenderer(self.Draw, 500)])

    def Draw(self, target, stage):
        now = pygame.time.get_ticks() / 1000
        self.map.fill(self.ambient)
        for index, (name, x, y) in enumerate(self.lights):
            light = art.Get(f"light_{name}")
            flicker = math.sin(now * 11 + index) + math.sin(now * 17.3 + index * 2)
            offset = (round(flicker * 0.7), round(flicker * 0.5)) if name in ("warm", "small") else (0, 0)
            self.map.blit(light, (x - light.get_width() // 2 + offset[0], y - light.get_height() // 2 + offset[1]), special_flags=pygame.BLEND_RGB_ADD)
        target.blit(self.map, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
