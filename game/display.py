import pygame

from engine.systems.renderer import RenderingSystem
from engine.tools.platform import IsPlatformWeb
from game import save


def SetFullscreen(engine, fullscreen):
    """SCALED keeps the game drawing at its own size and has SDL fit that to the monitor, with the mouse to match."""
    if IsPlatformWeb():
        return
    flags = pygame.FULLSCREEN | pygame.SCALED if fullscreen else 0
    try:
        engine.display = pygame.display.set_mode(engine._game.windowSize, flags, vsync=1)
    except pygame.error:    # Not every driver can do vsync here
        engine.display = pygame.display.set_mode(engine._game.windowSize, flags)
    if RenderingSystem.instance:
        RenderingSystem.instance.InitializeScreenData()
    save.data["fullscreen"] = fullscreen
    save.Store()


def RestoreFullscreen(engine):
    """The engine always starts in a window, so go back to how the player left it."""
    if save.data["fullscreen"] and not pygame.display.get_surface().get_flags() & pygame.FULLSCREEN:
        SetFullscreen(engine, True)
