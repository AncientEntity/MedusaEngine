import pygame

from engine.constants import SPLASH_BUILDONLY
from engine.game import Game
from game.deckhand.constants import *
from game.deckhand.scenes.menuscene import MenuScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Deckhand"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_BUILDONLY
        self.windowSize = (VIEW_W * WINDOW_SCALE, VIEW_H * WINDOW_SCALE)
        # vsync does nothing for a plain window in pygame, and the engine only limits the frame rate when it is off.
        self.vsync = False
        self.targetFps = 60
        self.icon = pygame.image.load("game/deckhand/art/bobber.png")
