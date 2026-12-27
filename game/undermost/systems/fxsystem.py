"""Particles, floating text, flying pickups and screen shake, all drawn by one entity."""
import math
import random

import pygame

from engine.ecs import EntitySystem
from game.undermost.assets import Art, Text
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import DRAW_FX, DRAW_OVERLAY
from game.undermost.settings import Settings

ROCK_COLORS = [((87, 57, 70), (125, 80, 88), (56, 35, 47)), ((53, 83, 108), (82, 125, 146), (34, 54, 76)), ((109, 82, 50), (151, 119, 71), (71, 52, 31))]
MAX_PARTICLES = 420


class FxSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.particles = []     # [x, y, vx, vy, life, maxLife, color, size, gravity]
        self.texts = []         # [x, y, text, color, life]
        self.pickups = []       # [x, y, vx, vy, icon, age]
        self.rings = []         # [x, y, radius, maxRadius, color]
        self.shake = 0.0
        self.time = 0.0

    def OnEnable(self, currentScene):
        currentScene.CreateEntity("Fx", [0, 0], [CanvasRenderer(self.Draw, DRAW_FX)])
        currentScene.CreateEntity("FxText", [0, 0], [CanvasRenderer(self.DrawTexts, DRAW_OVERLAY + 1)])

    # ---------------------------------------------------------------- spawning
    def Emit(self, x, y, count, colors, speed=60, life=0.5, size=2, gravity=260, up=0.0, spread=3):
        for _ in range(min(count, MAX_PARTICLES - len(self.particles))):
            angle = random.random() * math.tau
            v = speed * random.uniform(0.3, 1.0)
            t = life * random.uniform(0.6, 1.2)
            self.particles.append([x + random.uniform(-spread, spread), y + random.uniform(-spread, spread),
                                   math.cos(angle) * v, math.sin(angle) * v - up, t, t, random.choice(colors), size, gravity])

    def Rock(self, x, y, stratum, count=8):
        self.Emit(x, y, count, ROCK_COLORS[stratum], 75, 0.55, 2, 380, 25, 5)

    def Steam(self, x, y, count=5, up=45):
        self.Emit(x, y, count, ((235, 240, 250), (190, 200, 220), (150, 160, 185)), 22, 0.8, 3, -30, up, 4)

    def Sparks(self, x, y, count=8):
        self.Emit(x, y, count, ((255, 240, 180), (255, 180, 70), (240, 110, 40)), 95, 0.4, 1, 200, 20, 2)

    def Popup(self, x, y, text, color):
        self.texts.append([x, y, text, color, 1.1])

    def Pickup(self, x, y, icon):
        if len(self.pickups) < 40:
            self.pickups.append([x, y, random.uniform(-50, 50), random.uniform(-90, -30), icon, 0.0])

    def Ring(self, x, y, radius, color):
        self.rings.append([x, y, 4.0, radius, color])

    def Shake(self, amount):
        self.shake = min(9.0, max(self.shake, amount))

    # ---------------------------------------------------------------- simulation
    def Update(self, currentScene):
        dt = currentScene.dt
        self.time += dt
        self.shake = max(0.0, self.shake - self.game.deltaTime * 14)
        if not dt:
            return
        for p in self.particles:
            p[3] += p[8] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]
        for t in self.texts:
            t[1] -= 18 * dt
            t[4] -= dt
        self.texts = [t for t in self.texts if t[4] > 0]
        for ring in self.rings:
            ring[2] += (ring[3] - ring[2]) * min(1, dt * 9) + 6 * dt
        self.rings = [r for r in self.rings if r[2] < r[3] - 0.5]
        home = getattr(currentScene, "player", None)
        if home:
            hx, hy = home.position
            for p in self.pickups[:]:
                p[5] += dt
                pull = min(1.0, p[5] * 2.2) * 900
                dx, dy = hx - p[0], hy - p[1]
                d = math.hypot(dx, dy) + 0.01
                p[2] = p[2] * (1 - 4 * dt) + dx / d * pull * dt
                p[3] = p[3] * (1 - 4 * dt) + dy / d * pull * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                if d < 9 or p[5] > 1.6:
                    self.pickups.remove(p)

    def GetShake(self):
        if not Settings.values["shake"] or self.shake <= 0:
            return 0, 0
        return round(random.uniform(-1, 1) * self.shake * 0.7), round(random.uniform(-1, 1) * self.shake)

    # ---------------------------------------------------------------- drawing
    def Draw(self, target, rendering):
        ox, oy = rendering.Origin()
        for x, y, _, _, life, maxLife, color, size, _ in self.particles:
            s = max(1, round(size * min(1, life / maxLife * 1.6)))
            target.fill(color, (x - ox - s / 2, y - oy - s / 2, s, s))
        for x, y, radius, maxRadius, color in self.rings:
            pygame.draw.circle(target, color, (x - ox, y - oy), int(radius), max(1, int(4 * (1 - radius / maxRadius))))

    def DrawTexts(self, target, rendering):
        ox, oy = rendering.Origin()
        for x, y, _, _, icon, _ in self.pickups:
            surface = Art.Get(icon)
            target.blit(surface, (int(x - ox) - 5, int(y - oy) - 5))
        for x, y, text, color, life in self.texts:
            Text.Draw(target, text, (x - ox, y - oy), color, align="center", alpha=int(255 * min(1, life * 2.5)))
