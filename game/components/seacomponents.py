import math
import random

from engine.ecs import Component


class ShipKind:
    def __init__(self, sprite, speed, turning, souls, oil, lantern):
        self.sprite = sprite
        self.speed = speed        # Pixels per second
        self.turning = turning    # Radians per second
        self.souls = souls
        self.oil = oil
        self.lantern = lantern    # Light colour


SHIPS = {
    "skiff": ShipKind("skiff", 15.5, 2.6, 3, 14, (150, 105, 50)),
    "steamer": ShipKind("steamer", 12, 1.5, 9, 26, (170, 110, 60)),
    "clipper": ShipKind("clipper", 23, 1.7, 6, 18, (140, 120, 80)),
    "plague": ShipKind("plague", 12.5, 2.0, 0, 0, (50, 130, 40)),
}


class ShipComponent(Component):
    def __init__(self, kind, heading):
        super().__init__()
        self.name = kind
        self.kind = SHIPS[kind]
        self.heading = heading  # Radians. Ships keep it until something they can see changes it.
        self.age = 0.0
        self.following = False  # True while it's steering by the player's light
        self.hull = 0           # Rocks it can still survive
        self.heldBy = None      # The husk dragging it down
        self.sinking = 0.0      # 0 to 1, reaches 1 and it's gone
        self.wakeTimer = 0.0
        self.immune = 0.0       # After a survived crash
        self.entered = False    # Has been on screen, so leaving it counts as lost
        self.bob = random.uniform(0, math.tau)


class MonsterKind:
    def __init__(self, health, radius, speed, score):
        self.health = health  # Seconds in the focused beam
        self.radius = radius
        self.speed = speed
        self.score = score


MONSTERS = {
    "husk": MonsterKind(0.8, 6, 12, 20),
    "moth": MonsterKind(0.32, 7, 15, 15),
    "siren": MonsterKind(1.5, 9, 0, 60),
    "plague": MonsterKind(2.4, 9, 0, 40),
    "spit": MonsterKind(0.35, 6, 25, 10),
    "eye": MonsterKind(1.8, 16, 0, 150),
    "heart": MonsterKind(8.0, 28, 0, 1000),
}


class MonsterComponent(Component):
    """Anything the focused beam can burn."""
    def __init__(self, kind):
        super().__init__()
        self.name = kind
        self.kind = MONSTERS[kind]
        self.health = self.kind.health
        self.burning = 0.0        # Counts down after the beam touches it
        self.vulnerable = True
        self.age = random.uniform(0, 3)
        self.lit = False          # In a light that isn't burning it
        self.stunned = 0.0
        self.angry = False        # Moths: has seen the light, and is going for the lamp
        self.victim = None        # Husks: the ship it's holding
        self.orbit = random.choice((-1, 1))
        self.songTimer = random.uniform(1, 3)


class ReefComponent(Component):
    def __init__(self, radius):
        super().__init__()
        self.radius = radius
        self.solid = True


class FlareComponent(Component):
    def __init__(self, life):
        super().__init__()
        self.life = life
        self.maxLife = life
        self.radius = 24


class GlowComponent(Component):
    """A soft light on the water around an entity."""
    def __init__(self, radius, color, offset=(0, 0), flicker=0.0):
        super().__init__()
        self.radius = radius
        self.color = color
        self.offset = offset
        self.flicker = flicker
