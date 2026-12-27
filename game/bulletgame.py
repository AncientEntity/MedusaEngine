import pygame

from engine.constants import SPLASH_ALWAYS
from engine.game import Game
from engine.scenes import splashscene
from game import controls
from game.scenes.titlescene import TitleScene
from game.windowmode import SplashScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Noise Complaint"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (960, 540)
        self.resizableWindow = True
        # startFullScreen stays False: the engine would switch the monitor to 960x540. See game/windowmode.py.
        splashscene.engineSplashScreenScene = SplashScene
        controls.Register(self.inputActions)
        # Small buffer: 512 samples is 12 ms, and every one of those is a millisecond late.
        pygame.mixer.pre_init(44100, -16, 2, 512)
