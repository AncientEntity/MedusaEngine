import pygame

from engine.ecs import EntitySystem, Scene
from game.constants import CAT_POSITION, HALF_HEIGHT, HALF_WIDTH, INK, ORDER_FADE, SCREEN_HEIGHT, SCREEN_WIDTH
from game.prefabs.stitchprefabs import ShowSurface

SECONDS = 0.55
WIDEST = 190


class FadeSystem(EntitySystem):
    """Opens each scene from a circle around the cat, and closes back to it before the next."""
    def __init__(self):
        super().__init__([])
        self._surface = None
        self._renderer = None
        self._open = 0.0
        self._after = None

    @property
    def closing(self):
        return self._after is not None

    def OnEnable(self, currentScene : Scene):
        self._surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self._renderer = ShowSurface(self._surface, ORDER_FADE, True)
        currentScene.CreateEntity("Fade", [0, 0], [self._renderer])
        self._Draw()

    def Close(self, after):
        if not self._after:
            self._after = after

    def Update(self, currentScene : Scene):
        if self._after:
            if self._open <= 0:
                after, self._after = self._after, None
                after()
                self._renderer.enabled = True
                return
            self._open = max(0.0, self._open - self.game.deltaTime / SECONDS)
        elif self._open < 1:
            self._open = min(1.0, self._open + self.game.deltaTime / SECONDS)
        self._renderer.enabled = self._open < 1
        if self._renderer.enabled:
            self._Draw()

    def _Draw(self):
        self._surface.fill(INK + (255,))
        radius = int(WIDEST * self._open ** 2)
        if radius > 0:
            center = (CAT_POSITION[0] + HALF_WIDTH, CAT_POSITION[1] + HALF_HEIGHT)
            pygame.draw.circle(self._surface, (0, 0, 0, 0), center, radius)
