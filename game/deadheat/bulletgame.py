import pygame

from engine.constants import SPLASH_BUILDONLY
from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game.deadheat.save import Save
from game.deadheat.scenes.menuscene import MenuScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Dead Heat"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_BUILDONLY
        self.windowSize = (1280, 720)
        self.icon = pygame.image.load("game/deadheat/art/icon.png")
        self.inputActions["drift"] = InputAction("drift", pygame.K_SPACE, True)
        self.inputActions["boost"] = InputAction("boost", pygame.K_LSHIFT, True)
        self.inputActions["notebook"] = InputAction("notebook", pygame.K_TAB, True)
        Save.Load()
