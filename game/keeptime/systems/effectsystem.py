import math
import random

import pygame

from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.keeptime.components.effectcomponent import EffectComponent
from game.keeptime.constants import CELL, FromTopLeft, GRID_LEFT, GRID_WIDTH, INK, ORDER_EFFECTS, ORDER_GROUND, SCREEN_SIZE
from game.keeptime.prefabs.uiprefabs import GetFont


class EffectSystem(EntitySystem):
    """Everything that flies about: strings, rings, droplets, words, shaking, and the paint left on the page."""
    def __init__(self):
        super().__init__([EffectComponent])
        self._scene = None
        self._emitters = {}
        self._splats = []
        self._shake = 0.0

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._splats = [pygame.image.load(f"game/keeptime/art/splat{i}.png").convert_alpha() for i in range(4)]

    def Update(self, currentScene: Scene):
        if currentScene.stage.paused:
            return
        for effect in currentScene.components[EffectComponent][:]:
            effect.age += self.game.deltaTime
            if effect.age >= effect.life:
                currentScene.Remove(effect.parentEntity)
                continue
            if effect.draw:
                effect.renderer.sprite = effect.draw(effect.age / effect.life)
            effect.parentEntity.position[1] -= effect.rise * self.game.deltaTime

        self._shake = max(0, self._shake - self.game.deltaTime * 30)
        RenderingSystem.instance.cameraPosition = [random.uniform(-1, 1) * self._shake, random.uniform(-1, 1) * self._shake]

    def Shake(self, amount):
        self._shake = min(16, max(self._shake, amount))

    def Add(self, position, life, draw, order=ORDER_EFFECTS, rise=0.0):
        renderer = SpriteRenderer(None, order)
        renderer.sprite = draw(0)
        self._scene.CreateEntity("Effect", list(position), [renderer, EffectComponent(renderer, life, draw, rise)])

    def String(self, start, end, color, accent=False):
        """A plucked string, from a harp to what it hit."""
        if end is None:
            return
        start, end = (start[0], start[1] - 22), (end[0], end[1] - 14)
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = max(1, math.hypot(dx, dy))
        pad = 16
        size = (int(abs(dx)) + pad * 2, int(abs(dy)) + pad * 2)
        origin = (pad + max(0, -dx), pad + max(0, -dy))
        count = max(4, int(length / 7))

        def Draw(t):
            surface = pygame.Surface(size, pygame.SRCALPHA)
            wave = (1 - t) * (13 if accent else 8) * math.cos(t * 26)
            points = []
            for i in range(count + 1):
                along = i / count
                out = math.sin(along * math.pi * 2) * wave
                points.append((origin[0] + dx * along - dy / length * out, origin[1] + dy * along + dx / length * out))
            alpha = int(255 * (1 - t))
            pygame.draw.lines(surface, INK + (alpha,), False, points, 7 if accent else 5)
            pygame.draw.lines(surface, color + (alpha,), False, points, 4 if accent else 2)
            return surface
        self.Add(((start[0] + end[0]) / 2, (start[1] + end[1]) / 2), 0.28, Draw)

    def Ring(self, position, radius, color, soft=False, accent=False):
        size = int(radius * 2) + 8

        def Draw(t):
            surface = pygame.Surface((size, size), pygame.SRCALPHA)
            eased = 1 - (1 - t) ** 3
            middle = (size // 2, size // 2)
            fade = 1 - t
            pygame.draw.circle(surface, color + (int((40 if soft else 80) * fade),), middle, int(radius * eased))
            if soft:
                for back in (0, 0.2, 0.4):
                    if eased > back:
                        pygame.draw.circle(surface, color + (int(220 * fade),), middle, int(radius * (eased - back)) + 2, 3)
            else:
                pygame.draw.circle(surface, color + (int(255 * fade),), middle, int(radius * eased) + 2,
                                   max(1, int((14 if accent else 9) * fade)))
            return surface
        self.Add(position, 0.5 if soft else 0.32, Draw, ORDER_GROUND + 5)

    def Blast(self, position, color, accent=False):
        """A horn's note, going both ways along its line."""
        middle = position[0] - FromTopLeft(GRID_LEFT, 0)[0]
        width = GRID_WIDTH + CELL

        def Draw(t):
            surface = pygame.Surface((width, CELL), pygame.SRCALPHA)
            reach = width * min(1, t * 2.2)
            fade = int(230 * (1 - t))
            for line in (-1, 0, 1):
                points = []
                for x in range(int(max(0, middle - reach)), int(min(width, middle + reach)) + 1, 8):
                    away = abs(x - middle)
                    points.append((x, CELL / 2 + line * 9 + math.sin(away * 0.06 - t * 22 + line) *
                                   (13 if accent else 8) * (1 - t * 0.6)))
                if len(points) > 1:
                    pygame.draw.lines(surface, color + (fade,), False, points, 5 if line == 0 else 3)
            return surface
        self.Add((FromTopLeft(GRID_LEFT + width / 2, 0)[0], position[1] - 10), 0.4, Draw, ORDER_EFFECTS - 5)

    def Burst(self, position, color, count):
        """Droplets of ink. Each colour has an emitter, which only makes them when told to."""
        if color not in self._emitters:
            emitter = ParticleEmitterComponent()
            emitter.doSpawning = False
            emitter.gravity = [0, 420]
            emitter.lifeTimeRange = [0.2, 0.55]
            emitter.spawnBounds = pygame.Rect(0, 0, 0, 0)
            emitter.drawOrder = ORDER_EFFECTS + 5
            drops = []
            for size in (4, 6, 8):
                drop = pygame.Surface((size, size), pygame.SRCALPHA)
                drop.fill(INK)
                drop.fill(color, (1, 1, size - 2, size - 2))
                drops.append(drop)

            def Start(particle, emitter=emitter, drops=drops):
                angle, speed = random.uniform(0, math.tau), random.uniform(30, 190)
                particle.position = list(emitter.burstPosition)
                particle.velocity = [math.cos(angle) * speed, math.sin(angle) * speed - 90]
                particle.sprite = random.choice(drops)
            emitter.particleInitializeFunction = Start
            self._scene.CreateEntity("Droplets", [0, 0], [emitter])
            self._emitters[color] = emitter
        emitter = self._emitters[color]
        emitter.burstPosition = (position[0], position[1] - 18)
        if len(emitter._activeParticles) < 160:
            for _ in range(count):
                emitter.NewParticle()

    def Splat(self, position, color, size):
        """Paints the page itself, so it stays there for the rest of the level."""
        blot = pygame.transform.rotozoom(random.choice(self._splats), random.uniform(0, 360), size * random.uniform(0.8, 1.1))
        blot.fill(color + (72,), special_flags=pygame.BLEND_RGBA_MULT)
        self._scene.page.blit(blot, (position[0] + SCREEN_SIZE[0] / 2 - blot.get_width() / 2,
                                     position[1] + SCREEN_SIZE[1] / 2 - blot.get_height() / 2))

    def Words(self, position, text, color, size=20):
        font = GetFont(size, True)
        front, back = font.render(text, True, color), font.render(text, True, INK)
        surface = pygame.Surface((front.get_width() + 4, front.get_height() + 4), pygame.SRCALPHA)
        for offset in ((0, 2), (4, 2), (2, 0), (2, 4), (3, 4)):
            surface.blit(back, offset)
        surface.blit(front, (2, 2))

        def Draw(t):
            surface.set_alpha(int(255 * min(1, (1 - t) * 2.5)))
            return surface
        self.Add(position, 0.9, Draw, ORDER_EFFECTS + 10, 46)
