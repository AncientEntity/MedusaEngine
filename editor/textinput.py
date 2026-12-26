import time

import pygame

from engine.input import Input

REPEAT_DELAY = 0.4
REPEAT_INTERVAL = 0.04


# A line of text being typed. The initial text is selected, so typing replaces it.
class TextInput:
    def __init__(self, text=""):
        self.text = text
        self.isSelected = text != ""
        self._nextBackspaceTime = 0

    def Update(self):
        if Input.KeyDown(pygame.K_END) or Input.KeyDown(pygame.K_RIGHT) or Input.KeyDown(pygame.K_LEFT):
            self.isSelected = False # Continue after the existing text instead of replacing it.
        if Input.textTyped:
            self.text = Input.textTyped if self.isSelected else self.text + Input.textTyped
            self.isSelected = False
        if self._IsBackspaceTriggered():
            self.text = "" if self.isSelected else self.text[:-1]
            self.isSelected = False

    def _IsBackspaceTriggered(self):
        if Input.KeyDown(pygame.K_BACKSPACE):
            self._nextBackspaceTime = time.time() + REPEAT_DELAY
            return True
        if Input.KeyPressed(pygame.K_BACKSPACE) and time.time() >= self._nextBackspaceTime:
            self._nextBackspaceTime = time.time() + REPEAT_INTERVAL
            return True
        return False

    def GetShownText(self):
        return f"[{self.text}]" if self.isSelected else self.text + "|"
