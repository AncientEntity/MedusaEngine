import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Scene
from engine.systems.renderer import RenderingSystem


class PixelRenderingSystem(RenderingSystem):
    """RenderingSystem, but it scales straight into the window. The original makes a new window-sized surface every frame and then
    copies it, which costs several times as much at 1440x810. This game only draws SpriteRenderers, so only those are handled."""
    def Update(self, currentScene : Scene):
        self._renderTarget.fill(self.backgroundColor)
        self.rawMousePosition = pygame.mouse.get_pos()
        self.screenMousePosition = ((self.rawMousePosition[0] - self._screenSize[0] / 2) / self._renderScale,
                                    (self.rawMousePosition[1] - self._screenSize[1] / 2) / self._renderScale)
        self.worldMousePosition = (self.screenMousePosition[0] + self.cameraPosition[0],
                                   self.screenMousePosition[1] + self.cameraPosition[1])
        for component in self._sortedDrawOrder:
            if component.enabled and isinstance(component, SpriteRenderer):
                self.RenderSpriteRenderer(component)
        pygame.transform.scale(self._renderTarget, self._screenSize, self.game.display)
