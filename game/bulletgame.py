from engine.constants import SPLASH_ALWAYS
from engine.game import Game


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Bullet Game"
        self.startingScene = "game/scenes/tiledtest.scene"
        self.startingSplashMode = SPLASH_ALWAYS