import pygame

from engine.datatypes.inputaction import InputAction
from engine.game import Game
from game.tilldeath.scenes.menuscene import MenuScene


class BulletGame(Game):
    def __init__(self):
        super().__init__()
        self.name = "Till Death"
        self.startingScene = MenuScene
        self.windowSize = (1440, 810)   # Exactly three times the 480x270 the game is drawn at.
        self.icon = pygame.image.load("game/tilldeath/art/icon.png")

        # The rebindable half of the controls. game/tilldeath/controls.py adds fixed alternatives, such as the arrow keys.
        self.inputActions["jump"] = InputAction("jump", pygame.K_SPACE)
        self.inputActions["act"] = InputAction("act", pygame.K_x)
        self.inputActions["swap"] = InputAction("swap", pygame.K_c)
        self.inputActions["rest"] = InputAction("rest", pygame.K_r)
