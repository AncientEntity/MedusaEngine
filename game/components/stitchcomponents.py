"""Data for everything on the quilt. The logic is in the matching systems."""
import random

from engine.ecs import Component


class NeedleComponent(Component):
    def __init__(self):
        super().__init__()
        self.velocity = [0.0, 0.0]
        self.direction = (1.0, 0.0)
        self.trail = []             # Points, oldest first. The needle itself is not in here.
        self.trailLength = 0.0
        self.trailStart = 0.0       # Thread already pulled through, so that the stitches stay still as the end is trimmed

        self.dashTime = 0.0
        self.dashCooldown = 0.0
        self.stunTime = 0.0
        self.safeTime = 0.0
        self.steelTime = 0.0        # Until the thimble can block another snip


class LoopableComponent(Component):
    """Something that reacts to being circled with thread."""
    def __init__(self, onLooped, radius=0):
        super().__init__()
        self.onLooped = onLooped    # function(loopable, loop)
        self.radius = radius


class NightmareComponent(Component):
    def __init__(self, kind, stats):
        super().__init__()
        self.kind = kind
        self.art, self.health, self.radius, self.speed, self.damage, self.points, self.isBoss = stats
        self.maxHealth = self.health

        self.state = "walk"
        self.stateTime = 0.0
        self.phase = random.uniform(0, 6.28)
        self.velocity = [0.0, 0.0]  # Used by things that charge or fly
        self.push = [0.0, 0.0]      # Knockback, which fades by itself
        self.stunTime = 0.0
        self.flashTime = 0.0
        self.slow = 1.0
        self.partner = None         # The other sock
        self.cooldown = 0.0


class CatComponent(Component):
    def __init__(self):
        super().__init__()
        self.blankets = 0
        self.tuckCooldown = 0.0
        self.awakeTime = 0.0
        self.breath = 0.0
        self.squash = 0.0


class PickupComponent(Component):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.timeLeft = 13.0


class ChoiceComponent(Component):
    """A menu word or an upgrade. Circle it, or click it, to choose it."""
    def __init__(self, onChosen, halfSize, icon=None):
        super().__init__()
        self.onChosen = onChosen
        self.halfSize = halfSize
        self.icon = icon
        self.hovered = False
