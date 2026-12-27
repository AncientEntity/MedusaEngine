import pygame

from engine.systems.renderer import RenderingSystem
from game.components.canvas import CanvasRenderer
from game.core.session import session

WIDTH, HEIGHT = 480, 320


class StageSystem(RenderingSystem):
    """The engine's renderer, plus canvases that draw themselves, sorting by drawOrder every frame, and camera shake."""
    def __init__(self):
        super().__init__()
        self.backgroundColor = (14, 11, 22)
        self.overrideRenderScale = 2
        self.shake = 0.0

    def Shake(self, amount):
        if session.settings["shake"]:
            self.shake = max(self.shake, amount)

    def Update(self, currentScene):
        # People and furniture change their drawOrder as they move down the room, to stand in front of what is behind them
        self._sortedDrawOrder.sort(key=lambda component: component.drawOrder)
        self.shake = max(0.0, self.shake - self.game.deltaTime * 14)
        strength = min(6, self.shake)
        beat = pygame.time.get_ticks()
        self.cameraPosition = [round(strength * (1 if beat // 35 % 2 else -1)), round(strength * (0.6 if beat // 50 % 2 else -0.6))]
        super().Update(currentScene)

    def RenderSpriteRenderer(self, spriteRenderer):
        if isinstance(spriteRenderer, CanvasRenderer):
            spriteRenderer.draw(self._renderTarget, self)
        else:
            super().RenderSpriteRenderer(spriteRenderer)
