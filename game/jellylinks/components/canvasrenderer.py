import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.sprites import Sprite


class CanvasSprite(Sprite):
    """A sprite whose surface can be drawn on or swapped every frame. A normal Sprite keeps its own copy."""
    def __init__(self, surface):
        super().__init__("")
        self.sprite = surface

    # A canvas is always its own size and colour, so ignore what the UI asks for.
    def SetPixelScale(self, pixelScale):
        return self

    def SetTint(self, tint):
        return self


class CanvasRenderer(SpriteRenderer):
    def __init__(self, size, drawOrder=0, transparent=True):
        surface = pygame.Surface(size, pygame.SRCALPHA) if transparent else pygame.Surface(size).convert()
        super().__init__(CanvasSprite(surface), drawOrder, screenSpace=True)

    @property
    def surface(self) -> pygame.Surface:
        return self.sprite.sprite

    @surface.setter
    def surface(self, surface):
        self.sprite.sprite = surface
