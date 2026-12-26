from engine.ecs import Component
from game.keeptime.rests import RESTS


class RestComponent(Component):
    """An enemy."""
    def __init__(self, kind, path, healthScale=1.0):
        super().__init__()
        self.kind = kind
        self.info = RESTS[kind]
        self.maxHealth = self.info.health * healthScale
        self.health = self.maxHealth
        self.path = path
        self.index = 0              # Which cell of the path it's on
        self.timer = 0              # Steps since its last hop
        self.sinceHop = 99.0        # The same, but smooth
        self.held = 0               # Steps that it can't move for
        self.unholdable = 0         # Steps until it can be held again
        self.age = 0
        self.flash = 0.0
        self.shieldEntity = None

    @property
    def remaining(self):
        return len(self.path) - 1 - self.index

    @property
    def alive(self):
        return self.health > 0
