from engine.ecs import Component

BALL_RADIUS = 0.24

# What the ball is doing
BALL_REST = 0
BALL_MOVING = 1
BALL_LOST = 2   # Fell off the course, or into a hazard
BALL_SUNK = 3


class BallComponent(Component):
    """All of the ball's physics state. Units are tiles and seconds, z is up."""
    def __init__(self, position=(0, 0, 0)):
        super().__init__()
        self.x, self.y, self.z = position
        self.vx = self.vy = self.vz = 0.0
        self.state = BALL_REST
        self.grounded = True

        self.curve = 0        # -3 to 3, bends the shot sideways
        self.topSpin = 0      # -3 to 3, applied on the first landing
        self.shotTime = 0.0
        self.slowTime = 0.0
        self.portalLock = None

        self.power = None     # Name of the copied power
        self.powerUsed = False
        self.activePower = None
        self.powerTime = 0.0

        self.bounceBoost = 0.0  # Seconds left where a landing counts as a perfect bounce
        self.lostReason = None

        self.rollAngle = 0.0
        self.heading = 0.0    # Radians, the last direction moved in

    def Position(self):
        return self.x, self.y, self.z

    def Place(self, position):
        self.x, self.y, self.z = position
        self.vx = self.vy = self.vz = 0.0
        self.state = BALL_REST
        self.grounded = True
        self.activePower = None
        self.portalLock = None
