import pygame

from engine.constants import SPLASH_BUILDONLY
from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game.flipcrawl.scenes.titlescene import TitleScene
from game.flipcrawl.settings import VIEW_W, VIEW_H, PIXEL_SCALE


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Flipcrawl"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_BUILDONLY
        scale = PIXEL_SCALE
        pygame.display.init()
        if pygame.display.get_driver() != "dummy" and pygame.display.get_desktop_sizes()[0][1] < VIEW_H * scale + 60:
            scale = 2       # Small or scaled-up desktops
        self.windowSize = (VIEW_W * scale, VIEW_H * scale)
        self.icon = pygame.image.load("game/flipcrawl/art/icon.png")

        self.inputActions = {
            "flip left": InputAction("flip left", pygame.K_a, True),
            "flip right": InputAction("flip right", pygame.K_d, True),
            "nudge": InputAction("nudge", pygame.K_w, True),
        }
