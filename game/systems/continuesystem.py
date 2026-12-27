import pygame

from engine.ecs import EntitySystem
from game.core.keys import Keys


class ContinueSystem(EntitySystem):
    """Calls scene.Next() on ENTER, SPACE or a click. For screens that are only read."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True

    def Update(self, currentScene):
        if currentScene.paused or currentScene.menu.menus:
            return
        if Keys.clicked or any(key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) for key in Keys.down):
            Keys.Clear()
            currentScene.Next()
