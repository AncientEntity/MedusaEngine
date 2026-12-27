from engine.constants import SPLASH_ALWAYS
from engine.game import Game
from game.jellylinks import controls
from game.jellylinks.save import save
from game.jellylinks.scenes.titlescene import TitleScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Jelly Links"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (1280, 720)
        self.scaledWindow = True
        controls.AddActions(self)
        save.Load()
        self.startFullScreen = save.settings["fullscreen"]
