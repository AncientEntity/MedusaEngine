import pygame

from engine.components.rendering.renderercomponent import RendererComponent
from engine.ecs import EntitySystem
from engine.systems.renderer import RenderingSystem

VIEW_W, VIEW_H = 640, 360


class CanvasComponent(RendererComponent):
    """Draws itself with a function: draw(target, camera). camera is the world position of the view's top left corner."""
    def __init__(self, draw, drawOrder=0):
        super().__init__()
        self.draw = draw
        self.drawOrder = drawOrder


class NoirRenderingSystem(RenderingSystem):
    """The engine's renderer plus canvases, at a fixed two window pixels to one game pixel."""
    def __init__(self):
        super().__init__()
        self.targetComponents = self.targetComponents + [CanvasComponent]
        self.overrideRenderScale = 2
        self.backgroundColor = (11, 12, 22)
        self.mouse = (0, 0)  # In view pixels, from the top left

    def Update(self, currentScene):
        self.rawMousePosition = pygame.mouse.get_pos()
        self.mouse = (self.rawMousePosition[0] // 2, self.rawMousePosition[1] // 2)
        target = self._renderTarget
        camera = (round(self.cameraPosition[0]) - VIEW_W // 2, round(self.cameraPosition[1]) - VIEW_H // 2)
        for component in self._sortedDrawOrder:
            if component.enabled and isinstance(component, CanvasComponent):
                component.draw(target, camera)
        pygame.transform.scale(target, self.game.display.get_size(), self.game.display)


class GameClock:
    """Time for everything in the world. Panels, the pause menu and hit pauses stop it; menus use the engine's deltaTime."""
    def __init__(self):
        self.dt = 0.0
        self.time = 0.0
        self.stopped = False
        self.hold = 0.0
        self.scale = 1.0

    def Hit(self, seconds):
        self.hold = max(self.hold, seconds)


class ClockSystem(EntitySystem):
    def __init__(self, clock):
        super().__init__()
        self.clock = clock

    def Update(self, currentScene):
        real = min(self.game.deltaTime, 0.05)
        if self.clock.stopped:
            self.clock.dt = 0.0
        elif self.clock.hold > 0:
            self.clock.hold -= real
            self.clock.dt = 0.0
        else:
            self.clock.dt = real * self.clock.scale
            self.clock.time += self.clock.dt
