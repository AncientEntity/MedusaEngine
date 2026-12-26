from engine.ecs import Component


class FarmerComponent(Component):
    def __init__(self, body, hat):
        super().__init__()
        self.body = body
        self.hat = hat
        self.alive = True
        self.carrying = []          # Entities with a CarriedComponent, in the order they were picked.
        self.trail = []             # Recent positions, which carried crops follow.
        self.selected = None        # Kind of seed to plant next.
        self.animation = 0.0
        self.squash = 0.0           # Above 0 is squashed flat, below 0 is stretched tall.
        self.actTime = 0.0
        self.riseTime = 0.0         # Counts down while climbing out of the grave.
        self.stepDust = 0.0


class PlotComponent(Component):
    """A soil plot and whatever is growing in it."""
    def __init__(self, index, tile):
        super().__init__()
        self.index = index
        self.tile = tile
        self.kind = None
        self.stage = 0
        self.compost = 0
        self.grownTonight = 0
        self.pop = 0.0              # Growth pop animation, counting down.
        self.wobble = 0.0           # Set when something lands on the crop.

    @property
    def prize(self):
        from game.tilldeath.logic.farming import PRIZE_COMPOST
        return self.kind is not None and self.compost >= PRIZE_COMPOST


class CarriedComponent(Component):
    def __init__(self, kind, prize, plot, compost):
        super().__init__()
        self.kind = kind
        self.prize = prize
        self.plot = plot
        self.compost = compost
        self.goal = None            # Where to fly once delivered or lost: (x, y).
        self.age = 0.0


class MoverComponent(Component):
    """A scythe or a crow. The path itself is a logic.movement.Mover."""
    def __init__(self, mover):
        super().__init__()
        self.mover = mover


class CrumbleComponent(Component):
    def __init__(self, tile):
        super().__init__()
        self.tile = tile
        self.fallen = False
