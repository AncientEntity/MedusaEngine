# Text goes through the clipboard of the operating system. Entities, components and systems are only kept by the editor.
import pygame

from engine.logging import Log, LOG_WARNINGS

_fallbackText = ""


def GetText():
    try:
        return pygame.scrap.get_text()
    except pygame.error: # Empty, or it contains something that isn't text.
        return _fallbackText

def SetText(text):
    global _fallbackText
    _fallbackText = text
    try:
        pygame.scrap.put_text(text)
    except pygame.error as error:
        Log(f"Couldn't use the clipboard: {error}", LOG_WARNINGS)
