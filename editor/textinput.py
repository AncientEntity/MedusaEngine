import time

import pygame

from editor import clipboard
from engine.input import Input

REPEAT_DELAY = 0.4
REPEAT_INTERVAL = 0.04
SHOWN_AFTER_CARET = 6 # Characters. The start of the text is cut off if it doesn't fit, so this keeps the caret in view.


# Makes keys trigger repeatedly while they are held.
class KeyRepeat:
    def __init__(self):
        self._nextTimes = {}

    def IsTriggered(self, key):
        if Input.KeyDown(key):
            self._nextTimes[key] = time.time() + REPEAT_DELAY
            return True
        if Input.KeyPressed(key) and time.time() >= self._nextTimes.get(key, float("inf")):
            self._nextTimes[key] = time.time() + REPEAT_INTERVAL
            return True
        return False


def IsCtrlPressed():
    return Input.KeyPressed(pygame.K_LCTRL) or Input.KeyPressed(pygame.K_RCTRL)

def IsShiftPressed():
    return Input.KeyPressed(pygame.K_LSHIFT) or Input.KeyPressed(pygame.K_RSHIFT)

def IsAltPressed():
    return Input.KeyPressed(pygame.K_LALT) or Input.KeyPressed(pygame.K_RALT)


# A line of text being typed. The initial text is selected, so typing replaces it.
class TextInput:
    def __init__(self, text=""):
        self.text = text
        self.caret = len(text)
        self.isSelected = text != "" # Either everything is selected or nothing.
        self.isUntouched = self.isSelected # Nothing was typed yet
        self._repeat = KeyRepeat()

    def Update(self):
        if IsCtrlPressed() and not IsAltPressed(): # Both are pressed for AltGr, which types characters.
            self._UpdateShortcuts()
            return

        if Input.KeyDown(pygame.K_HOME):
            self._MoveCaret(0)
        elif Input.KeyDown(pygame.K_END):
            self._MoveCaret(len(self.text))
        elif self._repeat.IsTriggered(pygame.K_LEFT):
            self._MoveCaret(0 if self.isSelected else self.caret - 1)
        elif self._repeat.IsTriggered(pygame.K_RIGHT):
            self._MoveCaret(len(self.text) if self.isSelected else self.caret + 1)

        if Input.textTyped:
            self._Insert(Input.textTyped)
        if self._repeat.IsTriggered(pygame.K_BACKSPACE):
            self._Remove(self.caret - 1)
        if self._repeat.IsTriggered(pygame.K_DELETE):
            self._Remove(self.caret)

    def _UpdateShortcuts(self):
        if Input.KeyDown(pygame.K_a):
            self.isSelected = self.text != ""
        elif Input.KeyDown(pygame.K_c) and self.text:
            clipboard.SetText(self.text)
        elif Input.KeyDown(pygame.K_x) and self.text:
            clipboard.SetText(self.text)
            self._SetText("", 0)
        elif self._repeat.IsTriggered(pygame.K_v):
            pasted = " ".join(clipboard.GetText().split("\n")).replace("\r", "")
            if pasted:
                self._Insert(pasted)

    def _MoveCaret(self, position):
        self._SetText(self.text, max(0, min(position, len(self.text))))

    def _Insert(self, text):
        if self.isSelected:
            self._SetText(text, len(text))
        else:
            self._SetText(self.text[:self.caret] + text + self.text[self.caret:], self.caret + len(text))

    def _Remove(self, index):
        if self.isSelected:
            self._SetText("", 0)
        elif 0 <= index < len(self.text):
            self._SetText(self.text[:index] + self.text[index + 1:], index)

    def _SetText(self, text, caret):
        self.text = text
        self.caret = caret
        self.isSelected = False
        self.isUntouched = False

    def GetShownText(self):
        if self.isSelected:
            return f"[{self.text}]"
        after = self.text[self.caret:]
        return self.text[:self.caret] + "|" + (after if len(after) <= SHOWN_AFTER_CARET else after[:SHOWN_AFTER_CARET] + "...")
