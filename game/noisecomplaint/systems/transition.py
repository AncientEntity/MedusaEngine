"""Scene changes hide behind closing window blinds."""
import pygame

from engine.ecs import EntitySystem, Scene
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.systems.rendering import CanvasComponent, VIEW_H, VIEW_W

SLATS = 9
DURATION = 0.32


class TransitionSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.cover = 1.0        # 1 is shut
        self.target = None

    def OnEnable(self, currentScene: Scene):
        currentScene.CreateEntity("Blinds", [0, 0], [CanvasComponent(self.Draw, 1000)])

    @property
    def busy(self):
        return self.target is not None

    def Go(self, sceneClass):
        if not self.target:
            self.target = sceneClass

    def Update(self, currentScene: Scene):
        step = min(conductor.realDelta, 0.05) / DURATION
        if self.target:
            self.cover += step
            if self.cover >= 1.25:          # One fully covered frame has been shown by now
                self.game.LoadScene(self.target)
                self.target = None
                self.cover = 1.0
                self.done = True
        elif not getattr(self, "done", False):
            self.cover = max(0.0, self.cover - step)

    def Draw(self, target):
        if self.cover <= 0:
            return
        height = VIEW_H / SLATS
        for i in range(SLATS):
            h = round(height * min(1.0, self.cover)) + (1 if self.cover >= 1 else 0)
            y = round(i * height)
            pygame.draw.rect(target, (27, 18, 38), (0, y, VIEW_W, h))
            if 0 < h < height - 1:
                pygame.draw.line(target, (74, 60, 104), (0, y + h), (VIEW_W, y + h))
