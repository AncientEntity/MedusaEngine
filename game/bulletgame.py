import pygame

from engine.constants import SPLASH_ALWAYS
from engine.game import Game
from game import controls
from game.save import save
from game.scenes.titlescene import TitleScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Noise Complaint"
        self.startingScene = TitleScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (960, 540)
        self.resizableWindow = True
        self.startFullScreen = save["fullscreen"]
        controls.Register(self.inputActions)
        # Small buffer: 512 samples is 12 ms, and every one of those is a millisecond late.
        pygame.mixer.pre_init(44100, -16, 2, 512)
