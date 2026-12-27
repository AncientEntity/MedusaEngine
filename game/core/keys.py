"""Every key press in the order it was typed.

Input only keeps the state of each key, so two letters pressed within one frame lose their order and a letter pressed
twice counts once. That drops letters for fast typists, so this looks at the events just before Input does.
"""
import pygame

from engine.input import Input

LETTER_KEYS = {getattr(pygame, f"K_{c}"): c.upper() for c in "abcdefghijklmnopqrstuvwxyz"}


class Keys:
    down = []           # Key codes pressed this frame, oldest first
    clicked = False     # Left mouse button went down this frame
    focusLost = False
    _buttonWasDown = False
    _installed = False

    @staticmethod
    def Install():
        if Keys._installed:
            return
        Keys._installed = True
        realTick = Input.InputTick

        def Tick():
            events = pygame.event.get((pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEBUTTONDOWN, pygame.WINDOWFOCUSLOST))
            Keys.down = [e.key for e in events if e.type == pygame.KEYDOWN]
            Keys.focusLost = any(e.type == pygame.WINDOWFOCUSLOST for e in events)
            buttonDown = Input.MouseButtonPressed(0)
            Keys.clicked = (buttonDown and not Keys._buttonWasDown) or \
                any(e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 for e in events)
            Keys._buttonWasDown = buttonDown
            for event in events:    # Put them back for Input
                if event.type in (pygame.KEYDOWN, pygame.KEYUP):
                    pygame.event.post(event)
            realTick()
        Input.InputTick = staticmethod(Tick)

    @staticmethod
    def Clear():
        """Stops anything later in the frame from reacting to the same press."""
        Keys.down = []
        Keys.clicked = False
