"""Everything that is only there to feel good: sparks, words, rings, shake and flashes."""
import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.noisecomplaint import pixelfont
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.systems.rendering import CanvasComponent, ToView, VIEW_H, VIEW_W

INK = (27, 18, 38)


class EffectsSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.particles = []     # [x, y, vx, vy, life, maxLife, color, size, gravity]
        self.words = []         # [text, x, y, life, maxLife, color, scale]
        self.rings = []         # [x, y, life, maxLife, color, radius]
        self.slashes = []       # [x, y, facing, life, color, low]
        self.banner = None      # [text, life, maxLife, color, scale]
        self.shake = 0.0
        self.flash = None       # [color, life, maxLife]
        self.paused = False

    def OnEnable(self, currentScene: Scene):
        currentScene.CreateEntity("Effects", [0, 0], [CanvasComponent(self.DrawWorld, 60)])
        currentScene.CreateEntity("Banner", [0, 0], [CanvasComponent(self.DrawScreen, 200)])

    # --- Making them. World coordinates: y up from the floor. ---
    def Burst(self, x, y, count, color, speed=150, size=2):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            v = speed * random.uniform(0.3, 1)
            life = random.uniform(0.2, 0.55)
            self.particles.append([x, 72 - y, math.cos(angle) * v, math.sin(angle) * v - 40, life, life, color, random.choice((size, size + 1)), 340])

    def Notes(self, x, y, color, count=1):
        for _ in range(count):
            life = random.uniform(0.9, 1.5)
            self.particles.append([x + random.uniform(-8, 8), 72 - y, random.uniform(-16, 16), random.uniform(-46, -26), life, life, color, 0, 0])

    def Dust(self, x, count=4):
        for _ in range(count):
            life = random.uniform(0.2, 0.4)
            self.particles.append([x + random.uniform(-6, 6), 71, random.uniform(-40, 40), random.uniform(-26, -4), life, life, (206, 196, 210), 2, 60])

    def Word(self, text, x, y, color, scale=1, life=0.6):
        for word in self.words:         # Keep the pile readable: newer words push older ones up
            overlap = word[2] + 9 * word[6] - (72 - y)
            if abs(word[1] - x) < 60 and 0 < overlap < 34:
                word[2] -= overlap
        self.words.append([text, x, 72 - y, life, life, color, scale])

    def Ring(self, x, y, color, radius=26, life=0.25):
        self.rings.append([x, 72 - y, life, life, color, radius])

    def Slash(self, x, y, facing, color, low=False):
        self.slashes.append([x, 72 - y, facing, 0.12, color, low])

    def Banner(self, text, life=1.0, color=(250, 246, 236), small=False):
        self.banner = [text, life, life, color, 2 if small else 3 if pixelfont.Width(text, 4, True) > 250 else 4]

    def Shake(self, amount):
        if save["shake"]:
            self.shake = max(self.shake, amount)

    def Flash(self, color, life):
        self.flash = [color, life, life]

    # --- Running them ---
    def Update(self, currentScene: Scene):
        if self.paused:
            return
        dt = min(conductor.realDelta, 0.05)
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[8] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0][-260:]
        for group, index in ((self.words, 3), (self.rings, 2), (self.slashes, 3)):
            for item in group:
                item[index] -= dt
            group[:] = [item for item in group if item[index] > 0]
        for word in self.words:
            word[2] -= 26 * dt * (word[3] / word[4])
        if self.banner:
            self.banner[1] -= dt
            if self.banner[1] <= 0:
                self.banner = None
        if self.flash:
            self.flash[1] -= dt
            if self.flash[1] <= 0:
                self.flash = None
        self.shake = max(0.0, self.shake - 34 * dt)
        camera = RenderingSystem.instance.cameraPosition
        amount = min(8.0, self.shake)
        camera[0] = round(random.uniform(-amount, amount))
        camera[1] = round(random.uniform(-amount, amount) * 0.5)

    def DrawWorld(self, target):
        for x, y, facing, life, color, low in self.slashes:
            vx, vy = ToView((x, y))
            size = 30 if low else 24
            rect = pygame.Rect(0, 0, size * 2, size)
            rect.center = (vx, vy)
            start, end = (-1.0, 1.0) if facing > 0 else (math.pi - 1.0, math.pi + 1.0)
            pygame.draw.arc(target, color, rect, start, end, max(1, int(life / 0.12 * 5)))
        for x, y, life, full, color, radius in self.rings:
            t = 1 - life / full
            pygame.draw.circle(target, color, ToView((x, y)), max(2, radius * (0.3 + 0.7 * t)), max(1, round(4 * (1 - t))))
        for x, y, _, _, life, full, color, size, _ in self.particles:
            vx, vy = ToView((x, y))
            if size:
                s = size if life > full * 0.4 else max(1, size - 1)
                target.fill(color, (vx, vy, s, s))
            else:
                self.DrawNote(target, vx + math.sin(life * 7) * 4, vy, color)
        for text, x, y, life, full, color, scale in self.words:
            vx, vy = ToView((x, y))
            grow = scale + (1 if full - life < 0.05 else 0)
            pixelfont.Draw(target, text, vx, vy, color, grow, 0.5, INK, bold=scale > 1)

    @staticmethod
    def DrawNote(target, x, y, color):
        x, y = round(x), round(y)
        for c, dx, dy in ((INK, 1, 1), (color, 0, 0)):
            target.fill(c, (x + 3 + dx, y - 7 + dy, 1, 8))
            target.fill(c, (x + 4 + dx, y - 7 + dy, 2, 2))
            target.fill(c, (x + dx, y - 1 + dy, 4, 3))

    def DrawScreen(self, target):
        if self.flash:
            color, life, full = self.flash
            veil = pygame.Surface((VIEW_W, VIEW_H))
            veil.fill(color)
            veil.set_alpha(int(170 * life / full))
            target.blit(veil, (0, 0))
        if self.banner:
            text, life, full, color, scale = self.banner
            age = full - life
            y = 80 - scale * 3 - max(0, 0.08 - age) * 300
            alpha = 255 if life > 0.15 else int(255 * life / 0.15)
            pixelfont.Draw(target, text, VIEW_W / 2, y, color, scale, 0.5, INK, bold=True, shadow=INK, alpha=alpha)
