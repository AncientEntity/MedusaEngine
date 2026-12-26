"""Drives a car along a list of points by setting its inputs, exactly as a player would."""
import math

from game.deadheat.citymap import NODES, NearestNode

_JUNCTIONS = set(NODES.values())


def AngleDelta(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


class PathDriver:
    def __init__(self, points, skill=1.0):
        self.points = []
        for point in points:  # Points on top of each other make for jerky steering.
            if self.points and math.dist(point, self.points[-1]) < 64:
                if tuple(point) not in _JUNCTIONS:
                    continue
                if tuple(self.points[-1]) not in _JUNCTIONS:
                    self.points.pop()
            self.points.append(point)
        if len(self.points) == 1 and len(points) > 1:
            self.points.append(points[-1])
        elif tuple(self.points[-1]) != tuple(points[-1]):
            self.points[-1] = points[-1]
        self.index = 1 if len(self.points) > 1 else 0
        self.skill = skill
        self.stuck = 0.0
        self.reversing = 0.0
        self.done = False
        self.stuckCount = 0

    def Drive(self, car, position, dt):
        if self.done:
            car.throttle, car.steer, car.handbrake = 0, 0, False
            return
        target = self.points[self.index]
        dist = math.dist(position, target)
        last = self.index == len(self.points) - 1
        passed = False
        if not last and dist < 170:  # Gone by it: don't circle back.
            after = self.points[self.index + 1]
            legX, legY = target[0] - self.points[self.index - 1][0], target[1] - self.points[self.index - 1][1]
            passed = (position[0] - target[0]) * legX + (position[1] - target[1]) * legY > 0
            passed = passed or math.dist(position, after) < math.dist(target, after) * 0.97
        if dist < (46 if last else 70) or passed:
            if last:
                self.done = True
                return
            self.index += 1
            target = self.points[self.index]
            dist = math.dist(position, target)
            last = self.index == len(self.points) - 1

        speed = car.Speed()
        wanted = math.atan2(target[1] - position[1], target[0] - position[0])
        delta = AngleDelta(wanted, car.heading)
        limit = 999
        if not last:
            after = self.points[self.index + 1]
            corner = abs(AngleDelta(math.atan2(after[1] - target[1], after[0] - target[0]), wanted))
            if corner > 0.35:
                cornerSpeed = (max(130, 300 - corner * 100) if corner < 2.4 else 45) * self.skill
                limit = math.sqrt(cornerSpeed ** 2 + 2 * 300 * max(0, dist - 90))
        if abs(delta) > 0.9:
            limit = min(limit, 120 * self.skill)

        if self.reversing > 0:
            self.reversing -= dt
            car.throttle, car.steer, car.handbrake = -1, (-1 if delta > 0 else 1), False
            return
        car.steer = max(-1, min(1, delta * 3.2))
        car.throttle = 1 if speed < limit else (-1 if speed > limit + 12 else 0)
        car.handbrake = False
        self.stuck = self.stuck + dt if speed < 22 and car.spin <= 0 and not car.frozen else 0
        if self.stuck > 0.7:
            self.stuck = 0
            self.reversing = 0.6
            self.stuckCount += 1
            if self.stuckCount % 2 == 0:  # Lost. Go back to the nearest junction and carry on from there.
                self.points.insert(self.index, NODES[NearestNode(position)])
