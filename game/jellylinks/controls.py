import pygame

import engine.input
from engine.constants import KEYDOWN
from engine.datatypes.inputaction import InputAction
from engine.input import Input
from engine.logging import LOG_WARNINGS, Log

# Always work, whatever the player has bound
FIXED_KEYS = {
    "up": (pygame.K_UP,), "down": (pygame.K_DOWN,), "left": (pygame.K_LEFT,), "right": (pygame.K_RIGHT,),
    "confirm": (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE), "back": (pygame.K_ESCAPE, pygame.K_BACKSPACE),
    "pause": (pygame.K_ESCAPE, pygame.K_p),
}
# Name, what it's called in the menu
REBINDABLE = (("left", "Aim Left"), ("right", "Aim Right"), ("up", "Shot Up"), ("down", "Shot Down"),
              ("shoot", "Shoot"), ("power", "Use Power"), ("look", "Look Around"))
RESERVED_KEYS = (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_p)


def AddActions(game):
    for name, key in (("shoot", pygame.K_SPACE), ("power", pygame.K_x), ("look", pygame.K_c)):
        game.inputActions[name] = InputAction(name, key, False)


def Down(name):
    """True on the frame the action starts."""
    return (name in Input._actions and Input.ActionDown(name)) or any(Input.KeyDown(key) for key in FIXED_KEYS.get(name, ()))


def Pressed(name):
    return (name in Input._actions and Input.ActionPressed(name)) or any(Input.KeyPressed(key) for key in FIXED_KEYS.get(name, ()))


def KeyName(name):
    return pygame.key.name(Input._actions[name].activeBind).upper() or "?"


def NameKeys(text):
    """Swaps {shoot}, {power} and {look} in a text for the keys they're on."""
    for name in ("shoot", "power", "look"):
        text = text.replace("{" + name + "}", KeyName(name))
    return text


def FirstKeyDown():
    for key, state in Input._inputStates.items():
        if state == KEYDOWN:
            return key
    return None


def Rebind(name, key):
    """Returns False if the key can't be used. If another action has it, the two swap."""
    if key in RESERVED_KEYS:
        return False
    action = Input._actions[name]
    for other in Input._actions.values():
        if other is not action and other.activeBind == key:
            other.activeBind = action.activeBind
    action.activeBind = key
    _SaveBinds()
    return True


def ResetBinds():
    for action in Input._actions.values():
        action.activeBind = action.defaultBind
    _SaveBinds()


def _SaveBinds():
    try:
        with open(engine.input.INPUT_BIND_FILE, "w") as file:
            file.write(Input.GenerateBindOutput())
    except OSError as error:
        Log(f"Couldn't save the key binds: {error}", LOG_WARNINGS)
