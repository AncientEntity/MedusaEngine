import pygame

from engine.constants import SPLASH_ALWAYS
from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game import save
from game.constants import RENDER_SCALE, SCREEN_HEIGHT, SCREEN_WIDTH
from game.scenes.menuscene import MenuScene


class BulletGame(Game):
    """Saves Nine. (main.py expects this class and file name.)"""
    def __init__(self):
        super().__init__()
        self.name = "Saves Nine"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (SCREEN_WIDTH * RENDER_SCALE, SCREEN_HEIGHT * RENDER_SCALE)
        self.icon = pygame.image.load("game/art/savesnine/appicon.png")

        self.inputActions["dash"] = InputAction("dash", pygame.K_SPACE)
        self.inputActions["pause"] = InputAction("pause", pygame.K_ESCAPE)
        save.Load()
