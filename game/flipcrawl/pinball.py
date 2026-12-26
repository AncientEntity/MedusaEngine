"""The pinball simulation: balls against walls, round bodies and two flippers. Knows nothing about scenes or drawing, so
systems can own one and tests can look ahead with one."""
import math

from game.flipcrawl.settings import *


class Wall:
    """A thick line segment. kick > 0 makes it a slingshot."""
    def __init__(self, ax, ay, bx, by, radius=1.5, bounce=0.5, kick=0, owner=None):
        self.ax, self.ay, self.bx, self.by = ax, ay, bx, by
        self.radius = radius
        self.bounce = bounce
        self.kick = kick
        self.owner = owner
        self.dx, self.dy = bx - ax, by - ay
        self.lengthSq = self.dx * self.dx + self.dy * self.dy
        pad = radius + 8
        self.minX, self.maxX = min(ax, bx) - pad, max(ax, bx) + pad
        self.minY, self.maxY = min(ay, by) - pad, max(ay, by) + pad


class Disc:
    """A round body: bumpers, pillars, monsters, pedestals."""
    def __init__(self, x, y, radius, bounce=0.6, kick=0, owner=None):
        self.x, self.y, self.radius = x, y, radius
        self.bounce = bounce
        self.kick = kick
        self.owner = owner
        self.solid = True


class Flipper:
    def __init__(self, side):
        self.side = side                      # -1 left, 1 right
        self.x, self.y = FLIPPER_LEFT if side < 0 else FLIPPER_RIGHT
        self.length = FLIPPER_LENGTH
        self.angle = -FLIPPER_REST            # Positive is raised
        self.held = False
        self.omega = 0.0

    def Tip(self):
        return (self.x - self.side * math.cos(self.angle) * self.length,
                self.y - math.sin(self.angle) * self.length)

    def Step(self, dt):
        before = self.angle
        if self.held:
            self.angle = min(FLIPPER_UP, self.angle + 20.0 * dt)
        else:
            self.angle = max(-FLIPPER_REST, self.angle - 9.0 * dt)
        self.omega = (self.angle - before) / dt


class Ball:
    def __init__(self, x, y, vx=0.0, vy=0.0, radius=BALL_RADIUS):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.radius = radius
        self.onFlipper = 1.0                  # Seconds since it last touched a flipper


class Table:
    def __init__(self):
        self.walls = []
        self.discs = []
        self.flippers = [Flipper(-1), Flipper(1)]
        self.gravity = [0.0, GRAVITY]
        self.maxSpeed = MAX_SPEED
        # Called as onHit(ball, body, nx, ny, speed) before the bounce. Return True to pass straight through.
        self.onHit = None
        self.BuildFrame()

    def BuildFrame(self):
        W = self.walls
        W.append(Wall(4, -40, 4, 360, 4))                       # Side walls
        W.append(Wall(220, -40, 220, 360, 4))
        W.append(Wall(0, 22, 224, 22, 4, owner="ceiling"))
        W.append(Wall(6, 44, 26, 24, 2))                        # Rounded top corners
        W.append(Wall(218, 44, 198, 24, 2))
        for s in (1, -1):
            X = (lambda x: x) if s > 0 else (lambda x: TABLE_W - x)
            W.append(Wall(X(21), 236, X(21), 250, 1.5, 0.3))    # Outlane post and inlane guide
            W.append(Wall(X(21), 250, X(61), 272, 1.5, 0.1))
            W.append(Wall(X(41), 224, X(41), 243, 2, 0.4))      # Slingshot
            W.append(Wall(X(41), 243, X(57), 252, 2, 0.4))
            W.append(Wall(X(41), 224, X(57), 252, 2, 0.4, kick=210, owner="slingL" if s > 0 else "slingR"))

    def Step(self, balls, dt):
        for flipper in self.flippers:
            flipper.Step(dt)
        for ball in balls:
            self.StepBall(ball, dt)
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                self._BallBall(balls[i], balls[j])

    def StepBall(self, ball, dt):
        ball.vx += self.gravity[0] * dt
        ball.vy += self.gravity[1] * dt
        speed = math.hypot(ball.vx, ball.vy)
        if speed > self.maxSpeed:
            scale = self.maxSpeed / speed
            ball.vx *= scale
            ball.vy *= scale
        ball.x += ball.vx * dt
        ball.y += ball.vy * dt
        ball.onFlipper += dt

        x, y = ball.x, ball.y
        for wall in self.walls:
            if wall.minX < x < wall.maxX and wall.minY < y < wall.maxY:
                t = ((x - wall.ax) * wall.dx + (y - wall.ay) * wall.dy) / wall.lengthSq
                t = 0 if t < 0 else 1 if t > 1 else t
                self._Resolve(ball, wall, wall.ax + wall.dx * t, wall.ay + wall.dy * t)
        for disc in self.discs[:]:
            if disc.solid and abs(ball.x - disc.x) < 24 and abs(ball.y - disc.y) < 40:
                self._Resolve(ball, disc, disc.x, disc.y)
        if y > 220:
            for flipper in self.flippers:
                self._ResolveFlipper(ball, flipper)

    def _Resolve(self, ball, body, px, py):
        nx, ny = ball.x - px, ball.y - py
        reach = ball.radius + body.radius
        distSq = nx * nx + ny * ny
        if distSq >= reach * reach:
            return
        dist = math.sqrt(distSq)
        if dist < 0.001:
            nx, ny, dist = 0.0, -1.0, 1.0
        else:
            nx /= dist
            ny /= dist
        vn = ball.vx * nx + ball.vy * ny
        if self.onHit and self.onHit(ball, body, nx, ny, -vn):
            return
        ball.x = px + nx * reach
        ball.y = py + ny * reach
        if vn >= 0:
            return
        bounce = body.bounce if vn < -25 else 0
        out = -vn * bounce
        if body.kick and vn < -12 and out < body.kick:
            out = body.kick
        ball.vx += (out - vn) * nx
        ball.vy += (out - vn) * ny

    def _ResolveFlipper(self, ball, flipper):
        tipX, tipY = flipper.Tip()
        dx, dy = tipX - flipper.x, tipY - flipper.y
        t = ((ball.x - flipper.x) * dx + (ball.y - flipper.y) * dy) / (flipper.length * flipper.length)
        t = 0 if t < 0 else 1 if t > 1 else t
        px, py = flipper.x + dx * t, flipper.y + dy * t
        nx, ny = ball.x - px, ball.y - py
        reach = ball.radius + 5 - 2 * t
        dist = math.hypot(nx, ny)
        if dist >= reach or dist < 0.001:
            return
        nx /= dist
        ny /= dist
        ball.x, ball.y = px + nx * reach, py + ny * reach
        # Velocity of the flipper surface where they touch. Raising swings the tip up, on either side.
        speed = flipper.omega * flipper.length * t
        sx, sy = flipper.side * math.sin(flipper.angle) * speed, -math.cos(flipper.angle) * speed
        vn = (ball.vx - sx) * nx + (ball.vy - sy) * ny
        ball.onFlipper = 0.0
        if vn < 0:
            bounce = 0.35 if vn < -40 else 0
            ball.vx -= (1 + bounce) * vn * nx
            ball.vy -= (1 + bounce) * vn * ny

    def _BallBall(self, a, b):
        nx, ny = b.x - a.x, b.y - a.y
        reach = a.radius + b.radius
        dist = math.hypot(nx, ny)
        if dist >= reach or dist < 0.001:
            return
        nx /= dist
        ny /= dist
        push = (reach - dist) / 2
        a.x -= nx * push
        a.y -= ny * push
        b.x += nx * push
        b.y += ny * push
        vn = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
        if vn < 0:
            impulse = -vn * 0.95
            a.vx -= impulse * nx
            a.vy -= impulse * ny
            b.vx += impulse * nx
            b.vy += impulse * ny
