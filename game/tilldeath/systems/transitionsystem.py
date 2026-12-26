import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.tilldeath.assets import INK, SCREEN_HEIGHT, SCREEN_WIDTH
from game.tilldeath.sound import audio

FULL_RADIUS = 280
KEY = (255, 0, 255)


class TransitionSystem(EntitySystem):
    """An iris that opens when a scene starts, and closes before the next one loads. Also ticks the music, as every scene has one."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.radius = 0.0
        self._target = None         # Scene class to load once closed.
        self._renderer = None
        self._surface = None

    @property
    def closing(self):
        return self._target is not None

    def OnEnable(self, currentScene : Scene):
        self._surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self._surface.set_colorkey(KEY)
        self._renderer = SpriteRenderer(None, 1000, screenSpace=True)
        self._renderer.sprite = self._surface
        currentScene.CreateEntity("Transition", [0, 0], [self._renderer])

    def GoTo(self, sceneClass, center=None):
        if self._target is None:
            self._target = sceneClass
            self.center = center or (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            self.radius = min(self.radius, FULL_RADIUS)

    def Update(self, currentScene : Scene):
        dt = self.game.deltaTime
        audio.Update(dt)
        if self._target:
            self.radius -= dt * 900
            if self.radius <= 0 and self._target != "loading":
                self.radius = 0
                self.game.LoadScene(self._target)
                self._target = "loading"
        elif self.radius < FULL_RADIUS * 2:
            self.radius += dt * 760
        self._renderer.enabled = self.closing or self.radius < FULL_RADIUS * 2
        if self._renderer.enabled:
            self._surface.fill(INK)
            if self.radius > 0:
                pygame.draw.circle(self._surface, KEY, self.center, self.radius)
