import pygame

from engine.input import Input
from engine.ecs import EntitySystem
from engine.systems.renderer import RenderingSystem
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import SCREEN


class JamRenderingSystem(RenderingSystem):
    """RenderingSystem with a fixed 640x360 view and support for CanvasRenderer."""
    def __init__(self):
        super().__init__()
        self.backgroundColor = (12, 9, 18)

    def CalculateRenderScale(self):
        self._renderScale = self.game.display.get_width() / SCREEN[0]

    def RenderSpriteRenderer(self, spriteRenderer):
        if isinstance(spriteRenderer, CanvasRenderer):
            spriteRenderer.draw(self._renderTarget, self)
        else:
            super().RenderSpriteRenderer(spriteRenderer)

    # Top left corner of the view in the world, in whole pixels like WorldToScreenPosition
    def Origin(self):
        return self.cameraPosition[0] - SCREEN[0] / 2, self.cameraPosition[1] - SCREEN[1] / 2


class PointerSystem(EntitySystem):
    """Mouse position in view pixels, and button edges, which the engine's Input doesn't have. Must run first."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.position = (0, 0)
        self.world = (0, 0)
        self.moved = False
        self.held = [False] * 3
        self.down = [False] * 3
        self.scroll = 0

    def OnEnable(self, currentScene):
        self.held = list(pygame.mouse.get_pressed()) # A click that started in the last scene isn't ours

    def Update(self, currentScene):
        raw = pygame.mouse.get_pos()
        w, h = self.game.display.get_size()
        position = (raw[0] * SCREEN[0] / w, raw[1] * SCREEN[1] / h)
        self.moved = position != self.position
        self.position = position
        origin = currentScene.rendering.Origin()
        self.world = (position[0] + origin[0], position[1] + origin[1])
        pressed = pygame.mouse.get_pressed()
        for i in range(3):
            self.down[i] = pressed[i] and not self.held[i]
            self.held[i] = pressed[i]
        self.scroll, Input.scroll = Input.scroll, 0 # The engine never clears it

    # Stops anything later in this frame from also reacting to the click
    def Consume(self):
        self.down = [False] * 3
