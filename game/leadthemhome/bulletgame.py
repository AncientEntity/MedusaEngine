import engine.engine  # First, as engine.systems.ui can only be imported after it
import pygame

from engine.constants import SPLASH_ALWAYS
from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game.leadthemhome.constants import SCREEN_SCALE, SCREEN_SIZE
from game.leadthemhome.scenes.menuscene import MenuScene


class BulletGame(Game):  # main.py starts whatever has this name
    def __init__(self):
        super().__init__()
        self.name = "Lead Them Home"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = (SCREEN_SIZE[0] * SCREEN_SCALE, SCREEN_SIZE[1] * SCREEN_SCALE)
        self.icon = pygame.image.load("game/leadthemhome/art/icon.png")
        self.scaledWindow = True  # Fullscreen needs it, see FadeSystem.ToggleFullscreen
        self.vsync = False  # targetFps limits the frame rate instead
        self.targetFps = 60

        self.inputActions["pause"] = InputAction("pause", pygame.K_ESCAPE)
        self.inputActions["bell"] = InputAction("bell", pygame.K_SPACE)
        self.inputActions["fullscreen"] = InputAction("fullscreen", pygame.K_F11)
