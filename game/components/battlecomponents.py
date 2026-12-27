import random

from engine.ecs import Component
from game.course import NONE
from game.holes import RUNNER


class CommanderComponent(Component):
    """One of the two sides: its dew, its score and what it is about to hit."""
    def __init__(self, team, income=1.0):
        super().__init__()
        self.team = team
        self.income = income
        self.dew = 35.0
        self.rate = 0.0             # Dew per second, worked out by StructureSystem
        self.strokes = 0
        self.kind = RUNNER
        self.chip = False
        self.cooldown = 0.0
        self.swing = 0.0            # Seconds left of the driver's swing
        self.swingAngle = 0.0
        self.tee = None             # Where the driver stands
        self.pull = 0.0             # How far the driver has backed up, 0 to 1
        self.hatched = 0
        self.lost = 0
        self.sunk = 0


class BallComponent(Component):
    def __init__(self, roll, kind, commander):
        super().__init__()
        self.roll = roll
        self.kind = kind
        self.commander = commander
        self.spin = 0.0
        self.lastMown = None
        self.hit = set()            # Everything it has already run into
        self.lipped = False


class BeetleComponent(Component):
    MAX_HEALTH = 5
    def __init__(self, team, heading=0.0):
        super().__init__()
        self.team = team
        self.health = self.MAX_HEALTH
        self.heading = heading
        self.order = None           # Where it was sent, or None to hold still
        self.rally = None           # Middle of the group's spots, for finding the way
        self.selected = False
        self.foe = None             # Component it is fighting
        self.think = random.uniform(0, 0.25)
        self.bite = 0.0             # Seconds until the next bite
        self.lunge = 0.0
        self.step = random.uniform(0, 2)
        self.flash = 0.0
        self.knock = [0.0, 0.0]
        self.born = 0.35            # Counts down while it hops out of the egg
        self.stuck = 0.0


class CupComponent(Component):
    def __init__(self, pin):
        super().__init__()
        self.pin = pin
        self.owner = NONE
        self.claimant = NONE        # The side whose beetles are taking it
        self.progress = 0.0
        self.contested = False


class StructureComponent(Component):
    """A tee, a spitter or a nest."""
    def __init__(self, kind, team, health, radius):
        super().__init__()
        self.kind = kind
        self.team = team
        self.health = self.maxHealth = health
        self.radius = radius
        self.flash = 0.0
        self.reload = 0.6
        self.spit = 0.0
        self.age = 0.0
        self.pin = None             # Only for nests
        self.alarm = 0.0
        self.hatch = 9.0            # Nests: until the next free guard
