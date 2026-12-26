import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.leadthemhome.constants import FOAM, HALF_HEIGHT, HALF_WIDTH, ORDER_GLOW, ORDER_PARTICLES, SQUASH
from game.leadthemhome.datatypes.pixelfont import RenderText
from game.leadthemhome.prefabs.uiprefabs import CreateCanvas
from game.leadthemhome.systems.clocksystem import GameClock


class _Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "maxLife", "colors", "size", "gravity", "drag")


class EffectsSystem(EntitySystem):
    """Everything that only exists to look good: particles, rings, floating text and screen shake.

    Particles are drawn as plain rectangles rather than through ParticleEmitterComponent, as they need to outlive the
    entity they came from and to stop when the game is paused.
    """
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self._lit = []      # Only visible in the light
        self._glowing = []  # Visible in the dark
        self._rings = []
        self._labels = []
        self._shake = 0.0

    def OnEnable(self, currentScene: Scene):
        CreateCanvas(currentScene, lambda target: self.DrawParticles(target, self._lit), ORDER_PARTICLES)
        CreateCanvas(currentScene, self.DrawGlowing, ORDER_GLOW + 2)

    # ---------------------------------------- Making things happen
    def Particle(self, position, velocity, life, colors, size=1, gravity=0.0, drag=1.5, glowing=False):
        particles = self._glowing if glowing else self._lit
        if len(particles) > 260:
            particles.pop(0)
        p = _Particle()
        p.x, p.y = position
        p.vx, p.vy = velocity
        p.life = p.maxLife = life
        p.colors, p.size, p.gravity, p.drag = colors, size, gravity, drag
        particles.append(p)

    def Burst(self, position, count, colors, speed, life=0.7, gravity=0.0, glowing=True, size=2, upwards=0.0):
        for i in range(count):
            angle, force = random.uniform(0, math.tau), random.uniform(0.2, 1) * speed
            self.Particle((position[0] + random.uniform(-2, 2), position[1] + random.uniform(-2, 2)),
                          (math.cos(angle) * force, math.sin(angle) * force * SQUASH - upwards * random.random()),
                          life * random.uniform(0.5, 1.2), colors, random.randint(1, size), gravity, 2.0, glowing)

    def Splash(self, position, count=14, force=30):
        self.Burst(position, count, ((242, 234, 208), FOAM, (63, 107, 125)), force, 0.7, 90, False, 2, force * 1.3)
        self.Ring(position, 3, 16, FOAM, 0.7, False)

    def Ring(self, position, start, end, color, life=0.6, glowing=True):
        self._rings.append([position[0], position[1], start, end, color, life, life, glowing])

    def Label(self, position, text, color, size=8, life=1.3):
        self._labels.append([position[0], position[1], text, color, size, life, life])

    def Shake(self, amount):
        self._shake = min(7, max(self._shake, amount))

    # ---------------------------------------- Running
    def Update(self, currentScene: Scene):
        dt = GameClock.dt
        for particles in (self._lit, self._glowing):
            for p in particles:
                p.life -= dt
                slow = max(0, 1 - p.drag * dt)
                p.vx *= slow
                p.vy = p.vy * slow + p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
            particles[:] = [p for p in particles if p.life > 0]
        for effects in (self._rings, self._labels):
            for effect in effects:
                effect[5] -= dt
            effects[:] = [effect for effect in effects if effect[5] > 0]

        self._shake = max(0, self._shake - GameClock.rawDt * 9)
        shake = 0 if GameClock.paused else self._shake
        camera = currentScene.cameraHome
        RenderingSystem.instance.cameraPosition = [camera[0] + round(random.uniform(-shake, shake)),
                                                   camera[1] + round(random.uniform(-shake, shake))]

    # ---------------------------------------- Drawing
    @staticmethod
    def _Offset():
        camera = RenderingSystem.instance.cameraPosition
        return HALF_WIDTH - camera[0], HALF_HEIGHT - camera[1]

    def DrawParticles(self, target, particles):
        ox, oy = self._Offset()
        for p in particles:
            color = p.colors[min(len(p.colors) - 1, int((1 - p.life / p.maxLife) * len(p.colors)))]
            target.fill(color, (p.x + ox, p.y + oy, p.size, p.size))
        for x, y, start, end, color, life, maxLife, glowing in self._rings:
            if glowing == (particles is self._glowing):
                t = 1 - (life / maxLife) ** 2
                radius = start + (end - start) * t
                fade = life / maxLife
                rect = pygame.Rect(0, 0, radius * 2, radius * 2 * SQUASH)
                rect.center = (x + ox, y + oy)
                pygame.draw.ellipse(target, tuple(int(c * fade + 30 * (1 - fade)) for c in color), rect, 1)

    def DrawGlowing(self, target):
        self.DrawParticles(target, self._glowing)
        ox, oy = self._Offset()
        for x, y, text, color, size, life, maxLife in self._labels:
            if life < 0.35 and int(life * 20) % 2:
                continue  # Blinks out
            label = RenderText(text, color, size)
            rise = 14 * (1 - (life / maxLife) ** 3)
            left = max(2, min(target.get_width() - label.get_width() - 2, x + ox - label.get_width() / 2))
            target.blit(label, (left, max(14, y + oy - 10 - rise)))
