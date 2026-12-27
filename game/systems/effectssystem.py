import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game import assets, session

MAX_SPECKS = 420


class EffectsSystem(EntitySystem):
    """Specks, rings, flying words and screen shake. They are only pictures, so they are plain lists rather than entities.
    OverlaySystem draws them."""
    def __init__(self):
        super().__init__()
        self.specks = []        # [x, y, z, vx, vy, vz, life, start life, color, size]
        self.rings = []         # [x, y, radius, end radius, life, start life, color]
        self.words = []         # [x, y, text, color, size, life]
        self.shots = []         # [x0, y0, x1, y1, time, duration, color], a spitter's spit
        self.shake = 0.0
        self.flash = 0.0
        self.home = None        # Where the camera rests

    def Update(self, currentScene : Scene):
        dt = currentScene.Delta()
        for speck in self.specks:
            speck[0] += speck[3] * dt
            speck[1] += speck[4] * dt
            speck[2] += speck[5] * dt
            speck[5] -= 260 * dt
            if speck[2] < 0:
                speck[2] = 0
                speck[5] *= -0.4
                speck[3] *= 0.6
                speck[4] *= 0.6
            speck[6] -= dt
        self.specks = [speck for speck in self.specks if speck[6] > 0]
        for ring in self.rings:
            ring[4] -= dt
        self.rings = [ring for ring in self.rings if ring[4] > 0]
        for word in self.words:
            word[5] -= dt
            word[1] -= dt * 16
        self.words = [word for word in self.words if word[5] > 0]
        for shot in self.shots:
            shot[4] += dt
        self.shots = [shot for shot in self.shots if shot[4] < shot[5]]

        self.flash = max(self.flash - dt * 3, 0)
        self.shake = max(self.shake - self.game.deltaTime * 16, 0)
        renderer = RenderingSystem.instance
        if renderer and self.home:
            amount = min(self.shake, 7) if session.settings["shake"] else 0
            renderer.cameraPosition = [self.home[0] + round(random.uniform(-amount, amount)), self.home[1] + round(random.uniform(-amount, amount))]

    def Shake(self, amount):
        self.shake = max(self.shake, amount)

    def Burst(self, x, y, colors, count=10, speed=50, up=60, life=0.6, size=2, z=0):
        for _ in range(min(count, MAX_SPECKS - len(self.specks))):
            angle, push = random.uniform(0, math.tau), random.uniform(0.2, 1) * speed
            time = random.uniform(0.5, 1) * life
            self.specks.append([x, y, z, math.cos(angle) * push, math.sin(angle) * push * 0.8, random.uniform(0.3, 1) * up,
                                time, time, random.choice(colors), random.choice((1, size))])

    def Ring(self, x, y, start, end, color, life=0.4):
        self.rings.append([x, y, start, end, life, life, color])

    def Say(self, x, y, text, color=assets.CREAM, size=10, life=1.1):
        self.words.append([x, y, text, color, size, life])

    def Spit(self, x0, y0, x1, y1, color):
        self.shots.append([x0, y0, x1, y1, 0.0, 0.16, color])
