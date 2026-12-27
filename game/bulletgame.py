import pygame

from engine.constants import SPLASH_ALWAYS
from engine.game import Game
from game.scenes.menuscene import MenuScene


class BulletGame(Game):
    """& SONS: a removal firm, a house at night, and a tenant that listens."""
    def __init__(self):
        super().__init__()
        self.name = "& Sons"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (960, 640)
        self.scaledWindow = True    # So that full screen keeps the same picture
        self.icon = pygame.image.load("game/art/cap_0.png")
