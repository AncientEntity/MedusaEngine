import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb
from game.keeptime.constants import ORDER_FADE, SCREEN_SIZE
from game.keeptime.prefabs.uiprefabs import CreatePicture


class FadeSystem(EntitySystem):
    """Fades between scenes, and handles the fullscreen key."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.dark = 1.0
        self._next = None
        self._cover = pygame.Surface(SCREEN_SIZE)
        self._cover.fill((24, 14, 16))

    def OnEnable(self, currentScene: Scene):
        self._renderer = CreatePicture(currentScene, self._cover, SCREEN_SIZE[0] / 2, SCREEN_SIZE[1] / 2, ORDER_FADE, "Fade")

    @property
    def leaving(self):
        return self._next is not None

    def GoTo(self, sceneClass):
        if not self._next:
            self._next = sceneClass

    def Update(self, currentScene: Scene):
        if self._next:
            self.dark += self.game.deltaTime * 2.5
            if self.dark >= 1.1 and self.game._queuedScene is None:
                self.game.LoadScene(self._next)
        else:
            self.dark = max(0, self.dark - self.game.deltaTime * 2.5)
        self._renderer.enabled = self.dark > 0
        self._cover.set_alpha(int(min(1, self.dark) * 255))

        if Input.ActionDown("fullscreen") and not IsPlatformWeb():
            self.ToggleFullscreen()

    def ToggleFullscreen(self):
        # SCALED keeps the size and mouse position the game sees the same, whatever the monitor is
        fullscreen = not self.game.display.get_flags() & pygame.FULLSCREEN
        try:
            self.game.display = pygame.display.set_mode(SCREEN_SIZE, pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0))
        except pygame.error as error:
            Log(f"Couldn't change to fullscreen: {error}", LOG_WARNINGS)
            self.game.display = pygame.display.set_mode(SCREEN_SIZE)
