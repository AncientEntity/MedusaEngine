from engine.constants import SPLASH_BUILDONLY
from engine.game import Game
from game.undermost.constants import WINDOW
from game.undermost.scenes.menuscene import MenuScene
from game.undermost.settings import Settings


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Undermost"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_BUILDONLY
        self.windowSize = WINDOW
        self.scaledWindow = True # Lets the settings menu switch to fullscreen.

        Settings.Load()
        self.startFullScreen = bool(Settings.values["fullscreen"])
