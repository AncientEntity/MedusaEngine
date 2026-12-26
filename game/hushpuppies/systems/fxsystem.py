"""Particles, popups, noise rings and screen shake, drawn on one canvas above the world."""
import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.hushpuppies.constants import CREAM, INK, LIME, MIST, VIEW_H, VIEW_W, TileCentre
from game.hushpuppies.ui import text


class FxSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.particles = []     # [x, y, vx, vy, gravity, life, total, colour, size, kind]
        self.popups = []        # [text, x, y, age, colour]
        self.rings = []         # [x, y, radius, age, duration, colour]
        self.shake = 0.0

    # ---- Making things ----

    def Add(self, x, y, vx, vy, gravity, life, colour, size, kind="dot"):
        if len(self.particles) < 260:
            self.particles.append([x, y, vx, vy, gravity, life, life, colour, size, kind])

    def Burst(self, position, count, colour, speed):
        for _ in range(count):
            angle = random.random() * math.tau
            pace = speed * random.uniform(0.3, 1.0)
            self.Add(position[0], position[1], math.cos(angle) * pace, math.sin(angle) * pace - speed * 0.5, 130,
                     random.uniform(0.25, 0.6), colour, random.choice((1, 2)))

    def Steam(self, position):
        self.Add(position[0], position[1], random.uniform(-4, 4), random.uniform(-20, -11), 0,
                 random.uniform(0.5, 1.0), CREAM, 2, "fade")

    def Puff(self, position, colour):
        self.Add(position[0] + random.randint(-5, 5), position[1], random.uniform(-8, 8), random.uniform(-26, -12), 0,
                 random.uniform(0.6, 1.3), colour, 4, "fade")

    def Wisp(self, tile, smell):
        x, y = TileCentre(*tile)
        self.Add(x + random.randint(-7, 7), y + random.randint(-5, 6), random.uniform(-3, 3), random.uniform(-9, -4), 0,
                 random.uniform(0.8, 1.5), LIME, min(3, 1 + int(smell * 1.4)), "wisp")

    def Say(self, position, words, colour):
        # Lift popups that would land on top of each other.
        y = position[1] - 24
        for popup in self.popups:
            if abs(popup[1] - position[0]) < 40 and abs(popup[2] - y) < 10 and popup[3] < 0.4:
                y = popup[2] - 11
        self.popups.append([words, position[0], y, 0.0, colour])

    def Ring(self, position, radius, colour=MIST, duration=0.45):
        self.rings.append([position[0], position[1], radius, 0.0, duration, colour])

    def Shake(self, amount):
        self.shake = max(self.shake, amount)

    # ---- Every frame ----

    def Update(self, currentScene : Scene):
        delta = self.game.deltaTime
        canvas = currentScene.fxCanvas
        canvas.fill((0, 0, 0, 0))
        camera = RenderingSystem.instance.cameraPosition
        ox, oy = VIEW_W / 2, VIEW_H / 2

        self.shake = max(0.0, self.shake - currentScene.realDelta * 14)
        if self.shake > 0 and not currentScene.isPaused:
            camera[0] = random.uniform(-self.shake, self.shake)
            camera[1] = random.uniform(-self.shake, self.shake)
        else:
            camera[0] = camera[1] = 0

        for ring in self.rings:
            ring[3] += delta
            amount = min(1.0, ring[3] / ring[4])
            colour = ring[5] + (int(200 * (1 - amount)),)
            radius = max(2, ring[2] * (1 - (1 - amount) ** 2))
            pygame.draw.circle(canvas, colour, (ring[0] + ox, ring[1] + oy), radius, 1 if amount > 0.4 else 2)
        self.rings = [ring for ring in self.rings if ring[3] < ring[4]]

        alive = []
        for p in self.particles:
            p[5] -= delta
            if p[5] <= 0:
                continue
            p[3] += p[4] * delta
            p[0] += p[2] * delta
            p[1] += p[3] * delta
            fraction = p[5] / p[6]
            x, y, size = p[0] + ox, p[1] + oy, p[8]
            if p[9] == "dot":
                canvas.fill(p[7], (x, y, size, size))
            elif p[9] == "fade":
                grown = size + (1 - fraction) * size
                pygame.draw.circle(canvas, p[7] + (int(150 * fraction),), (x, y), grown)
            else:   # A little squiggle, drifting up
                colour = p[7] + (int(190 * math.sin(fraction * math.pi)),)
                for i in range(2 + size):
                    canvas.fill(colour, (x + round(math.sin(p[5] * 5 + i * 1.3) * 1.6), y + i, 1, 1))
            alive.append(p)
        self.particles = alive

        for popup in self.popups:
            popup[3] += delta
            rise = 9 * (1 - (1 - min(1.0, popup[3] / 0.35)) ** 3)
            x = max(-VIEW_W / 2 + 24, min(VIEW_W / 2 - 24, popup[1]))
            if popup[3] < 0.8 or int(popup[3] * 16) % 2:
                text.Draw(canvas, popup[0], (x + ox, popup[2] - rise + oy), popup[4], outline=INK, align=0.5)
        self.popups = [popup for popup in self.popups if popup[3] < 1.05]
