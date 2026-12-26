import math

from engine.ecs import EntitySystem, Scene
from game.deadheat.city import City, JUMP_NORTH, JUMP_SOUTH, JUMP_X
from game.deadheat.citymap import *
from game.deadheat.components.car import CarComponent

# top speed, grip, drag
SURFACES = {
    S_PAVE: (0.94, 0.95, 0.0), S_GRASS: (0.62, 0.6, 0.9), S_MUD: (0.88, 0.62, 0.1), S_CINDER: (0.86, 0.6, 0.15),
    S_MARKET: (0.95, 0.85, 0.0), S_DRAIN: (1.0, 0.6, 0.0),
}
NORMAL = (1.0, 1.0, 0.0)
DRIFT_SLIP = 75
RADIUS = 8.5
JUMP_SPEED = 175


def StepCar(car : CarComponent, position, city : City, dt, wet=False):
    """Moves one car by dt seconds. Pure function of the car and city, so tests can run it without the engine."""
    if car.frozen:
        car.velocity[:] = [0.0, 0.0]
        car.forward = car.slip = 0.0
        return
    if car.sinking > 0:
        car.sinking -= dt
        if car.sinking <= 0:  # Fished out, back at the foot of the ramp.
            north = position[1] < (JUMP_NORTH + JUMP_SOUTH) / 2
            position[:] = [JUMP_X, JUMP_NORTH - 130 if north else JUMP_SOUTH + 130]
            car.heading = math.pi / 2 if north else -math.pi / 2
            car.velocity[:] = [0.0, 0.0]
            car.events.append(("respawn",))
        return

    vx, vy = car.velocity
    if car.air:
        position[0] += vx * dt
        position[1] += vy * dt
        car.airTime += dt
        start, end = car.air
        progress = (position[1] - start) / (end - start)
        car.height = math.sin(max(0.0, min(1.0, progress)) * math.pi) * 26
        position[0] = min(max(position[0], JUMP_X - 34), JUMP_X + 34)
        if progress >= 1:
            car.air = None
            car.height = 0.0
            car.events.append(("land",))
        return

    surface = car.surface = city.SurfaceAt(*position)
    if surface == S_JUMP:
        car.sinking = 1.3
        car.events.append(("splash",))
        return
    if surface == S_RAMP and abs(vy) > JUMP_SPEED and abs(vy) > abs(vx) and (vy > 0) == (position[1] < RIVER[1] + 120):
        car.air = (position[1], JUMP_SOUTH + 26) if vy > 0 else (position[1], JUMP_NORTH - 26)
        car.airTime = 0.0
        car.events.append(("jump",))
        return

    topMul, gripMul, drag = SURFACES.get(surface, NORMAL)
    stats = car.stats
    top, accel, grip = stats["top"] * topMul * car.topScale, stats["accel"], stats["grip"] * gripMul * (0.72 if wet else 1.0)

    car.boosting = car.boost and car.nerve > 0 and car.throttle > 0 and car.spin <= 0
    if car.boosting:
        car.nerve = max(0.0, car.nerve - dt / 2.6)
        top *= 1.32
        accel *= 1.9

    cos, sin = math.cos(car.heading), math.sin(car.heading)
    forward = vx * cos + vy * sin
    lateral = -vx * sin + vy * cos

    if car.spin > 0:
        car.spin -= dt
        car.heading += car.spinRate * dt
        car.velocity[0] *= math.exp(-1.6 * dt)
        car.velocity[1] *= math.exp(-1.6 * dt)
    else:
        if car.throttle > 0:
            if forward < top:
                forward += accel * car.throttle * (1.0 if forward < 0 else 1.05 - (forward / top) ** 2) * dt
        elif car.throttle < 0:
            if forward > 5:
                forward -= 640 * dt
            else:
                forward = max(-130, forward - 260 * dt)
        else:
            forward *= math.exp(-0.7 * dt)
        if forward > top:
            forward -= (forward - top) * 2.4 * dt
        forward *= math.exp(-drag * dt)

        target = car.steer
        step = 9.0 * dt
        car._steerNow += max(-step, min(step, target - car._steerNow))
        turn = stats["turn"] * min(1.0, abs(forward) / 80) * (1 - 0.26 * min(1.0, abs(forward) / 340))
        if car.handbrake:
            forward -= min(forward, 130 * dt) if forward > 0 else 0
            grip *= 0.22
            turn *= 1.42
        elif abs(lateral) > DRIFT_SLIP:
            grip *= 0.62  # A slide, once started, wants to carry on.
        car.heading += car._steerNow * turn * dt * (1 if forward >= 0 else -1)

        kept = lateral * math.exp(-grip * dt)
        # Most of the sideways speed the tyres kill goes back into forward speed, so drifting is fast and not a punishment.
        if forward > 40:
            forward = min(max(forward, top), math.hypot(forward, lateral * 0.75) if abs(lateral) > 20 else forward)
        lateral = kept
        car.velocity[0] = forward * cos - lateral * sin
        car.velocity[1] = forward * sin + lateral * cos
    car.forward = forward
    car.slip = abs(lateral)

    position[0] += car.velocity[0] * dt
    position[1] += car.velocity[1] * dt
    _HitWalls(car, position, city)


def _HitWalls(car, position, city):
    cos, sin = math.cos(car.heading), math.sin(car.heading)
    for offset in (8, -8):
        for _ in range(2):
            px, py = position[0] + cos * offset, position[1] + sin * offset
            hit = city.PushOut(px, py, RADIUS)
            if not hit:
                break
            nx, ny, depth = hit
            position[0] += nx * depth
            position[1] += ny * depth
            into = car.velocity[0] * nx + car.velocity[1] * ny
            if into < 0:
                car.velocity[0] -= nx * into * 1.25
                car.velocity[1] -= ny * into * 1.25
                scrub = 0.985 if -into < 60 else 0.9
                car.velocity[0] *= scrub
                car.velocity[1] *= scrub
                if -into > 40:
                    car.events.append(("hit", -into, px - nx * RADIUS, py - ny * RADIUS))
                # Nose swings along the wall, so a glancing hit doesn't pin the car.
                if car.forward > 30:
                    along = math.atan2(car.velocity[1], car.velocity[0])
                    delta = (along - car.heading + math.pi) % (2 * math.pi) - math.pi
                    if abs(delta) < 1.2:
                        car.heading += delta * 0.18


def Knock(car, ix, iy, spin=0.0):
    """Shove a car, and maybe send it spinning."""
    car.velocity[0] += ix
    car.velocity[1] += iy
    if spin > 0 and car.air is None:
        car.spin = max(car.spin, spin)
        car.spinRate = 9.0 if ix * math.sin(car.heading) - iy * math.cos(car.heading) > 0 else -9.0


class DrivingSystem(EntitySystem):
    """Moves every car, then sorts out cars hitting each other."""
    def __init__(self, clock):
        super().__init__([CarComponent])
        self.clock = clock
        self.city = City.Get()
        self.wet = False
        self.onCarHit = []  # func(carA, carB, force, x, y)

    def Update(self, currentScene : Scene):
        dt = self.clock.dt
        if dt <= 0:
            return
        cars = currentScene.components[CarComponent]
        for car in cars:
            left = dt
            while left > 0:
                step = min(left, 1 / 60)
                StepCar(car, car.parentEntity.position, self.city, step, self.wet)
                left -= step
        for i, a in enumerate(cars):
            pa = a.parentEntity.position
            for b in cars[i + 1:]:
                pb = b.parentEntity.position
                dx, dy = pb[0] - pa[0], pb[1] - pa[1]
                if -34 < dx < 34 and -34 < dy < 34:
                    self.Collide(a, b)

    def Collide(self, a, b):
        if a.air or b.air or a.sinking > 0 or b.sinking > 0:
            return
        pa, pb = a.parentEntity.position, b.parentEntity.position
        best = None
        for oa in (8, -8):
            ax, ay = pa[0] + math.cos(a.heading) * oa, pa[1] + math.sin(a.heading) * oa
            for ob in (8, -8):
                bx, by = pb[0] + math.cos(b.heading) * ob, pb[1] + math.sin(b.heading) * ob
                d = math.hypot(bx - ax, by - ay)
                if d < RADIUS * 2 and (best is None or d < best[0]):
                    best = (d, bx - ax, by - ay, (ax + bx) / 2, (ay + by) / 2)
        if not best:
            return
        d, nx, ny, x, y = best
        if d < 0.01:
            d, nx, ny = 1.0, 1.0, 0.0
        nx, ny = nx / d, ny / d
        overlap = RADIUS * 2 - d
        ma, mb = a.stats["mass"], b.stats["mass"]
        share = mb / (ma + mb)
        pa[0] -= nx * overlap * share
        pa[1] -= ny * overlap * share
        pb[0] += nx * overlap * (1 - share)
        pb[1] += ny * overlap * (1 - share)
        closing = (a.velocity[0] - b.velocity[0]) * nx + (a.velocity[1] - b.velocity[1]) * ny
        if closing <= 0:
            return
        push = closing * 1.3 / (ma + mb)
        a.velocity[0] -= nx * push * mb
        a.velocity[1] -= ny * push * mb
        b.velocity[0] += nx * push * ma
        b.velocity[1] += ny * push * ma
        if closing > 35:
            for func in self.onCarHit:
                func(a, b, closing, x, y)
