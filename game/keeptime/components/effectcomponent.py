from engine.ecs import Component


class EffectComponent(Component):
    """Something short. draw(t) is given how far through it is from 0 to 1, and returns the surface to show."""
    def __init__(self, renderer, life, draw=None, rise=0.0):
        super().__init__()
        self.renderer = renderer
        self.life = life
        self.age = 0.0
        self.draw = draw
        self.rise = rise            # Pixels a second
