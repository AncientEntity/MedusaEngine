"""Every action has a home on WASD + JKL and another on the arrow keys + ZXC."""
import pygame

from engine.datatypes.inputaction import InputAction
from engine.input import Input

SECOND = {
    "up": pygame.K_UP, "down": pygame.K_DOWN, "left": pygame.K_LEFT, "right": pygame.K_RIGHT,
    "punch": pygame.K_z, "kick": pygame.K_x, "guard": pygame.K_c, "super": pygame.K_v,
}


def Register(inputActions):
    for name, key in (("punch", pygame.K_j), ("kick", pygame.K_k), ("guard", pygame.K_l), ("super", pygame.K_SPACE)):
        inputActions[name] = InputAction(name, key)


def Down(name):
    return Input.ActionDown(name) or Input.KeyDown(SECOND[name])


def Held(name):
    return Input.ActionPressed(name) or Input.KeyPressed(SECOND[name])


def Confirm():
    return any(Input.KeyDown(k) for k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_j, pygame.K_z))


def Cancel():
    return Input.KeyDown(pygame.K_ESCAPE) or Input.KeyDown(pygame.K_BACKSPACE)


def KeyName(name):
    return pygame.key.name(Input._actions[name].activeBind).upper()
