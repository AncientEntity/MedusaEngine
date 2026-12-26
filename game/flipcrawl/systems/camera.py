"""The engine's renderer, plus screen shake and the pan between rooms."""
import pygame

from engine.ecs import Scene
from engine.systems.renderer import RenderingSystem
from game.flipcrawl.settings import *


class CameraSystem(RenderingSystem):
    def __init__(self):
        super().__init__()
        self.backgroundColor = Pal.BLACK
        self.panY = 0.0             # How far below the table the view is
        self.homeX = TABLE_W / 2

    def CalculateRenderScale(self):
        self._renderScale = self.game.display.get_width() / VIEW_W

    def CaptureTable(self):
        """What the table looked like last frame, for the old room to slide away."""
        left = int(VIEW_W / 2 - TABLE_W / 2)
        return self._renderTarget.subsurface((left, 0, TABLE_W, TABLE_H)).copy()

    def Update(self, currentScene : Scene):
        fx = getattr(currentScene, "fx", None)
        shake = fx.shakeOffset if fx else (0, 0)
        self.cameraPosition = [self.homeX + round(shake[0]), TABLE_H / 2 + round(self.panY + shake[1])]
        super().Update(currentScene)


def MousePosition():
    """In 400x320 view pixels, from the top left."""
    x, y = pygame.mouse.get_pos()
    scale = pygame.display.get_surface().get_width() / VIEW_W
    return int(x / scale), int(y / scale)
