from engine.ecs import Component


class ActorComponent(Component):
    """Something that stands on a cell of the room and slides to the next one. MotionSystem moves it."""
    def __init__(self, cell, height, lift=0):
        super().__init__()
        self.cell = cell            # Where the rules say it is
        self.height = height        # Of its picture, so that its feet are on the floor
        self.lift = lift
        self.origin = None          # Where it is sliding from, in stage units
        self.target = None
        self.progress = 1.0
        self.time = 0.12
        self.nudge = (0, 0)         # A knock against something that doesn't move
        self.rattle = 0.0


class SonComponent(Component):
    def __init__(self):
        super().__init__()
        self.facing = "down"
        self.shoving = 0.0
        self.stride = 0


class TenantComponent(Component):
    def __init__(self, index):
        super().__init__()
        self.index = index
        self.facing = "front"
        self.flip = False
        self.groping = 0.0
        self.hunting = False


class FurnitureComponent(Component):
    def __init__(self, index, kind, name, label):
        super().__init__()
        self.index = index
        self.kind = kind
        self.name = name            # Picture
        self.label = label          # On the docket
        self.full = False
