import pygame

from engine.ecs import EntitySystem
from game.components.canvas import CanvasRenderer
from game.core import art
from game.systems.stage import HEIGHT, WIDTH


class CurtainSystem(EntitySystem):
    """Closes a round hole of light to change scene, and opens it again in the next."""
    TIME = 0.38

    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.shown = 0.0        # 0 is closed, 1 is open
        self.centre = (WIDTH // 2, HEIGHT // 2)
        self.then = None
        self.mask = None

    def OnEnable(self, currentScene):
        self.mask = pygame.Surface((WIDTH, HEIGHT))
        self.mask.set_colorkey((255, 0, 255))
        currentScene.CreateEntity("Curtain", [0, 0], [CanvasRenderer(self.Draw, 2000)])

    @property
    def closing(self):
        return self.then is not None

    def Close(self, then, centre=None):
        if self.then is None:
            self.then = then
            if centre:
                self.centre = centre

    def Update(self, currentScene):
        if self.then:
            self.shown -= self.game.deltaTime / self.TIME
            if self.shown <= 0 and self.then is not True:
                then, self.then = self.then, True   # Only once, and stay closed
                then()
        else:
            self.shown = min(1.0, self.shown + self.game.deltaTime / self.TIME)

    def Draw(self, target, stage):
        if self.shown >= 1:
            return
        self.mask.fill(art.INK)
        radius = int(max(0, self.shown) ** 1.5 * 420)
        if radius > 1:
            pygame.draw.circle(self.mask, (255, 0, 255), self.centre, radius)
        target.blit(self.mask, (0, 0))
