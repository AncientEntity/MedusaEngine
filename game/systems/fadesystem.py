import pygame

from engine.ecs import EntitySystem
from game.components.panel import Panel
from game.core.gfx import W, H, INK

DURATION = 0.4
CELL = 40


class FadeSystem(EntitySystem):
    """Blocks of black type close over the screen before a scene change and open again after it."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.closed = 1.0
        self.next = None
        self.panel = None

    def OnEnable(self, currentScene):
        self.panel = Panel((W, H), self.Draw, lambda: round(self.closed, 3), drawOrder=1000)
        currentScene.CreateEntity("Fade", [0, 0], [self.panel])

    def GoTo(self, scene):
        if self.next is None:
            self.next = scene

    def Busy(self):
        return self.next is not None

    def Update(self, currentScene):
        step = self.game.deltaTime / DURATION
        if self.next is None:
            self.closed = max(0, self.closed - step)
        elif self.closed < 1:
            self.closed = min(1, self.closed + step)
        elif self.next != "loading":
            self.game.LoadScene(self.next)
            self.next = "loading"
        self.panel.enabled = self.closed > 0

    def Draw(self, surface):
        for row in range(H // CELL):
            for column in range(W // CELL):
                delay = (row + column) / (H // CELL + W // CELL) * 0.6
                size = min(1, max(0, (self.closed - delay) / 0.4)) * (CELL + 1)
                if size > 0:
                    pygame.draw.rect(surface, INK, (column * CELL + (CELL - size) / 2, row * CELL + (CELL - size) / 2, size + 1, size + 1))
