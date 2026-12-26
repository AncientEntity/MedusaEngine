"""Distances on the water, which is seen at an angle."""
import math

from game.leadthemhome.constants import SQUASH


def Distance(a, b):
    return math.hypot(a[0] - b[0], (a[1] - b[1]) / SQUASH)


def AngleTo(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


def TurnTowards(angle, target, step):
    difference = (target - angle + math.pi) % math.tau - math.pi
    return angle + max(-step, min(step, difference))


def Step(position, angle, distance):
    """Moves a position in place. Slower up and down the screen than across it."""
    position[0] += math.cos(angle) * distance
    position[1] += math.sin(angle) * distance * (SQUASH + (1 - SQUASH) * 0.5)


def HomeDistance(position, home):
    """1 at the edge of the lighthouse's rock, 2 at twice as far out."""
    return math.hypot((position[0] - home[0]) / 46, (position[1] - home[1]) / 24)


def SegmentDistance(point, start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = dx * dx + dy * dy
    t = 0 if length == 0 else max(0, min(1, ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length))
    return math.hypot(point[0] - start[0] - dx * t, point[1] - start[1] - dy * t)
