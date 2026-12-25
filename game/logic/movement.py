"""The feel of the game: a fixed-step platformer body, plus the shape of a field.

This is plain Python with no rendering, so the same code runs in the game and in level-solving tools."""
import math

TILE = 16
COLUMNS, ROWS = 30, 17
STEP = 1 / 120

HALF_WIDTH = 4
HEIGHT = 13

RUN_SPEED = 128
GROUND_ACCEL = 1500
AIR_ACCEL = 1050
ICE_ACCEL = 260
GRAVITY = 1000
FALL_GRAVITY = 1180
CUT_GRAVITY = 2300       # Rising with jump released.
MAX_FALL = 300
GLIDE_FALL = 62
JUMP_SPEED = 330
HOP_SPEED = 330          # Picking a ripe crop.
COYOTE = 0.09
BUFFER = 0.11
DASH_SPEED = 370
DASH_TIME = 0.26
DASH_END_LIFT = 150
CORNER_NUDGE = 5
CRUMBLE_DELAY = 0.45

BOUNCE_SPEEDS = (0, 365, 455, 545)

SOLID_CHARS = "#SI"


class Body:
    """x is the horizontal centre and y is the soles of the feet, in world pixels."""
    __slots__ = ("x", "y", "vx", "vy", "grounded", "coyote", "buffer", "rising", "dash", "dashDirection", "facing",
                 "onIce", "crumbled", "dropping", "platform")

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.grounded = False
        self.coyote = 0.0
        self.buffer = 0.0
        self.rising = False     # True while a jump can still be cut short by letting go.
        self.dash = 0.0
        self.dashDirection = 1
        self.facing = 1
        self.onIce = False
        self.crumbled = ()      # ((column, row), time left before it falls) pairs.
        self.dropping = 0.0
        self.platform = None    # Index of the plot whose crop is being stood on.

    def Copy(self):
        other = Body.__new__(Body)
        for name in Body.__slots__:
            setattr(other, name, getattr(self, name))
        return other

    def Hop(self, speed=HOP_SPEED):
        self.vy = min(self.vy, -speed)     # Never slows a farmer who is already flying.
        self.rising = False
        self.grounded = False
        self.coyote = 0.0
        self.dash = 0.0

    def Dash(self, direction):
        self.dash = DASH_TIME
        self.dashDirection = self.facing = direction
        self.vy = 0.0
        self.grounded = False
        self.coyote = 0.0
        self.rising = False


class Mover:
    """A hazard sliding back and forth between two points, starting over with every life."""
    def __init__(self, kind, start, end, period, phase=0.0, radius=7):
        self.kind = kind
        self.start, self.end = start, end
        self.period, self.phase = period, phase
        self.radius = radius

    def PositionAt(self, time):
        blend = 0.5 - 0.5 * math.cos((time / self.period + self.phase) * math.tau)
        return (self.start[0] + (self.end[0] - self.start[0]) * blend,
                self.start[1] + (self.end[1] - self.start[1]) * blend)

    def DirectionAt(self, time):
        return 1 if math.sin((time / self.period + self.phase) * math.tau) * (self.end[0] - self.start[0]) >= 0 else -1


class Terrain:
    """The fixed part of a field. Crops add to `platforms` and `bouncers` as they grow."""
    def __init__(self, rows, movers=()):
        self.rows = [row.ljust(COLUMNS)[:COLUMNS] for row in rows]
        self.movers = list(movers)
        self.solid = [[c in SOLID_CHARS for c in row] for row in self.rows]
        self.plots = []
        self.thorns = {}
        self.grave = (40, 200)
        self.cart = (400, 200)
        for r, row in enumerate(self.rows):
            for c, char in enumerate(row):
                if char == "S":
                    self.plots.append((c, r))
                elif char in "^v<>":
                    self.thorns[(c, r)] = self._ThornRect(c, r, char)
                elif char == "G":
                    self.grave = (c * TILE + 8, (r + 1) * TILE)
                elif char == "C":
                    self.cart = (c * TILE + 8, (r + 1) * TILE)
        self.platforms = []   # (left, right, top, plot index)
        self.bouncers = []    # (left, right, top, speed, plot index)

    @staticmethod
    def _ThornRect(c, r, char):
        x, y = c * TILE, r * TILE
        if char == "^":
            return x + 3, y + 8, x + 13, y + 16
        if char == "v":
            return x + 3, y, x + 13, y + 8
        if char == "<":    # Grows from a wall on its right, pointing left.
            return x + 8, y + 3, x + 16, y + 13
        return x, y + 3, x + 8, y + 13

    def IsSolid(self, c, r):
        if c < 0 or c >= COLUMNS:
            return True
        if r < 0 or r >= ROWS:
            return False
        return self.solid[r][c]

    def TileAt(self, c, r):
        if 0 <= c < COLUMNS and 0 <= r < ROWS:
            return self.rows[r][c]
        return " "


def _Blocked(terrain, x, y):
    left, right = int((x - HALF_WIDTH) // TILE), int((x + HALF_WIDTH - 0.01) // TILE)
    top, bottom = int((y - HEIGHT) // TILE), int((y - 0.01) // TILE)
    for r in range(top, bottom + 1):
        for c in range(left, right + 1):
            if terrain.IsSolid(c, r):
                return True
    return False


def _CrumbleState(body, tile):
    for key, left in body.crumbled:
        if key == tile:
            return left
    return None


def StepBody(body, terrain, move, jumpPressed, jumpHeld, down, time, glide=False):
    """Advances one STEP. Returns a set-like string of events: j(ump) l(and) b(ounce) h(ead) d(eath) c(rumble)."""
    events = ""
    dt = STEP

    # Timers
    body.buffer = BUFFER if jumpPressed else max(0.0, body.buffer - dt)
    body.coyote = COYOTE if body.grounded else max(0.0, body.coyote - dt)
    body.dropping = max(0.0, body.dropping - dt)
    if body.crumbled:
        body.crumbled = tuple((key, left - dt) for key, left in body.crumbled)

    if move:
        body.facing = move

    # Drop through crops and planks
    if down and body.buffer > 0 and body.grounded and body.dropping <= 0 and not _OnSolid(body, terrain):
        body.dropping = 0.14
        body.buffer = body.coyote = 0.0
        body.grounded = False

    # Horizontal
    if body.dash > 0:
        body.dash -= dt
        body.vx = body.dashDirection * DASH_SPEED
        if body.dash <= 0:
            body.vx = body.dashDirection * RUN_SPEED * 1.25
            body.vy = -DASH_END_LIFT
    else:
        target = move * RUN_SPEED
        accel = (ICE_ACCEL if body.onIce else GROUND_ACCEL) if body.grounded else AIR_ACCEL
        if body.vx < target:
            body.vx = min(target, body.vx + accel * dt)
        elif body.vx > target:
            body.vx = max(target, body.vx - accel * dt)

    # Jump
    if body.buffer > 0 and body.coyote > 0 and not (down and body.dropping > 0):
        body.vy = -JUMP_SPEED
        body.buffer = body.coyote = 0.0
        body.grounded = False
        body.rising = True
        body.dash = 0.0
        events += "j"

    # Vertical
    if body.dash > 0:
        body.vy = 0.0
    else:
        if body.vy >= 0:
            gravity = FALL_GRAVITY
            body.rising = False
        else:
            gravity = CUT_GRAVITY if body.rising and not jumpHeld else GRAVITY
        body.vy = min(MAX_FALL, body.vy + gravity * dt)
        if glide and jumpHeld and body.vy > GLIDE_FALL:
            body.vy = max(GLIDE_FALL, body.vy - 2600 * dt)

    # Move sideways
    newX = body.x + body.vx * dt
    if newX != body.x:
        if _Blocked(terrain, newX, body.y):
            if body.vx > 0:
                newX = ((newX + HALF_WIDTH) // TILE) * TILE - HALF_WIDTH
            else:
                newX = ((newX - HALF_WIDTH) // TILE + 1) * TILE + HALF_WIDTH
            if _Blocked(terrain, newX, body.y):
                newX = body.x
            body.vx = 0.0
            body.dash = 0.0
        body.x = newX

    # Move vertically
    wasGrounded = body.grounded
    fallSpeed = body.vy
    oldY = body.y
    newY = oldY + body.vy * dt
    body.grounded = False
    body.platform = None
    body.onIce = False
    if body.vy < 0:
        if _Blocked(terrain, body.x, newY):
            for nudge in range(1, CORNER_NUDGE + 1):   # Slide around a corner instead of bonking on it.
                if not _Blocked(terrain, body.x + nudge, newY):
                    body.x += nudge
                    break
                if not _Blocked(terrain, body.x - nudge, newY):
                    body.x -= nudge
                    break
            else:
                newY = (int((newY - HEIGHT) // TILE) + 1) * TILE + HEIGHT
                body.vy = 0.0
                events += "h"
        body.y = newY
    else:
        landing = None
        if _Blocked(terrain, body.x, newY):
            landing = int((newY - 0.01) // TILE) * TILE
            left, right = int((body.x - HALF_WIDTH) // TILE), int((body.x + HALF_WIDTH - 0.01) // TILE)
            body.onIce = all(terrain.TileAt(c, landing // TILE) in "I " for c in (left, right))
        if body.dropping <= 0:
            left, right = body.x - HALF_WIDTH, body.x + HALF_WIDTH
            row = int(newY // TILE)
            top = row * TILE
            if oldY <= top + 0.01 <= newY + 0.02 and (landing is None or top < landing):
                for c in range(int(left // TILE), int((right - 0.01) // TILE) + 1):
                    char = terrain.TileAt(c, row)
                    if char == "=":
                        landing = top
                    elif char == "~":
                        state = _CrumbleState(body, (c, row))
                        if state is None:
                            body.crumbled += (((c, row), CRUMBLE_DELAY),)
                            events += "c"
                        if state is None or state > 0:
                            landing = top
            for x0, x1, top, plot in terrain.platforms:
                if right > x0 and left < x1 and oldY <= top + 0.01 <= newY + 0.02 and (landing is None or top <= landing):
                    landing = top
                    body.platform = plot
                    body.onIce = False
            for x0, x1, top, speed, plot in terrain.bouncers:
                if right > x0 and left < x1 and oldY <= top + 0.01 <= newY + 0.02 and (landing is None or top <= landing):
                    body.y = top
                    body.Hop(speed)
                    body.platform = plot
                    return events + "b" + _Hazards(body, terrain, time)
        if landing is not None:
            body.y = float(landing)
            body.vy = 0.0
            body.grounded = True
            if not wasGrounded and fallSpeed > 60:
                events += "l"
        else:
            body.y = newY

    return events + _Hazards(body, terrain, time)


def _OnSolid(body, terrain):
    return _Blocked(terrain, body.x, body.y + 1)


def _Hazards(body, terrain, time):
    if body.y - HEIGHT > ROWS * TILE:
        return "d"
    left, right, top, bottom = body.x - 3, body.x + 3, body.y - HEIGHT + 2, body.y
    for c in range(int(left // TILE), int(right // TILE) + 1):
        for r in range(int(top // TILE), int((bottom - 0.01) // TILE) + 1):
            rect = terrain.thorns.get((c, r))
            if rect and right > rect[0] and left < rect[2] and bottom > rect[1] and top < rect[3]:
                return "d"
    for mover in terrain.movers:
        x, y = mover.PositionAt(time)
        dx = x - max(left, min(right, x))
        dy = y - max(top, min(bottom, y))
        if dx * dx + dy * dy < mover.radius * mover.radius:
            return "d"
    return ""
