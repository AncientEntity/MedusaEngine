import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer


class Panel(SpriteRenderer):
    """A rectangle drawn with code. PanelSystem calls draw(surface) again only when key() returns something new."""
    def __init__(self, size, draw, key=None, drawOrder=10, screenSpace=True):
        super().__init__(None, drawOrder, screenSpace)
        self.sprite = pygame.Surface(size, pygame.SRCALPHA)     # Given directly as Sprite would copy it on every change
        self.draw = draw
        self.key = key or (lambda: 0)
        self.lastKey = None
