import engine.engine  # First, as engine.systems.ui can only be imported after it
from engine.game import Game
from game.tinyfactory.scenes.factoryscene import TinyFactoryScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Tiny Factory in Medusa Engine"
        self.startingScene = TinyFactoryScene
        self.windowSize = (256*2,272*2)
        self.vsync = False  # targetFps limits the frame rate instead
