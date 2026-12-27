import math

from engine.ecs import Component

ENEMY_KINDS = ("clam", "crab", "urchin", "puffer", "eel", "anchor", "nautilus")
ENEMY_POWERS = {"urchin": "spike", "puffer": "puff", "eel": "dash", "anchor": "anchor", "nautilus": "whirl"}

# radius, height of everything the ball can touch
ACTOR_SIZES = {
    "hole": (0.34, 0.45), "pearl": (0.3, 0.5), "bumper": (0.3, 0.55), "coral": (0.27, 0.9),
    "portal": (0.3, 0.4), "switch": (0.34, 0.2), "gate": (0.5, 0.5),
}


class ActorComponent(Component):
    """Something on the course: an enemy, the hole, or a gimmick."""
    def __init__(self, kind, position, patrol=None, group=None):
        super().__init__()
        self.kind = kind
        self.homeX, self.homeY, self.homeZ = position
        self.x, self.y, self.z = position
        self.patrol = patrol    # (dx, dy, seconds for a round trip)
        self.group = group      # Links portals together
        self.radius, self.height = ACTOR_SIZES.get(kind, (0.34, 0.6))
        self.active = True
        self.hitTime = -10.0    # Course time it was last touched, for animation
        self.facing = 1

    def IsEnemy(self):
        return self.kind in ENEMY_KINDS

    def UpdatePatrol(self, courseTime, course):
        if not self.patrol:
            return
        dx, dy, period = self.patrol
        amount = (1 - math.cos(courseTime / period * math.tau)) / 2
        newX, newY = self.homeX + dx * amount, self.homeY + dy * amount
        moved = (newX - self.x) - (newY - self.y)
        if abs(moved) > 0.0001:
            self.facing = 1 if moved > 0 else -1
        self.x, self.y = newX, newY
        self.z = course.HeightAt(newX, newY)
