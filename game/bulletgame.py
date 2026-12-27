import pygame

from engine.constants import SPLASH_ALWAYS
from engine.game import Game
from game import session
from game.scenes.menuscene import MenuScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Rough Country"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (1280, 720)
        self.scaledWindow = True            # Keeps the picture's shape in fullscreen
        self.icon = pygame.transform.scale(pygame.image.load("game/art/icons.png").subsurface((0, 0, 20, 20)), (40, 40))
        session.Load()
