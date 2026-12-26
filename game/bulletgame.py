import pygame

from engine.constants import SPLASH_BUILDONLY
from engine.game import Game
from game.arcade.selectorscene import SelectorScene
from game.arcade.settings import SCALE, VIEW_H, VIEW_W


class BulletGame(Game):
    """The arcade. The five games are in their own folders, each with its own bulletgame.py. See game/arcade/launcher.py."""
    def __init__(self):
        super().__init__()
        self.name = "Medusa Arcade"
        self.startingScene = SelectorScene
        self.startingSplashMode = SPLASH_BUILDONLY
        self.windowSize = (VIEW_W * SCALE, VIEW_H * SCALE)
        self.vsync = False   # The engine only limits the frame rate when this is off.
        self.icon = pygame.image.load("engine/art/logo-dark.png")
