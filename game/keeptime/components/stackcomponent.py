from engine.ecs import Component


class StackComponent(Component):
    """Moves a stacked model about. Its entity's position is where the bottom of the model touches the page."""
    def __init__(self, renderer, angle=0.0, sway=0.0, spin=0.0):
        super().__init__()
        self.renderer = renderer
        self.stack = renderer.sprite
        self.angle = angle
        self.sway = sway            # Degrees to turn either way with the beat
        self.spin = spin            # Degrees a second
        self.kick = 0.0             # Set to 1 to twist and jump, then settle
        self.height = 0.0           # How far off the page it is
        self.phase = 0.0
