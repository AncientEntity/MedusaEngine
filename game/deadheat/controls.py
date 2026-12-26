"""One place for keyboard and mouse questions, so menus and driving agree on them."""
import pygame

from engine.input import Input


class Controls:
    _mouseWas = False
    clicked = False

    @staticmethod
    def Tick():
        """Once per frame. Finds the frame the left button went down."""
        down = bool(pygame.mouse.get_pressed()[0])
        Controls.clicked = down and not Controls._mouseWas
        Controls._mouseWas = down

    @staticmethod
    def Throttle():
        up = Input.ActionPressed("up") or Input.KeyPressed(pygame.K_UP)
        down = Input.ActionPressed("down") or Input.KeyPressed(pygame.K_DOWN)
        return (1 if up else 0) - (1 if down else 0)

    @staticmethod
    def Steer():
        left = Input.ActionPressed("left") or Input.KeyPressed(pygame.K_LEFT)
        right = Input.ActionPressed("right") or Input.KeyPressed(pygame.K_RIGHT)
        return (1 if right else 0) - (1 if left else 0)

    @staticmethod
    def Drift():
        return Input.ActionPressed("drift")

    @staticmethod
    def Boost():
        return Input.ActionPressed("boost") or Input.KeyPressed(pygame.K_RSHIFT)

    @staticmethod
    def Notebook():
        return Input.ActionDown("notebook")

    @staticmethod
    def Back():
        return Input.KeyDown(pygame.K_ESCAPE)

    @staticmethod
    def Confirm():
        return Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_KP_ENTER) or Input.KeyDown(pygame.K_SPACE)

    @staticmethod
    def Enter():
        return Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_KP_ENTER)

    @staticmethod
    def MoveX():
        return ((1 if Input.ActionDown("right") or Input.KeyDown(pygame.K_RIGHT) else 0)
                - (1 if Input.ActionDown("left") or Input.KeyDown(pygame.K_LEFT) else 0))

    @staticmethod
    def MoveY():
        return ((1 if Input.ActionDown("down") or Input.KeyDown(pygame.K_DOWN) else 0)
                - (1 if Input.ActionDown("up") or Input.KeyDown(pygame.K_UP) else 0))

    @staticmethod
    def Number():
        """0 to 4 for the keys 1 to 5, or None."""
        for i in range(5):
            if Input.KeyDown(pygame.K_1 + i) or Input.KeyDown(pygame.K_KP_1 + i):
                return i
        return None
