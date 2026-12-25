from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.systems.renderer import RenderingSystem


class _CanvasHook:
    """Looks like a Sprite to RenderingSystem, but draws when asked for its surface and hands back nothing to blit."""
    def __init__(self, draw):
        self._draw = draw

    def GetSprite(self):
        self._draw(RenderingSystem.instance._renderTarget)
        return None

    def SetPixelScale(self, pixelScale):
        """UISystem stretches the sprites next to a rect. There's nothing here to stretch."""


class CanvasRenderer(SpriteRenderer):
    """Calls draw(surface) at its place in the draw order. For things that aren't sprites: water, light, particles."""
    def __init__(self, draw, drawOrder):
        super().__init__(None, drawOrder, True)
        self.sprite = _CanvasHook(draw)
