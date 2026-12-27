import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.jellylinks import ui
from game.jellylinks.components.canvasrenderer import CanvasRenderer
from game.jellylinks.sound import Music

FADE_TIME = 0.4
FULL_RADIUS = 380


class TransitionSystem(EntitySystem):
    """Closes a circle over the screen before changing scene, and opens it again afterwards."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.canvas = None
        self.progress = 0.0     # 0 is closed, 1 is open
        self.nextScene = None

    def OnEnable(self, currentScene: Scene):
        self.canvas = CanvasRenderer(ui.SCREEN_SIZE, 5000)
        currentScene.CreateEntity("Transition", [0, 0], [self.canvas])
        self._Draw()

    def GoTo(self, sceneClass):
        """Returns False if the scene is already changing."""
        if self.nextScene:
            return False
        self.nextScene = sceneClass
        return True

    def IsBusy(self):
        return self.nextScene is not None

    def Update(self, currentScene: Scene):
        Music.Tick(self.game.deltaTime)
        if self.nextScene:
            if self.progress <= 0:
                if self.game._queuedScene is None:
                    self.game.LoadScene(self.nextScene)
                return
            self.progress = max(0.0, self.progress - self.game.deltaTime / FADE_TIME)
            self._Draw()
        elif self.progress < 1:
            # The first frame of a scene is slow to load, so don't skip ahead
            self.progress = min(1.0, self.progress + min(self.game.deltaTime, 1 / 30) / FADE_TIME)
            self._Draw()

    def _Draw(self):
        self.canvas.enabled = self.progress < 1
        if self.canvas.enabled:
            self.canvas.surface.fill(ui.INK)
            radius = int(FULL_RADIUS * (1 - math.cos(self.progress * math.pi)) / 2)
            if radius > 0:
                pygame.draw.circle(self.canvas.surface, (0, 0, 0, 0), (ui.SCREEN_SIZE[0] // 2, ui.SCREEN_SIZE[1] // 2), radius)
