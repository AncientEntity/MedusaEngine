import random

import pygame

from engine.components.rendering.renderercomponent import RendererComponent
from engine.datatypes.sprites import Sprite, GetSprite
from engine.tools.gameclock import GameClock

defaultParticle = None # Loaded in ParticleEmitterComponent.__init__() if it's None.

class Particle:
    def __init__(self):
        self.sprite = None
        self.position = [0,0]
        self.velocity = [0,0]
        self.gravity = [0,0]
        self.lifeTime = 5

#todo implement particle system :) it will still need to be added to RendererSystem's target components.
class ParticleEmitterComponent(RendererComponent):
    sceneHidden = ("particleInitializeFunction",)

    def __init__(self):
        global defaultParticle
        super().__init__()

        if(defaultParticle == None):
            defaultParticle = Sprite(pygame.image.load("engine/art/default-particle.png"))

        self.sprite : Sprite = defaultParticle.Copy()
        self.doSpawning = True
        self.particlesPerSecond = 25.0
        self.maxParticles = 100
        self.particleInitializeFunction = None #Function that runs, takes argument particle : Particle. Meant to initialize particle.
        self.prewarm = False # todo implement prewarming
        self.lifeTimeRange = [0.1, 5]
        self.gravity = [0,-35]
        self.spawnBounds = pygame.Rect(-10,-10,10,10)

        self._lastParticleSpawnTime = GameClock.Now()
        self._activeParticles = []

    def NewParticle(self):
        newParticle = Particle()
        newParticle.position = [self.parentEntity.position[0]+random.randint(self.spawnBounds.x,self.spawnBounds.w),self.parentEntity.position[1]+random.randint(self.spawnBounds.y,self.spawnBounds.h)]
        newParticle.sprite = self.sprite
        newParticle.lifeTime = random.uniform(self.lifeTimeRange[0], self.lifeTimeRange[1])
        newParticle.gravity = self.gravity
        if(self.particleInitializeFunction != None):
            self.particleInitializeFunction(newParticle)
        self._activeParticles.append(newParticle)