"""The ground: what it is made of, who has mown it, how balls roll on it and how beetles walk across it.
Nothing in here draws or needs a scene, so the rival and the aiming line can use the same ball as the real one."""
import heapq
import math

import pygame

from game.holes import TILE, COLUMNS, ROWS

WIDTH, HEIGHT = COLUMNS * TILE, ROWS * TILE

NONE, BLUE, RED, MOWN = 0, 1, 2, 3      # Who a cup, or a patch of short grass, belongs to
GRASS, SAND, WATER = 0, 1, 2

GROUND_CELL = 4         # Pixels per cell of the ground picture
TURF_CELL = 8           # Pixels per cell of mown grass
TURF_COLUMNS, TURF_ROWS = WIDTH // TURF_CELL, HEIGHT // TURF_CELL

# Ball physics, in pixels and seconds
STEP = 1 / 60
ROUGH_DRAG, FAIRWAY_DRAG, SAND_DRAG = 150.0, 80.0, 430.0
SLOPE_PUSH = 95.0
MIN_ROLL, MAX_ROLL = 60.0, 225.0
MIN_CHIP, MAX_CHIP = 25.0, 190.0        # How far a chip flies
LANDING_SPEED = 0.35
RUNNER_GLIDE = 0.8                      # Runner balls are slowed less
STOP_SPEED = 7.0
CUP_REACH, CUP_SPEED = 7.0, 155.0       # A faster ball skips over the cup
NEST_REACH, NEST_SPEED = 13.0, 200.0
BALL_RADIUS = 3.0
MAX_ROLL_TIME = 7.0

SLOPES = {"<": (-SLOPE_PUSH, 0), ">": (SLOPE_PUSH, 0), "^": (0, -SLOPE_PUSH), "v": (0, SLOPE_PUSH)}

# Walking cost of a tile, roughly how long it takes to cross
WALK_OWN, WALK_MOWN, WALK_ROUGH, WALK_SAND = 1.0, 1.5, 2.3, 3.6

ROLLING, RESTED, SUNK, DROWNED = "rolling", "rested", "sunk", "drowned"


class Pin:
    """Something a ball can drop into: a cup or a nest."""
    def __init__(self, x, y, reach, speed, owner, component=None):
        self.x, self.y = x, y
        self.reach, self.speed = reach, speed
        self.owner = owner
        self.component = component
        self.shut = 0.0         # Seconds until balls can drop in again


class Roll:
    """A ball in motion."""
    __slots__ = ("x", "y", "vx", "vy", "air", "airTime", "glide", "team", "state", "pin", "time", "bumps")
    def __init__(self, x, y, angle, power, chip, team, glide=1.0):
        self.x, self.y = x, y
        self.air = self.airTime = 0.0
        if chip:
            self.airTime = self.air = 0.45 + 0.55 * power
            speed = (MIN_CHIP + (MAX_CHIP - MIN_CHIP) * power) / self.airTime
        else:
            speed = MIN_ROLL + (MAX_ROLL - MIN_ROLL) * power
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.glide = glide
        self.team = team
        self.state = ROLLING
        self.pin = None         # What it dropped into
        self.time = 0.0
        self.bumps = None       # Set for one step: "land", "wall", "rock", "mushroom" or "lip"

    def Speed(self):
        return math.hypot(self.vx, self.vy)

    def Height(self):
        if self.air <= 0:
            return 0
        t = 1 - self.air / self.airTime
        return 4 * t * (1 - t) * (14 + 34 * self.airTime)

    def Slow(self, amount):
        speed = self.Speed()
        keep = max(speed - amount, 0) / speed if speed else 0
        self.vx *= keep
        self.vy *= keep


class Course:
    def __init__(self, hole):
        self.hole = hole
        picture = pygame.image.load(f"game/art/course_{hole.key}_ground.png")
        self.groundColumns, self.groundRows = picture.get_size()
        self.ground = bytearray(picture.get_at((x, y))[0] // 100 for y in range(self.groundRows) for x in range(self.groundColumns))
        self.turf = bytearray(TURF_COLUMNS * TURF_ROWS)
        self.turfVersion = 0
        self.pins : list[Pin] = []

        self.slopes = {}
        self.obstacles = []         # x, y, radius, kind
        for y, row in enumerate(hole.rows):
            for x, char in enumerate(row):
                if char in SLOPES:
                    self.slopes[(x, y)] = SLOPES[char]
                elif char == "R":
                    self.obstacles.append(((x + 0.5) * TILE, (y + 0.5) * TILE, 10.0, "rock"))
                elif char == "M":
                    self.obstacles.append(((x + 0.5) * TILE, (y + 0.5) * TILE, 10.0, "mushroom"))
        self._nearObstacles = {}    # Tile to the obstacles a ball in it could touch
        for obstacle in self.obstacles:
            tx, ty = int(obstacle[0] // TILE), int(obstacle[1] // TILE)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    self._nearObstacles.setdefault((tx + dx, ty + dy), []).append(obstacle)

        self._blocked = self._FindBlockedTiles()
        self._fields = {}
        self._fieldTime = -1.0
        self._sandy = [self.GroundAt(i % COLUMNS * TILE + 8, i // COLUMNS * TILE + 8) == SAND for i in range(COLUMNS * ROWS)]

    # ------------------------------------------------------------ Ground

    def GroundAt(self, x, y):
        cx, cy = int(x) // GROUND_CELL, int(y) // GROUND_CELL
        if 0 <= cx < self.groundColumns and 0 <= cy < self.groundRows:
            return self.ground[cy * self.groundColumns + cx]
        return GRASS

    def TurfAt(self, x, y):
        cx, cy = int(x) // TURF_CELL, int(y) // TURF_CELL
        if 0 <= cx < TURF_COLUMNS and 0 <= cy < TURF_ROWS:
            return self.turf[cy * TURF_COLUMNS + cx]
        return NONE

    def Mow(self, x, y, radius, team):
        reach = radius + 2
        for cy in range(max(int((y - reach) // TURF_CELL), 0), min(int((y + reach) // TURF_CELL) + 1, TURF_ROWS)):
            for cx in range(max(int((x - reach) // TURF_CELL), 0), min(int((x + reach) // TURF_CELL) + 1, TURF_COLUMNS)):
                px, py = (cx + 0.5) * TURF_CELL, (cy + 0.5) * TURF_CELL
                if (px - x) ** 2 + (py - y) ** 2 <= reach * reach and self.GroundAt(px, py) == GRASS:
                    self.turf[cy * TURF_COLUMNS + cx] = team
        self.turfVersion += 1

    def TurfShare(self):        # How many cells each side has mown
        return self.turf.count(BLUE), self.turf.count(RED)

    # ------------------------------------------------------------ Balls

    def StepBall(self, ball : Roll, dt=STEP):
        ball.bumps = None
        ball.time += dt
        ball.x += ball.vx * dt
        ball.y += ball.vy * dt

        # Edges of the course
        if ball.x < BALL_RADIUS or ball.x > WIDTH - BALL_RADIUS:
            ball.x = min(max(ball.x, BALL_RADIUS), WIDTH - BALL_RADIUS)
            ball.vx *= -0.6
            ball.bumps = "wall"
        if ball.y < BALL_RADIUS or ball.y > HEIGHT - BALL_RADIUS:
            ball.y = min(max(ball.y, BALL_RADIUS), HEIGHT - BALL_RADIUS)
            ball.vy *= -0.6
            ball.bumps = "wall"

        if ball.air > 0:
            ball.air -= dt
            if ball.air > 0:
                return
            ball.air = 0.0
            ball.vx *= LANDING_SPEED
            ball.vy *= LANDING_SPEED
            ball.bumps = "land"

        x, y = ball.x, ball.y
        tile = (int(x) // TILE, int(y) // TILE)
        for ox, oy, radius, kind in self._nearObstacles.get(tile, ()):
            dx, dy = x - ox, y - oy
            distance = math.hypot(dx, dy)
            if distance >= radius + BALL_RADIUS:
                continue
            nx, ny = (dx / distance, dy / distance) if distance > 0.01 else (0.0, -1.0)
            ball.x, ball.y = ox + nx * (radius + BALL_RADIUS), oy + ny * (radius + BALL_RADIUS)
            into = ball.vx * nx + ball.vy * ny
            if into < 0:
                ball.vx -= 2 * into * nx
                ball.vy -= 2 * into * ny
            speed = ball.Speed()
            wanted = min(max(speed * 1.2, 150.0), 250.0) if kind == "mushroom" else speed * 0.7
            if speed > 0.01:
                ball.vx *= wanted / speed
                ball.vy *= wanted / speed
            ball.bumps = kind
            x, y = ball.x, ball.y

        ground = self.GroundAt(x, y)
        if ground == WATER:
            ball.state = DROWNED
            return

        speed = ball.Speed()
        for pin in self.pins:
            if pin.owner == ball.team or pin.shut > 0:
                continue
            distance = math.hypot(x - pin.x, y - pin.y)
            if distance < pin.reach:
                if speed < pin.speed:
                    ball.state = SUNK
                    ball.pin = pin
                    ball.x, ball.y = pin.x, pin.y
                    return
                if ball.bumps is None:
                    ball.bumps = "lip"

        if ground == SAND:
            drag = SAND_DRAG
        elif self.TurfAt(x, y):
            drag = FAIRWAY_DRAG
        else:
            drag = ROUGH_DRAG
        drag *= ball.glide
        push = self.slopes.get(tile)
        if push:
            ball.vx += push[0] * dt
            ball.vy += push[1] * dt
            speed = ball.Speed()
        ball.Slow(drag * dt)
        if speed < STOP_SPEED and (not push or drag >= SLOPE_PUSH) or ball.time > MAX_ROLL_TIME:
            ball.state = RESTED

    def Simulate(self, x, y, angle, power, chip, team, glide=1.0, blockers=()):
        """Plays out a shot. Returns the finished ball and the points it passed, as (x, y, height)."""
        ball = Roll(x, y, angle, power, chip, team, glide)
        points = []
        waiting = list(blockers)
        count = 0
        while ball.state == ROLLING:
            self.StepBall(ball)
            if waiting and ball.air <= 0:
                for blocker in waiting:
                    if abs(blocker[0] - ball.x) < 8 and abs(blocker[1] - ball.y) < 8:
                        ball.Slow(BLOCK_SLOW)
                        waiting.remove(blocker)
                        break
            if count % 3 == 0:
                points.append((ball.x, ball.y, ball.Height()))
            count += 1
        points.append((ball.x, ball.y, 0))
        return ball, points

    # ------------------------------------------------------------ Walking

    def _FindBlockedTiles(self):
        blocked = bytearray(COLUMNS * ROWS)
        for ty in range(ROWS):
            for tx in range(COLUMNS):
                wet = sum(self.GroundAt(tx * TILE + dx, ty * TILE + dy) == WATER for dx in (2, 6, 10, 14) for dy in (2, 6, 10, 14))
                if wet > 4:
                    blocked[ty * COLUMNS + tx] = 1
        for x, y, _, _ in self.obstacles:
            blocked[int(y // TILE) * COLUMNS + int(x // TILE)] = 1
        return blocked

    def IsClear(self, x0, y0, x1, y1):
        """Whether a beetle could walk straight from one point to the other."""
        steps = int(math.hypot(x1 - x0, y1 - y0) // 7) + 1
        for i in range(1, steps + 1):
            x, y = x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps
            if self._blocked[int(y // TILE) * COLUMNS + int(x // TILE)]:
                return False
        return True

    def IsWalkable(self, x, y):
        if not (4 <= x < WIDTH - 4 and 4 <= y < HEIGHT - 4):
            return False
        return self.GroundAt(x, y) != WATER

    def Reachable(self, x, y):
        """The nearest point to x, y that beetles can stand on."""
        tx, ty = min(max(int(x // TILE), 0), COLUMNS - 1), min(max(int(y // TILE), 0), ROWS - 1)
        if not self._blocked[ty * COLUMNS + tx]:
            return min(max(x, 6), WIDTH - 6), min(max(y, 6), HEIGHT - 6)
        best = min((i for i in range(COLUMNS * ROWS) if not self._blocked[i]),
                   key=lambda i: (i % COLUMNS - tx) ** 2 + (i // COLUMNS - ty) ** 2)
        return (best % COLUMNS + 0.5) * TILE, (best // COLUMNS + 0.5) * TILE

    def Field(self, goalX, goalY, team, now):
        """For every tile, the next tile on the quickest way to the goal. Refreshed now and then, as mowing changes it."""
        goal = int(goalY // TILE) * COLUMNS + int(goalX // TILE)
        cached = self._fields.get((goal, team))
        # At most one refresh per frame, to spread the work
        if cached and (cached[0] == self.turfVersion or now - cached[1] < 2.5 or now == self._fieldTime):
            return cached[2]
        self._fieldTime = now

        costs = []
        turf = self.turf
        price = [WALK_ROUGH / 4] * 4
        price[team], price[MOWN] = WALK_OWN / 4, WALK_MOWN / 4
        for i in range(COLUMNS * ROWS):
            if self._blocked[i]:
                costs.append(0)
            elif self._sandy[i]:
                costs.append(WALK_SAND)
            else:                   # Four cells of turf to a tile
                cell = i // COLUMNS * 2 * TURF_COLUMNS + i % COLUMNS * 2
                costs.append(price[turf[cell]] + price[turf[cell + 1]] + price[turf[cell + TURF_COLUMNS]] + price[turf[cell + TURF_COLUMNS + 1]])

        nextTile = [-1] * (COLUMNS * ROWS)
        distance = [1e9] * (COLUMNS * ROWS)
        distance[goal] = 0
        queue = [(0, goal)]
        while queue:
            d, i = heapq.heappop(queue)
            if d > distance[i]:
                continue
            tx, ty = i % COLUMNS, i // COLUMNS
            for dx, dy, length in _NEIGHBOURS:
                nx, ny = tx + dx, ty + dy
                if not (0 <= nx < COLUMNS and 0 <= ny < ROWS):
                    continue
                j = ny * COLUMNS + nx
                if not costs[j] or (dx and dy and (not costs[ty * COLUMNS + nx] or not costs[ny * COLUMNS + tx])):
                    continue
                total = d + costs[j] * length
                if total < distance[j]:
                    distance[j] = total
                    nextTile[j] = i
                    heapq.heappush(queue, (total, j))
        if len(self._fields) > 24:
            self._fields.pop(min(self._fields, key=lambda key: self._fields[key][1]))
        self._fields[(goal, team)] = (self.turfVersion, now, nextTile)
        return nextTile


BLOCK_SLOW = 45.0       # Speed a ball loses to each enemy beetle it bowls over
_NEIGHBOURS = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.42), (1, -1, 1.42), (-1, 1, 1.42), (-1, -1, 1.42)]
