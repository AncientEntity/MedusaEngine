import pygame

from engine.constants import SPLASH_BUILDONLY
from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game.scenes.titlescene import TitleScene
from game.settings import VIEW_W, VIEW_H, PIXEL_SCALE


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Flipcrawl"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_BUILDONLY
        self.windowSize = (VIEW_W * PIXEL_SCALE, VIEW_H * PIXEL_SCALE)
        self.icon = pygame.image.load("game/art/icon.png")

        self.inputActions = {
            "flip left": InputAction("flip left", pygame.K_a, True),
            "flip right": InputAction("flip right", pygame.K_d, True),
            "nudge": InputAction("nudge", pygame.K_w, True),
        }
