import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.logging import Log, LOG_WARNINGS
from engine.systems.renderer import RenderingSystem
from engine.tools.platform import IsPlatformWeb
from game.leadthemhome.assets import sheet
from game.leadthemhome.constants import INK, ORDER_CURSOR, ORDER_FADE, SCREEN_SCALE, SCREEN_SIZE
from game.leadthemhome.prefabs.uiprefabs import CreateCanvas
from game.leadthemhome.systems.clocksystem import GameClock


class FadeSystem(EntitySystem):
    """Fades between scenes, draws the pointer, and handles the fullscreen key."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.dark = 1.0
        self.pointer = "pointer"
        self._next = None
        self._speed = 2.0
        self._cover = pygame.Surface(SCREEN_SIZE)
        self._cover.fill(INK)

    def OnEnable(self, currentScene: Scene):
        pygame.mouse.set_visible(False)
        CreateCanvas(currentScene, self.DrawFade, ORDER_FADE)
        CreateCanvas(currentScene, self.DrawPointer, ORDER_CURSOR)

    @property
    def leaving(self):
        return self._next is not None

    def GoTo(self, sceneClass, speed=2.0):
        if not self._next:
            self._next = sceneClass
            self._speed = speed

    def Update(self, currentScene: Scene):
        if self._next:
            self.dark += GameClock.rawDt * self._speed
            if self.dark >= 1.15 and self.game._queuedScene is None:
                self.game.LoadScene(self._next)
        else:
            self.dark = max(0, self.dark - GameClock.rawDt * self._speed)

        if Input.ActionDown("fullscreen") and not IsPlatformWeb():
            self.ToggleFullscreen()

    def ToggleFullscreen(self):
        fullscreen = not self.game.display.get_flags() & pygame.FULLSCREEN
        size = (SCREEN_SIZE[0] * SCREEN_SCALE, SCREEN_SIZE[1] * SCREEN_SCALE)
        # SCALED keeps the size and mouse position the game sees the same, whatever the monitor is.
        # The window has to stay SCALED when windowed too, as SDL can't change a plain window to SCALED.
        try:
            self.game.display = pygame.display.set_mode(size, pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0))
        except pygame.error as error:
            Log(f"Couldn't change to fullscreen: {error}", LOG_WARNINGS)
            self.game.display = pygame.display.set_mode(size, pygame.SCALED)
        pygame.mouse.set_visible(False)

    def DrawFade(self, target):
        if self.dark > 0:
            self._cover.set_alpha(int(min(1, self.dark) * 255))
            target.blit(self._cover, (0, 0))

    def DrawPointer(self, target):
        x, y = RenderingSystem.instance.screenMousePosition
        x, y = int(x + SCREEN_SIZE[0] / 2), int(y + SCREEN_SIZE[1] / 2)
        if self.pointer == "cursor":  # The crosshair is centred, the arrow isn't
            x, y = x - 4, y - 4
        target.blit(sheet[self.pointer], (x, y))
