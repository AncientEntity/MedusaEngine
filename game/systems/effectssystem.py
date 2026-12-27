import math
import random

import pygame

from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.sprites import Sprite
from engine.ecs import EntitySystem
from engine.systems.renderer import RenderingSystem
from game.components.effects import FloaterComponent, MoverComponent
from game.core.gfx import W, H, TextSurface, INK
from game.core.save import Save


class EffectsSystem(EntitySystem):
    """Flying sorts, floating text, bursts of particles and screen shake."""
    def __init__(self):
        super().__init__([MoverComponent, FloaterComponent])
        self.removeOnHeadless = True
        self.scene = None
        self.shake = 0
        self.emitters = {}

    def OnEnable(self, currentScene):
        self.scene = currentScene

    def Update(self, currentScene):
        if currentScene.paused:
            return
        dt = self.game.deltaTime
        for mover in currentScene.components[MoverComponent][:]:
            mover.time += dt
            entity = mover.parentEntity
            t = min(1, max(0, mover.time / mover.duration))
            entity.GetComponent(SpriteRenderer).enabled = mover.time >= 0
            eased = 1 - (1 - t) ** 3
            entity.position = [mover.start[0] + (mover.end[0] - mover.start[0]) * eased,
                               mover.start[1] + (mover.end[1] - mover.start[1]) * eased - math.sin(t * math.pi) * mover.arc]
            if t >= 1:
                currentScene.DeleteEntity(entity)
                if mover.onDone:
                    mover.onDone()
        for floater in currentScene.components[FloaterComponent][:]:
            floater.time += dt
            renderer = floater.parentEntity.GetComponent(SpriteRenderer)
            renderer.enabled = floater.time >= 0
            if floater.time < 0:
                continue
            t = floater.time / floater.duration
            floater.parentEntity.position[1] -= floater.speed * dt * (1.6 - t)
            renderer.sprite.set_alpha(int(255 * min(1, (1 - t) * 2.5)))
            if t >= 1:
                currentScene.DeleteEntity(floater.parentEntity)

        self.shake = max(0, self.shake - dt * 14)
        amount = self.shake if Save.Get("shake") else 0
        RenderingSystem.instance.cameraPosition = [round(random.uniform(-amount, amount)), round(random.uniform(-amount, amount))]

    # -------- For other systems. Positions are pixels from the top left.

    def Shake(self, amount):
        self.shake = max(self.shake, amount)

    def _Renderer(self, surface, order):
        renderer = SpriteRenderer(None, order, screenSpace=True)
        renderer.sprite = surface
        return renderer

    def Fly(self, surface, start, end, duration=0.22, arc=24, delay=0, onDone=None, order=60):
        def Convert(p):
            return [p[0] - W / 2, p[1] - H / 2]
        self.scene.CreateEntity("Flying", Convert(start), [
            self._Renderer(surface, order), MoverComponent(Convert(start), Convert(end), duration, arc, delay, onDone)])

    def Float(self, text, x, y, color, font="small", delay=0, duration=1.2, scale=1):
        surface = TextSurface(text, color, font, scale, outline=INK)
        half = surface.get_width() / 2
        x = min(max(x, half + 2), W - half - 2)
        self.scene.CreateEntity("Floater", [x - W / 2, y - H / 2],
                                [self._Renderer(surface, 80), FloaterComponent(duration, delay=delay)])

    def Burst(self, x, y, color, amount=14, speed=60, gravity=60, life=0.7, spread=4):
        if color not in self.emitters:
            emitter = ParticleEmitterComponent()
            image = pygame.Surface((2, 2), pygame.SRCALPHA)
            image.fill(color)
            emitter.sprite = Sprite(image)
            emitter.doSpawning = False
            emitter.drawOrder = 70
            self.scene.CreateEntity("Burst", [0, 0], [emitter])
            self.emitters[color] = emitter
        emitter = self.emitters[color]
        emitter.parentEntity.position = [x - W / 2, y - H / 2]
        emitter.spawnBounds = pygame.Rect(-spread, -spread, spread, spread)
        emitter.lifeTimeRange = [life * 0.4, life]
        emitter.gravity = [0, gravity]
        for _ in range(amount):
            emitter.NewParticle()
            angle = random.uniform(0, math.tau)
            power = random.uniform(0.3, 1) * speed
            emitter._activeParticles[-1].velocity = [math.cos(angle) * power, math.sin(angle) * power]
