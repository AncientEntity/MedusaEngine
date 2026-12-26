import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.tilldeath.assets import INK, SCREEN_HEIGHT, SCREEN_WIDTH, WHITE, Rotated
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import save

MAX_PARTICLES = 500


class EffectsSystem(EntitySystem):
    """Particles, debris, popups and rings, all drawn to one transparent canvas, plus screen shake and hit pauses.

    The engine's emitters keep running while the game is paused, and one-off bursts need an entity each. This has one clock,
    `timeScale`, which the field sets to 0 when paused."""
    def __init__(self, drawOrder=20):
        super().__init__()
        self.removeOnHeadless = True
        self.drawOrder = drawOrder
        self.timeScale = 1.0
        self.canvas = None
        self.terrain = None         # Set this for debris to bounce off the ground.
        self.particles = []
        self.debris = []
        self.popups = []
        self.rings = []
        self.painters = []          # Functions of (canvas) for systems that want to draw simple shapes.
        self.basePosition = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self._shake = 0.0
        self._hitStop = 0.0

    def OnEnable(self, currentScene : Scene):
        self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA).convert_alpha()
        renderer = SpriteRenderer(None, self.drawOrder)
        renderer.sprite = self.canvas
        currentScene.CreateEntity("Effects Canvas", [SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2], [renderer])

    # Requests
    def Burst(self, x, y, colors, count, speed=60, gravity=160, life=0.5, size=2, up=0.0, spread=0):
        for _ in range(min(count, MAX_PARTICLES - len(self.particles))):
            angle = random.uniform(0, math.tau)
            power = speed * random.uniform(0.3, 1)
            life_ = life * random.uniform(0.5, 1.1)
            self.particles.append([x + random.uniform(-spread, spread), y, math.cos(angle) * power, math.sin(angle) * power - up,
                                   gravity, life_, life_, size, random.choice(colors)])

    def Spark(self, x, y, vx, vy, color, life, size=1, gravity=0):
        if len(self.particles) < MAX_PARTICLES:
            self.particles.append([x, y, vx, vy, gravity, life, life, size, color])

    def Debris(self, surface, x, y, vx, vy, life=1.4):
        self.debris.append([surface, x, y, vx, vy, random.uniform(0, 360), random.uniform(-700, 700), life])

    def Popup(self, text, x, y, color=WHITE, life=1.0, scale=1):
        surface = RenderText(text, color, scale)
        x = max(surface.get_width() / 2 + 2, min(SCREEN_WIDTH - surface.get_width() / 2 - 2, x))
        self.popups.append([surface, x, max(24, y), life, life])

    def Ring(self, x, y, radius, color, life=0.35, width=2):
        self.rings.append([x, y, radius, color, life, life, width])

    def Shake(self, amount):
        if save.data["shake"]:
            self._shake = max(self._shake, amount)

    def HitStop(self, seconds):
        self._hitStop = max(self._hitStop, seconds)

    @property
    def stopped(self):
        return self._hitStop > 0

    def Update(self, currentScene : Scene):
        realDelta = self.game.deltaTime
        dt = realDelta * self.timeScale
        if self.timeScale > 0:
            self._hitStop = max(0.0, self._hitStop - realDelta)
        if self._hitStop > 0:
            dt = 0

        camera = RenderingSystem.instance
        if self._shake > 0.2 and self.timeScale > 0:
            self._shake *= max(0.0, 1 - 9 * realDelta)
            camera.cameraPosition = [self.basePosition[0] + random.uniform(-self._shake, self._shake),
                                     self.basePosition[1] + random.uniform(-self._shake, self._shake)]
        else:
            self._shake = 0.0
            camera.cameraPosition = list(self.basePosition)

        canvas = self.canvas
        canvas.fill((0, 0, 0, 0))
        for painter in self.painters:
            painter(canvas)

        alive = []
        for p in self.particles:
            p[5] -= dt
            if p[5] <= 0:
                continue
            p[3] += p[4] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            size = p[7] if p[5] > p[6] * 0.4 else max(1, p[7] - 1)
            canvas.fill(p[8], (round(p[0]), round(p[1]), size, size))
            alive.append(p)
        self.particles = alive

        for d in self.debris[:]:
            d[7] -= dt
            if d[7] <= 0:
                self.debris.remove(d)
                continue
            d[4] += 620 * dt
            nextY = d[2] + d[4] * dt
            if self.terrain and self.terrain.IsSolid(int(d[1] // 16), int((nextY + 2) // 16)) and d[4] > 0:
                d[4] *= -0.45
                d[3] *= 0.6
                d[6] *= 0.5
            else:
                d[2] = nextY
            d[1] += d[3] * dt
            d[5] += d[6] * dt
            image = Rotated(d[0], int(d[5] // 30 * 30) % 360)
            if d[7] > 0.3 or int(d[7] * 30) % 2:
                canvas.blit(image, (d[1] - image.get_width() / 2, d[2] - image.get_height() / 2))

        for ring in self.rings[:]:
            ring[4] -= dt
            if ring[4] <= 0:
                self.rings.remove(ring)
                continue
            progress = 1 - (ring[4] / ring[5]) ** 2
            pygame.draw.circle(canvas, INK, ring[:2], ring[2] * progress + 1, ring[6] + 2)
            pygame.draw.circle(canvas, ring[3], ring[:2], ring[2] * progress, ring[6])

        for popup in self.popups[:]:
            popup[3] -= dt
            if popup[3] <= 0:
                self.popups.remove(popup)
                continue
            age = popup[4] - popup[3]
            y = popup[2] - 16 * (1 - max(0, 1 - age * 3) ** 2) - age * 3
            if popup[3] > 0.25 or int(popup[3] * 30) % 2:
                canvas.blit(popup[0], (popup[1] - popup[0].get_width() / 2, y - popup[0].get_height() / 2))
