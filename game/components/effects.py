from engine.ecs import Component


class MoverComponent(Component):
    """Carries its entity from one place to another in an arc, then removes it."""
    def __init__(self, start, end, duration, arc=20, delay=0, onDone=None):
        super().__init__()
        self.start, self.end = start, end
        self.duration = duration
        self.arc = arc
        self.time = -delay
        self.onDone = onDone


class FloaterComponent(Component):
    """Drifts up, fades and is removed. For text such as +14."""
    def __init__(self, duration=1.1, speed=22, delay=0):
        super().__init__()
        self.duration = duration
        self.speed = speed
        self.time = -delay
