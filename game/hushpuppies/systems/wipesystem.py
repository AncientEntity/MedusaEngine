"""The cartoon iris that closes and opens between scenes."""
import pygame

from engine.ecs import EntitySystem, Scene
from game.hushpuppies import sound
from game.hushpuppies.constants import VIEW_H, VIEW_W

SECONDS = 0.45
FULL = 290
BLACK = (13, 12, 24, 255)


class WipeSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.amount = 0.0       # 0 shut, 1 open
        self.direction = 1
        self.focus = (0, 0)
        self.onShut = None
        self.wasClear = False

    def IsClosing(self):
        return self.direction < 0

    def Close(self, focus, onShut):
        if self.direction < 0:
            return
        self.direction = -1
        self.focus = focus
        self.onShut = onShut
        sound.Play("wipe", 0.4)

    def Update(self, currentScene : Scene):
        self.amount += self.direction * min(currentScene.realDelta, 0.034) / SECONDS
        canvas = currentScene.wipeCanvas
        if self.amount >= 1:
            self.amount = 1.0
            if not self.wasClear:
                currentScene.ShowCanvas("Wipe Canvas", False)
                self.wasClear = True
            return
        self.wasClear = False
        currentScene.ShowCanvas("Wipe Canvas", True)
        canvas.fill(BLACK)
        if self.amount > 0:
            radius = FULL * self.amount ** 1.6
            pygame.draw.circle(canvas, (0, 0, 0, 0), (VIEW_W / 2 + self.focus[0], VIEW_H / 2 + self.focus[1]), radius)
        elif self.direction < 0 and self.onShut:
            onShut, self.onShut = self.onShut, None
            onShut()
