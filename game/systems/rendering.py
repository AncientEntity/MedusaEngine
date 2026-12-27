"""The engine's renderer, at a fixed 480x270 with letterboxing, plus a component that draws itself."""
import pygame

from engine.components.rendering.renderercomponent import RendererComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Scene
from engine.systems.renderer import RenderingSystem

VIEW_W, VIEW_H = 480, 270


class CanvasComponent(RendererComponent):
    """draw(surface) is called in drawOrder with the 480x270 target. (0, 0) is the top left."""
    def __init__(self, draw, drawOrder=0):
        super().__init__()
        self.draw = draw
        self.drawOrder = drawOrder


class CanvasRenderingSystem(RenderingSystem):
    def __init__(self, background=(27, 18, 38)):
        super().__init__()
        self.targetComponents.append(CanvasComponent)
        self.backgroundColor = background
        self.destination = pygame.Rect(0, 0, 1, 1)
        self.mouse = (0, 0)             # In view pixels

    def InitializeScreenData(self):
        # The engine sizes the target from the window. Pixel art wants the opposite: one size, scaled to fit.
        width, height = self.game.display.get_size()
        self._renderScale = min(width / VIEW_W, height / VIEW_H)
        self._screenSize = [width, height]
        self._scaledScreenSize = [VIEW_W, VIEW_H]
        self._scaledHalfSize = [VIEW_W / 2, VIEW_H / 2]
        self._renderTarget = pygame.Surface((VIEW_W, VIEW_H)).convert(self.game.display)
        self.destination = pygame.Rect(0, 0, round(VIEW_W * self._renderScale), round(VIEW_H * self._renderScale))
        self.destination.center = (width // 2, height // 2)
        self.game.display.fill((0, 0, 0))
        for func in self.onScreenUpdated:
            func()

    def Update(self, currentScene: Scene):
        display = pygame.display.get_surface()
        self.game.display = display         # Resizing can replace it
        if tuple(self._screenSize) != display.get_size():
            self.InitializeScreenData()
        raw = pygame.mouse.get_pos()
        self.rawMousePosition = raw
        self.mouse = ((raw[0] - self.destination.x) / self._renderScale, (raw[1] - self.destination.y) / self._renderScale)
        self.screenMousePosition = (self.mouse[0] - VIEW_W / 2, self.mouse[1] - VIEW_H / 2)
        self.worldMousePosition = (self.screenMousePosition[0] + self.cameraPosition[0], self.screenMousePosition[1] + self.cameraPosition[1])

        self._renderTarget.fill(self.backgroundColor)
        for component in self._sortedDrawOrder:
            if not component.enabled:
                continue
            if isinstance(component, CanvasComponent):
                component.draw(self._renderTarget)
            elif isinstance(component, SpriteRenderer):
                self.RenderSpriteRenderer(component)
        pygame.transform.scale(self._renderTarget, self.destination.size, display.subsurface(self.destination))


def ToView(position):
    """World position (0, 0 in the middle) to a pixel in the view."""
    camera = RenderingSystem.instance.cameraPosition
    return position[0] - camera[0] + VIEW_W / 2, position[1] - camera[1] + VIEW_H / 2


def SetFullscreen(engine, enabled):
    game = engine._game
    flags = pygame.FULLSCREEN if enabled else pygame.RESIZABLE
    engine.display = pygame.display.set_mode((0, 0) if enabled else game.windowSize, flags, vsync=1 if game.vsync else 0)
    RenderingSystem.instance.InitializeScreenData()
