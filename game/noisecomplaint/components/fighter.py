from engine.ecs import Component


class FighterComponent(Component):
    """One of the two people having the argument. All times are conductor.time, so they pause with the music."""
    def __init__(self, sprites, hp, facing):
        super().__init__()
        self.sprites = sprites
        self.maxHp = self.hp = hp
        self.shownHp = float(hp)        # Trails behind hp for the bar
        self.facing = facing
        self.velocity = 0.0             # Knockback, dies away by itself
        self.height = 0.0               # Feet above the floor

        self.pose = None                # Held pose, until poseUntil
        self.poseUntil = -99.0
        self.hurtUntil = -99.0
        self.hurtLow = False
        self.flashUntil = -99.0
        self.flashColor = (255, 255, 255)
        self.rattleUntil = -99.0        # Sprite shakes on the spot instead of freezing the game: the beat can't stop
        self.walked = 0.0
        self.moving = False
        self.result = None              # "ko" or "win"
        self.resultTime = 0.0

    @property
    def x(self):
        return self.parentEntity.position[0]

    @x.setter
    def x(self, value):
        self.parentEntity.position[0] = value


class PlayerComponent(Component):
    """What the player's hands are doing."""
    def __init__(self):
        super().__init__()
        self.guardPressed = -99.0
        self.guarding = False
        self.duckPressed = -99.0
        self.ducking = False
        self.hopTime = -99.0
        self.dashUntil = -99.0
        self.dashSide = 0
        self.lastTick = -99             # Last eighth note an attack was spent on
        self.busyTick = -99             # First eighth note that is free again
        self.attack = None              # (start time, "P" or "K", which fist)
        self.fist = 0
        self.pending = None             # Early hits wait here and land exactly on the beat
        self.history = []               # [(tick, "P" or "K")] for riffs
        self.trail = []                 # [(tick position, letter, grade)] for the staff


class OpponentComponent(Component):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.stance = None              # None, "high" or "low"
        self.stanceBar = -1
        self.pokes = []                 # Kinds of the player's latest neutral hits, to adapt the guard
        self.blockUntil = -99.0
