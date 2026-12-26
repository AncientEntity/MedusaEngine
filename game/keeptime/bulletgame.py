import engine.engine  # First, as engine.systems.ui can only be imported after it
import pygame

from engine.constants import SPLASH_ALWAYS
from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game.keeptime.constants import SCREEN_SIZE
from game.keeptime.scenes.menuscene import MenuScene


class BulletGame(Game):  # main.py starts whatever has this name
    def __init__(self):
        super().__init__()
        self.name = "Keep Time"
        self.startingScene = MenuScene
        self.startingSplashMode = SPLASH_ALWAYS
        self.windowSize = SCREEN_SIZE
        self.icon = pygame.image.load("game/keeptime/art/icon.png")
        self.vsync = False  # targetFps limits the frame rate instead
        self.targetFps = 60
        pygame.mixer.pre_init(44100, -16, 2, 512)  # A small buffer, so that notes land on time

        self.inputActions["accent"] = InputAction("accent", pygame.K_SPACE)
        self.inputActions["next wave"] = InputAction("next wave", pygame.K_RETURN)
        self.inputActions["fortissimo"] = InputAction("fortissimo", pygame.K_f)
        self.inputActions["upgrade"] = InputAction("upgrade", pygame.K_u)
        self.inputActions["erase"] = InputAction("erase", pygame.K_x)
        self.inputActions["pause"] = InputAction("pause", pygame.K_ESCAPE)
        self.inputActions["fullscreen"] = InputAction("fullscreen", pygame.K_F11)
