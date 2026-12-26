from engine.constants import SPLASH_BUILDONLY
from engine.game import Game
from game.hushpuppies.constants import VIEW_H, VIEW_W, WINDOW_SCALE
from game.hushpuppies.scenes.titlescene import TitleScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Hush Puppies"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_BUILDONLY
        self.windowSize = (VIEW_W * WINDOW_SCALE, VIEW_H * WINDOW_SCALE)
