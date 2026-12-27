from engine.components.rendering.spriterenderer import SpriteRenderer


class CanvasRenderer(SpriteRenderer):
    """Draws with a function instead of a sprite: draw(target, stage). target is the 480x320 picture being built up."""
    def __init__(self, draw, drawOrder=0):
        super().__init__(None, drawOrder, True)
        self.draw = draw
