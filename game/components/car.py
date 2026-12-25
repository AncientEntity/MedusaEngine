import math

from engine.ecs import Component

# top speed px/s, acceleration, grip, turn rate, mass, and what it's like to drive
CAR_KINDS = {
    "SPECIAL": {"top": 291, "accel": 287, "grip": 6.6, "turn": 3.5, "mass": 1.0, "blurb": "Your own. Quick and honest."},
    "ROADSTER": {"top": 318, "accel": 331, "grip": 5.0, "turn": 3.7, "mass": 0.8, "blurb": "Fast. Slides like gossip."},
    "SALOON": {"top": 283, "accel": 261, "grip": 7.0, "turn": 3.3, "mass": 1.1, "blurb": "Sensible. Grips well."},
    "VAN": {"top": 257, "accel": 226, "grip": 7.4, "turn": 3.1, "mass": 1.8, "blurb": "Slow, heavy, unstoppable."},
    "LIMO": {"top": 300, "accel": 218, "grip": 6.2, "turn": 2.8, "mass": 1.6, "blurb": "Fast once it gets going."},
    "TAXI": {"top": 261, "accel": 261, "grip": 7.0, "turn": 3.3, "mass": 1.0, "blurb": ""},
    "CLEANER": {"top": 261, "accel": 287, "grip": 7.5, "turn": 3.6, "mass": 1.2, "blurb": ""},
}


class CarComponent(Component):
    """A car on the road. Controllers set the inputs, DrivingSystem moves it. Rotation 0 faces right."""
    def __init__(self, kind="SPECIAL", colour="YELLOW", heading=0.0):
        super().__init__()
        self.kind = kind
        self.colour = colour
        self.stats = CAR_KINDS[kind]
        self.heading = heading
        self.velocity = [0.0, 0.0]
        self.topScale = 1.0  # Handicap for computer drivers.

        # Inputs
        self.throttle = 0.0  # -1 to 1
        self.steer = 0.0
        self.handbrake = False
        self.boost = False

        # State other systems read
        self._steerNow = 0.0
        self.slip = 0.0
        self.forward = 0.0
        self.surface = 0
        self.nerve = 0.0  # 0 to 1, spent on boost
        self.boosting = False
        self.height = 0.0
        self.air = None  # (startY, endY) while jumping
        self.airTime = 0.0
        self.sinking = 0.0
        self.spin = 0.0  # Seconds left out of control after a hit
        self.frozen = False
        self.events = []  # ("hit", force, x, y), ("jump",), ("land",), ("splash",). Read and cleared each frame.
        self.headlights = True

    def Speed(self):
        return math.hypot(*self.velocity)
