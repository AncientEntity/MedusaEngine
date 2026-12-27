"""Swaps the running engine from one game to another.

Every game is a normal Medusa game with its own window size, inputs, audio channels and module level caches. So nothing
leaks between them, a game's modules are thrown away when it closes and imported again the next time it's opened."""
import gc
import random
import sys

import pygame

import engine.input
from engine.ecs import Scene
from engine.input import Input
from engine.tools.platform import IsHeadless, IsPlatformWeb
from game.arcade.catalog import CATALOG

ARCADE = "arcade"


class Launcher:
    current = ARCADE     # Key of the game that's running
    _target = ARCADE


class SwitchScene(Scene):
    """Shown for one frame. By the time it starts, the old game's last scene has been disabled."""
    def __init__(self):
        super().__init__()
        self.name = "Switching game"

    def Init(self):
        super().Init()
        _Switch(self.game, Launcher._target)


def OpenGame(gameEngine, key):
    Launcher._target = key
    gameEngine.LoadScene(SwitchScene)


def OpenArcade(gameEngine):
    """What every game's quit button does."""
    OpenGame(gameEngine, ARCADE)


def _Switch(gameEngine, key):
    if pygame.mixer.get_init():
        pygame.mixer.stop()
        pygame.mixer.set_reserved(0)
        pygame.mixer.music.stop()     # Not one of the channels
        pygame.mixer.music.unload()
    if Launcher.current != ARCADE:
        _Forget(Launcher.current)
    Launcher.current = key

    if key == ARCADE:
        from game.bulletgame import BulletGame
        newGame = BulletGame()
    else:
        newGame = next(entry for entry in CATALOG if entry.key == key).load()()

    # The parts of Engine.__init__ and Engine.Init that depend on the game.
    wasScaled = gameEngine._game.scaledWindow
    gameEngine._game = newGame
    gameEngine.gameName = newGame.name
    gameEngine.fps_clock = pygame.time.Clock() if gameEngine.headless or not newGame.vsync else None
    _SwitchInputs(key, newGame)
    if not IsHeadless():
        oldSize = gameEngine.display.get_size()
        wasScaled = wasScaled or bool(gameEngine.display.get_flags() & (pygame.SCALED | pygame.FULLSCREEN))
        if wasScaled != newGame.scaledWindow and not IsPlatformWeb():
            # SDL can't turn a plain window into a scaled one, so start again with a new window.
            pygame.display.quit()
            pygame.display.init()
        gameEngine.CreateDisplay()
        pygame.mouse.set_visible(True)     # Some games hide it to draw their own.
        if gameEngine.display.get_size() != oldSize:
            _CenterWindow()
        ShowLoading(gameEngine.display)
    gameEngine.LoadScene(newGame.startingScene)


def ShowLoading(display):
    """Stays up while the next scene loads, which takes a few seconds in a browser."""
    display.fill((16, 12, 28))
    text = pygame.font.Font("game/arcade/art/arcade.ttf", 30).render("Loading", False, (150, 132, 184))
    display.blit(text, text.get_rect(center=display.get_rect().center))


def _SwitchInputs(key, newGame):
    Input._inputStates.clear()       # Whatever was pressed to get here belongs to the last game.
    Input._actionList.clear()
    Input.onWindowResized.clear()    # Renderers of scenes that are gone
    Input.scroll = 0
    # Saved binds are looked up by action name, and different games can use the same name.
    engine.input.INPUT_BIND_FILE = "config/binds.cfg" if key == ARCADE else f"config/{key}_binds.cfg"
    Input.Init(newGame.inputActions)


def _CenterWindow():
    if not hasattr(pygame.display, "set_window_position") or IsPlatformWeb():
        return
    screen, window = pygame.display.get_desktop_sizes()[0], pygame.display.get_surface().get_size()
    pygame.display.set_window_position((max(0, (screen[0] - window[0]) // 2), max(30, (screen[1] - window[1]) // 2)))


def _Forget(key):
    package = f"game.{key}"
    for name in [name for name in sys.modules if name == package or name.startswith(package + ".")]:
        del sys.modules[name]
    gc.collect()
    random.seed()
