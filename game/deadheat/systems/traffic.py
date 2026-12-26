import math
import random

from engine.ecs import Component, EntitySystem, Scene
from game.deadheat.citymap import *
from game.deadheat.components.car import CarComponent
from game.deadheat.driver import AngleDelta, PathDriver
from game.deadheat.palette import *
from game.deadheat.sound import Audio

STREETS = {n: [m for m in GRAPH[n] if GRAPH[n][m][1] is None] for n in NODES}


class TrafficComponent(Component):
    """An ordinary driver, keeping right and going nowhere in particular."""
    def __init__(self, start, end, along=0.0, keep=False):
        super().__init__()
        self.start, self.end = start, end
        self.along = along
        self.keep = keep  # Never cleared away for being far off
        self.cruise = random.uniform(0.34, 0.46)
        self.honk = 0.0
        self.missed = 0.0
        self.jam = 0.0


def LanePoint(a, b, distance):
    ax, ay = NODES[a]
    bx, by = NODES[b]
    length, _, width = GRAPH[a][b]
    ux, uy = (bx - ax) / length, (by - ay) / length
    d = min(distance, length)
    return ax + ux * d - uy * width * 0.24, ay + uy * d + ux * width * 0.24


class TrafficSystem(EntitySystem):
    def __init__(self, clock, count=16):
        super().__init__([TrafficComponent, CarComponent])
        self.clock = clock
        self.count = count
        self.centre = None  # CarComponent or None
        self.focus = (WORLD_W / 2, WORLD_H / 2)
        self.closed = []

    def Centre(self):
        return self.centre.parentEntity.position if self.centre else self.focus

    def Clear(self, currentScene):
        for t in currentScene.components[TrafficComponent][:]:
            currentScene.DeleteEntity(t.parentEntity)

    def Spawn(self, currentScene, inner=430, outer=1000):
        x, y = self.Centre()
        for _ in range(24):
            a = random.choice(list(NODES))
            if not STREETS[a]:
                continue
            b = random.choice(STREETS[a])
            if self.Closed(a, b):
                continue
            along = random.uniform(70, GRAPH[a][b][0] - 70)
            pos = LanePoint(a, b, along)
            if inner < math.dist(pos, (x, y)) < outer and all(math.dist(pos, c.parentEntity.position) > 70 for c in currentScene.components[CarComponent]):
                kind = random.choice(("SALOON", "SALOON", "SALOON", "TAXI", "VAN", "LIMO"))
                colour = random.choice(("GREY", "GREY", "BLUE", "GREEN", "CREAM", "BLACK", "RED")) if kind != "TAXI" else "CREAM"
                heading = math.atan2(NODES[b][1] - NODES[a][1], NODES[b][0] - NODES[a][0])
                car = CarComponent(kind, colour, heading)
                car.velocity = [math.cos(heading) * 90, math.sin(heading) * 90]
                currentScene.CreateEntity("Traffic", list(pos), [car, TrafficComponent(a, b, along)])
                return True
        return False

    def Closed(self, a, b):
        return "Swan Bridge" in self.closed and {a, b} == {"C2", "D2"}

    def Update(self, currentScene : Scene):
        dt = self.clock.dt
        if dt <= 0:
            return
        traffic = currentScene.components[TrafficComponent]
        cx, cy = self.Centre()
        if len(traffic) < self.count:
            self.Spawn(currentScene)
        cars = currentScene.components[CarComponent]
        spots = [(c.parentEntity.position, c) for c in cars]
        for t in traffic[:]:
            x, y = t.parentEntity.position
            if not t.keep and (abs(x - cx) > 1200 or abs(y - cy) > 1100):
                currentScene.DeleteEntity(t.parentEntity)
                continue
            car = t.parentEntity.GetComponent(CarComponent)
            t.honk = max(0, t.honk - dt)
            t.missed = max(0, t.missed - dt)
            ax, ay = NODES[t.start]
            length = GRAPH[t.start][t.end][0]
            bx, by = NODES[t.end]
            along = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length
            if along > length - 58:
                options = [n for n in STREETS[t.end] if n != t.start and not self.Closed(t.end, n)] or [t.start]
                t.start, t.end = t.end, random.choice(options)
                along = 0
            tx, ty = LanePoint(t.start, t.end, max(40, along + 60))
            delta = AngleDelta(math.atan2(ty - y, tx - x), car.heading)
            car.steer = max(-1, min(1, delta * 2.6))
            limit = t.cruise * (0.6 if abs(delta) > 0.5 else 1)
            cos, sin = math.cos(car.heading), math.sin(car.heading)
            for (ox, oy), other in spots:
                dx, dy = ox - x, oy - y
                if -78 < dx < 78 and -78 < dy < 78 and other is not car:
                    ahead, side = dx * cos + dy * sin, abs(dy * cos - dx * sin)
                    if 0 < ahead < 74 and side < 17:
                        limit = min(limit, 0.0 if ahead < 46 else 0.15)
            speed = car.Speed()
            top = car.stats["top"]
            t.jam = t.jam + dt if speed < 8 else 0
            if not t.keep and t.jam > 4 and (abs(x - cx) > 360 or abs(y - cy) > 220):  # Stuck out of sight
                currentScene.DeleteEntity(t.parentEntity)
                continue
            if t.jam > 2.5:
                limit = 0.2
            car.throttle = 0.7 if speed < top * limit else (-1 if speed > top * limit + 25 and car.forward > 10 else 0)

    def Honk(self, t):
        if t.honk <= 0:
            t.honk = 2.5
            Audio.Play(random.choice(("horn1", "horn2")), 0.35)


class CleanerComponent(Component):
    """The black car. Drives to evidence and burns it."""
    def __init__(self):
        super().__init__()
        self.driver = None
        self.target = None     # LeadComponent
        self.burning = 0.0
        self.hits = 0
        self.resting = 0.0
        self.warned = False


class CleanerSystem(EntitySystem):
    def __init__(self, clock):
        super().__init__([CleanerComponent])
        self.clock = clock
        self.leads = None    # Function giving the open leads the Cleaner may go for
        self.closed = []
        self.onTarget = []   # func(lead)
        self.onBurn = []     # func(lead)

    def Update(self, currentScene : Scene):
        dt = self.clock.dt
        if dt <= 0:
            return
        for cleaner in currentScene.components[CleanerComponent]:
            car = cleaner.parentEntity.GetComponent(CarComponent)
            position = cleaner.parentEntity.position
            car.throttle, car.steer = 0, 0
            if cleaner.resting > 0:
                cleaner.resting -= dt
                continue
            options = self.leads()
            if cleaner.target not in options:
                cleaner.target, cleaner.driver = None, None
                cleaner.burning = 0
                if not options:
                    continue
                best = min(options, key=lambda lead: self._Path(position, lead.parentEntity.position)[1])
                cleaner.target = best
                cleaner.driver = PathDriver([position[:]] + self._Path(position, best.parentEntity.position)[0], 0.95)
                for func in self.onTarget:
                    func(best)
            goal = cleaner.target.parentEntity.position
            if math.dist(position, goal) < 52:
                cleaner.burning += dt
                if car.Speed() > 20:
                    car.throttle = -1 if car.forward > 0 else 0
                if cleaner.burning > 1.6:
                    for func in self.onBurn:
                        func(cleaner.target)
                    cleaner.target = None
            else:
                cleaner.burning = max(0, cleaner.burning - dt)
                if cleaner.driver.done:
                    cleaner.driver = PathDriver([position[:], NODES[NearestNode(position)], tuple(goal)])
                cleaner.driver.Drive(car, position, dt)

    def _Path(self, position, goal):
        start, end = NearestNode(position), NearestNode(goal)
        nodes, length = FindRoute(start, end, (), self.closed)
        if nodes is None:
            return [tuple(goal)], 99999
        points = RoutePoints(nodes) + [tuple(goal)]
        if len(points) > 2 and math.dist(position, points[1]) < math.dist(points[0], points[1]):  # Already past the first junction
            points = points[1:]
        if len(points) > 2 and math.dist(points[-1], points[-3]) < math.dist(points[-2], points[-3]):  # Evidence comes before the last one
            points.pop(-2)
        return points, length
