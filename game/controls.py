"""Keys. Each action accepts several, and reads the keyboard directly so saved binds from other games can't break it."""
import pygame

from engine.input import Input

LEFT = (pygame.K_a, pygame.K_LEFT)
RIGHT = (pygame.K_d, pygame.K_RIGHT)
UP = (pygame.K_w, pygame.K_UP)
DOWN = (pygame.K_s, pygame.K_DOWN)
USE = (pygame.K_e, pygame.K_SPACE)
THROW = (pygame.K_q, pygame.K_LCTRL)
SPRINT = (pygame.K_LSHIFT, pygame.K_RSHIFT)
PAUSE = (pygame.K_ESCAPE, pygame.K_p)
CONFIRM = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e, pygame.K_KP_ENTER)
BACK = (pygame.K_ESCAPE, pygame.K_BACKSPACE)


def Held(keys):
    return any(Input.KeyPressed(key) for key in keys)


def Pressed(keys):
    return any(Input.KeyDown(key) for key in keys)


def Direction():
    return Held(RIGHT) - Held(LEFT), Held(DOWN) - Held(UP)
