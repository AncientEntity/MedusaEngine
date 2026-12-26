"""Sky, sea and the moving surface line, for every scene."""
import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.deckhand import gfx
from game.deckhand.constants import *
from game.deckhand.core import Clock, DrawComponent, Fx

RIPPLE = {"dusk": (FOAM, CREAM), "night": (AQUA, FOAM), "storm": (AQUA, SILVER)}


class ScenerySystem(EntitySystem):
    def __init__(self, zone="dusk"):
        super().__init__([])
        self.zone = zone
        self.lightning = 0.0
        self.nextBolt = 4.0
        self.rain = [[random.uniform(0, VIEW_W), random.uniform(0, SURFACE_Y), random.uniform(170, 260)] for _ in range(70)] if zone == "storm" else []

    def OnEnable(self, currentScene):
        sky, water = gfx.Image(f"sky_{self.zone}"), gfx.Image(f"water_{self.zone}")
        currentScene.CreateEntity("Sky", [0, 0], [DrawComponent(lambda t: self._Layer(t, sky, 0, .4), ORDER_SKY)])
        currentScene.CreateEntity("Water", [0, 0], [DrawComponent(lambda t: self._Layer(t, water, SURFACE_Y, 1), ORDER_WATER),
                                                    DrawComponent(self.DrawSurface, ORDER_WATER + 1)])

    def _Layer(self, target, image, y, depth):
        sx, sy = Fx.ShakeOffset()
        ox, oy = round(-sx * depth), round(y - sy * depth)
        if ox or sy:        # Cover the edges the shake would uncover
            target.blit(image, (0, y))
        target.blit(image, (ox, oy))
        if y == 0 and self.zone == "storm":
            if self.lightning > 0:
                gfx.Shade(target, (0, 0, VIEW_W, SURFACE_Y), self.lightning * 120, CREAM)
            for r in self.rain:
                pygame.draw.line(target, GREY, (r[0], r[1]), (r[0] - 2, r[1] + 6))
        if y == 0:          # The lighthouse beam
            t = Clock.time * .8
            reach = math.cos(t) * 90
            if abs(reach) > 14:
                points = [(60, 44), (60 + reach, 36), (60 + reach, 54)]
                beam = pygame.Surface((184, 24), pygame.SRCALPHA)
                pygame.draw.polygon(beam, (255, 243, 214, 42), [(92, 12), (92 + reach, 2), (92 + reach, 22)])
                target.blit(beam, (60 - 92, 44 - 12))

    def Update(self, currentScene):
        dt = Clock.dt
        for r in self.rain:
            r[1] += r[2] * dt
            r[0] -= r[2] * .3 * dt
            if r[1] > SURFACE_Y - 6:
                r[0], r[1] = random.uniform(0, VIEW_W + 40), -8
        if self.zone == "storm":
            self.lightning = max(0, self.lightning - dt * 3)
            self.nextBolt -= dt
            if self.nextBolt < 0:
                self.nextBolt = random.uniform(5, 12)
                self.lightning = 1
                from game.deckhand.audio import Audio
                Audio.Play("thunder", .5)

    def DrawSurface(self, target):
        sx, sy = Fx.ShakeOffset()
        low, high = RIPPLE[self.zone]
        rough = 2.2 if self.zone == "storm" else 1.2
        for i, (color, dy) in enumerate(((low, 1), (high, 0))):
            pts = [(x - sx, SURFACE_Y - sy + dy + math.sin(x * .045 + Clock.time * 1.7 + i) * rough + math.sin(x * .13 - Clock.time * 2.3) * .8) for x in range(-12, VIEW_W + 20, 8)]
            pygame.draw.lines(target, color, False, pts)
