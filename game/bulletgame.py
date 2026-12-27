import pygame

from engine.constants import SPLASH_ALWAYS
from engine.game import Game
from game.core.keys import Keys
from game.core.save import Save
from game.scenes.titlescene import TitleScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Out of Sorts"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.icon = pygame.image.load("game/art/icon.png")

        # The art is 640x360. SCALED enlarges it by a whole number, in the window and in fullscreen.
        self.windowSize = (640, 360)
        self.scaledWindow = True

        # Letters are only ever for typing, so the engine's WASD actions are not wanted.
        self.inputActions = {}

        Save.Load()
        self.startFullScreen = Save.Get("fullscreen")
        Keys.Install()
