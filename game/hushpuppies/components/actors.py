"""Components for everything that moves."""
from engine.ecs import Component


class DepthComponent(Component):
    """Sorts an entity's renderers by how far down the screen it stands."""
    def __init__(self, renderers, bias=0, static=False):
        super().__init__()
        self.renderers = renderers
        self.bias = bias
        self.static = static


class CatComponent(Component):
    def __init__(self, body, held):
        super().__init__()
        self.body = body            # SpriteRenderer
        self.held = held            # SpriteRenderer for whatever is in its paws
        self.facing = [0, 1]
        self.speed = 0
        self.animation = 0.0
        self.item = None            # game.content.recipes.Item
        self.box = None             # StationComponent it's hiding in
        self.isSprinting = False
        self.stepTimer = 0.0
        self.safeTimer = 0.0        # Dogs can't see it while this runs, after a respawn.
        self.goneTimer = 0.0        # Being thrown out.
        self.chop = 0.0
        self.squash = 0.0


class DogComponent(Component):
    def __init__(self, breed, route, sleeper, body):
        super().__init__()
        self.breed = breed
        self.route = route
        self.sleeper = sleeper      # Lives asleep on route[0]
        self.body = body
        self.state = "sleep" if sleeper else "patrol"
        self.timer = 0.0
        self.waypoint = 0
        self.path = []
        self.angle = 90.0
        self.wantAngle = 90.0
        self.baseAngle = 90.0
        self.awareness = 0.0        # 0 to 1. At 1 it gives chase.
        self.nose = 0.0             # How long it has smelled something
        self.numb = 0.0             # Ignoring smells for this long
        self.thinkTimer = 0.0
        self.unseenTimer = 0.0
        self.chaseTimer = 0.0       # How long this chase has gone on
        self.breathTimer = 0.0      # Out of puff, and not looking for trouble
        self.lastSeen = None
        self.food = None            # What it's eating
        self.puzzled = 0.0
        self.bubble = None
        self.bubbleTimer = 0.0
        self.animation = 0.0
        self.isMoving = False
        self.napTotal = 1.0
        self.awakeAt = 0            # All-nighter: dishes served before this one shows up.


class ItemComponent(Component):
    """An item on the floor, or in the air on its way there."""
    def __init__(self, item, body, start=None, end=None, duration=0.0):
        super().__init__()
        self.item = item
        self.body = body
        self.start = start
        self.end = end
        self.duration = duration
        self.time = 0.0

    def IsFlying(self):
        return self.duration > 0
