import pygame

from engine.ecs import EntitySystem, Scene
from game import assets
from game.prefabs import ORDER_CURTAIN
from game.ui import CreateCanvas, SCREEN_WIDTH, SCREEN_HEIGHT

TIME = 0.45
FULL = 380


class TransitionSystem(EntitySystem):
    """Closes the screen down to a golf hole, changes scene, and opens up again."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.progress = 0.0         # 0 closed, 1 open
        self.next = None
        self.canvas = None

    def OnEnable(self, currentScene : Scene):
        self.canvas = CreateCanvas(currentScene, "Curtain", ORDER_CURTAIN)
        self.Draw()

    def Leave(self, scene):
        if self.next is None:
            self.next = scene

    def Busy(self):
        return self.next is not None

    def Update(self, currentScene : Scene):
        step = min(self.game.deltaTime, 1 / 30) / TIME
        if self.next:
            self.progress -= step
            if self.progress <= 0 and self.next != "done":
                target, self.next = self.next, "done"
                self.game.LoadScene(target)
        elif self.progress < 1:
            self.progress = min(self.progress + step, 1)
        else:
            self.canvas.renderer.enabled = False
            return
        self.canvas.renderer.enabled = True
        self.Draw()

    def Draw(self):
        surface = self.canvas.surface
        surface.fill((*assets.INK, 255))
        radius = int(max(self.progress, 0) ** 1.6 * FULL)
        if radius > 0:
            middle = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            pygame.draw.circle(surface, (*assets.CREAM, 255), middle, radius + 3)
            pygame.draw.circle(surface, (0, 0, 0, 0), middle, radius)
