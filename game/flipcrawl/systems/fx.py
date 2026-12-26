"""Particles, floating text, screen shake and flashes, drawn on two canvases: one under the monsters, one over the ball.

The engine's ParticleEmitterComponent runs on real time inside the renderer, so it can't pause or slow down with the
game. These follow the game clock."""
import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.flipcrawl import assets, pixelfont
from game.flipcrawl.savedata import save
from game.flipcrawl.settings import *


class Canvas:
    """Stands in for a Sprite, exposing a surface that is redrawn every frame."""
    def __init__(self, size=(TABLE_W, TABLE_H)):
        self.surface = pygame.Surface(size, pygame.SRCALPHA)

    def GetSprite(self):
        return self.surface


class FxSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.under = None
        self.over = None
        self.shakeOffset = [0, 0]
        self._particles = []        # [x, y, vx, vy, life, total, color, gravity]
        self._floats = []           # [x, y, text, color, life, scale]
        self._rings = []            # [x, y, color, size, life]
        self._bolts = []            # [points, color, life]
        self._coins = []            # [x, y, vx, vy, age]
        self._banner = None         # [text, color, age, total]
        self._shake = 0.0
        self._flash = None          # [color, life, total]
        self._flashSurface = None

    def OnEnable(self, currentScene : Scene):
        self.under, self.over = Canvas(), Canvas()
        currentScene.CreateEntity("FxUnder", [112, 160], [SpriteRenderer(self.under, ORDER_UNDER)])
        currentScene.CreateEntity("FxOver", [112, 160], [SpriteRenderer(self.over, ORDER_OVER)])
        self._flashSurface = pygame.Surface((TABLE_W, TABLE_H), pygame.SRCALPHA)

    # ------------------------------------------------------------ requests
    def Burst(self, x, y, color, count, speed, up=False):
        for _ in range(min(count, 420 - len(self._particles))):
            angle = random.uniform(-math.pi, 0) if up else random.uniform(0, math.tau)
            v = speed * random.uniform(0.25, 1.0)
            life = random.uniform(0.2, 0.55)
            self._particles.append([x, y, math.cos(angle) * v, math.sin(angle) * v, life, life, color, 160])

    def Poof(self, x, y):
        for _ in range(8):
            angle = random.uniform(0, math.tau)
            life = random.uniform(0.3, 0.6)
            self._particles.append([x, y, math.cos(angle) * 30, math.sin(angle) * 22, life, life, Pal.STONE, -20])

    def Dust(self, x, y):
        for side in (-1, 1):
            for _ in range(2):
                self._particles.append([x, y, side * random.uniform(15, 45), -8, 0.3, 0.3, Pal.STONE, 0])

    def Float(self, x, y, text, color, big=False):
        width = pixelfont.Width(text, 2 if big else 1)
        x = Clamp(x, 10 + width / 2, TABLE_W - 10 - width / 2)
        for other in self._floats:              # Stack rather than overlap
            gap = 18 if big else 9
            if abs(other[0] - x) < 30 and abs(other[1] - y) < gap:
                y = other[1] - gap
        self._floats.append([x, y, text, color, 0.95, 2 if big else 1])
        del self._floats[:-14]

    def Ring(self, x, y, color, size):
        self._rings.append([x, y, color, size, 0.35])

    def Bolt(self, start, end, color):
        points = []
        steps = max(3, int(math.hypot(end[0] - start[0], end[1] - start[1]) / 12))
        for i in range(steps + 1):
            t = i / steps
            wobble = 0 if i in (0, steps) else 5
            points.append((start[0] + (end[0] - start[0]) * t + random.uniform(-wobble, wobble),
                           start[1] + (end[1] - start[1]) * t + random.uniform(-wobble, wobble)))
        self._bolts.append([points, color, 0.22])

    def Coins(self, x, y, count):
        for _ in range(count):
            self._coins.append([x, y, random.uniform(-70, 70), random.uniform(-110, -20), random.uniform(-0.2, 0)])
        del self._coins[:-40]

    def Banner(self, text, color, seconds=1.4):
        self._banner = [text, color, 0.0, seconds]

    def Shake(self, amount):
        if save["shake"]:
            self._shake = min(14, max(self._shake, amount))

    def Flash(self, color, seconds):
        self._flash = [color, seconds, seconds]

    def Clear(self):
        for group in (self._particles, self._floats, self._rings, self._bolts):
            group.clear()

    # ------------------------------------------------------------ frame
    def Update(self, currentScene : Scene):
        dt = currentScene.clock.dt
        real = 0 if currentScene.clock.paused else currentScene.clock.realDt
        self.under.surface.fill((0, 0, 0, 0))
        over = self.over.surface
        over.fill((0, 0, 0, 0))
        currentScene.painter.Paint(currentScene, self.under.surface, over)

        alive = []
        for p in self._particles:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[3] += p[7] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            alive.append(p)
            size = 3 if p[4] > p[5] * 0.6 else 2 if p[4] > p[5] * 0.25 else 1
            over.fill(p[6], (int(p[0]), int(p[1]), size, size))
        self._particles = alive

        for ring in self._rings[:]:
            ring[4] -= dt
            if ring[4] <= 0:
                self._rings.remove(ring)
                continue
            t = 1 - ring[4] / 0.35
            radius = int(ring[3] * (1 - (1 - t) ** 2))
            if radius > 1:
                pygame.draw.circle(over, ring[2], (int(ring[0]), int(ring[1])), radius, max(1, int(4 * (1 - t))))

        for bolt in self._bolts[:]:
            bolt[2] -= dt
            if bolt[2] <= 0:
                self._bolts.remove(bolt)
                continue
            pygame.draw.lines(over, bolt[1], False, bolt[0], 3 if bolt[2] > 0.1 else 1)
            if bolt[2] > 0.1:
                pygame.draw.lines(over, Pal.WHITE, False, bolt[0], 1)

        coin = assets.Surface("ui_coin")
        for c in self._coins[:]:
            c[4] += dt
            if c[4] < 0.35:
                c[3] += 260 * dt
            else:                               # Then fly to the purse in the left panel
                pull = min(1, dt * 7)
                c[2] += (-420 - c[2]) * pull
                c[3] += ((96 - c[1]) * 3 - c[3]) * pull
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            if c[0] < 0:
                self._coins.remove(c)
                continue
            over.blit(coin, (int(c[0]) - 4, int(c[1]) - 4))

        for f in self._floats[:]:
            f[4] -= dt
            if f[4] <= 0:
                self._floats.remove(f)
                continue
            f[1] -= 26 * dt * f[4]
            pixelfont.Write(over, f[2], f[0], f[1], f[3], 0.5, f[5])

        if self._banner:
            self._PaintBanner(over, real)

        if self._flash:
            color, life, total = self._flash
            self._flash[1] -= real
            if self._flash[1] <= 0:
                self._flash = None
            else:
                self._flashSurface.fill(color + (int(130 * life / total),))
                over.blit(self._flashSurface, (0, 0))

        self._shake = max(0, self._shake - real * max(12, self._shake * 7))
        if self._shake > 0.3 and real:
            self.shakeOffset = [random.uniform(-1, 1) * self._shake * 0.6, random.uniform(-1, 1) * self._shake * 0.6]
        else:
            self.shakeOffset = [0, 0]

    def _PaintBanner(self, over, real):
        text, color, age, total = self._banner
        self._banner[2] += real
        if age > total:
            self._banner = None
            return
        openness = min(1, age / 0.14, (total - age) / 0.18)
        scale = 2 if pixelfont.Width(text, 2) < TABLE_W - 24 else 1
        height = int((14 + 9 * scale) * max(0, openness))
        if height < 2:
            return
        y = 178
        over.fill(Pal.INK + (235,), (8, y - height // 2, 208, height))
        over.fill(color, (8, y - height // 2, 208, 1))
        over.fill(color, (8, y + height // 2, 208, 1))
        if openness > 0.7:
            slide = (1 - min(1, age / 0.25)) * 60
            pixelfont.Write(over, text, 112 + slide, y - 4 * scale, color, 0.5, scale)
