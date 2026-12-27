from engine.ecs import Component


class WandererComponent(Component):
    """A ghost drifting past the shop."""
    def __init__(self, kind, hat, x, speed):
        super().__init__()
        self.kind, self.hat = kind, hat
        self.x = x
        self.speed = speed
        self.time = x
