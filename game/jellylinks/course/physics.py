"""Moves the ball around a course. Has no rendering or input, so the aiming guide and the hole solver use it too."""
import math

from game.jellylinks.components.ballcomponent import BALL_LOST, BALL_MOVING, BALL_RADIUS, BALL_REST, BALL_SUNK
from game.jellylinks.components.actorcomponent import ENEMY_POWERS
from game.jellylinks.course.coursemap import LEVEL, NO_GROUND

STEP = 1 / 120
GRAVITY = 9.0
SLOPE_PULL = 7.4
WALL_BOUNCE = 0.72
GROUND_BOUNCE = 0.5
PERFECT_BOUNCE = 0.92
MAX_SPEED = 9.0
MAX_SHOT_TIME = 25.0

ROLL_FRICTION = {"grass": 1.55, "sand": 7.0, "ice": 0.22, "hazard": 1.5, "spring": 1.5, "current": 1.2, "boost": 0.5}

# name, angle in degrees, top speed
SHOTS = (("Roll", 0, 6.6), ("Chip", 42, 6.5), ("Lob", 64, 7.2))
MIN_POWER = 0.12

POWER_TIMES = {"spike": 60.0, "puff": 1.7, "dash": 0.75, "anchor": 60.0, "whirl": 2.6}


def Launch(ball, angle, shotIndex, power, curve=0, topSpin=0):
    _, loft, topSpeed = SHOTS[shotIndex]
    speed = topSpeed * (MIN_POWER + (1 - MIN_POWER) * power)
    flat = speed * math.cos(math.radians(loft))
    ball.vx, ball.vy = math.cos(angle) * flat, math.sin(angle) * flat
    ball.vz = speed * math.sin(math.radians(loft))
    ball.grounded = loft == 0
    ball.curve, ball.topSpin = curve, topSpin if loft else 0
    ball.state = BALL_MOVING
    ball.shotTime = ball.slowTime = 0.0
    ball.powerUsed = False
    ball.activePower = None
    ball.heading = angle
    ball.portalLock = None
    ball.lostReason = None


def ActivatePower(ball, events):
    if ball.power is None or ball.powerUsed or ball.state != BALL_MOVING:
        return False
    ball.powerUsed = True
    ball.activePower = ball.power
    ball.powerTime = POWER_TIMES[ball.power]
    if ball.power == "puff":
        ball.vz = max(ball.vz, 3.4)
        ball.grounded = False
    elif ball.power == "dash":
        ball.vx, ball.vy = math.cos(ball.heading) * 7.5, math.sin(ball.heading) * 7.5
        ball.vz = 0.0
    elif ball.power == "anchor":
        ball.vx = ball.vy = 0.0
        ball.vz = -8.0 if not ball.grounded else 0.0
        if ball.grounded:
            events.append(("slam", ball.Position()))
            ball.activePower = None
    events.append(("power", ball.power))
    return True


def _Reflect(ball, nx, ny, bounce, events, name="wall"):
    into = ball.vx * nx + ball.vy * ny
    if into >= 0:
        return
    ball.vx -= (1 + bounce) * into * nx
    ball.vy -= (1 + bounce) * into * ny
    ball.curve = 0
    if ball.activePower == "spike":
        ball.vx = ball.vy = 0.0
    if -into > 0.35:
        events.append((name, -into))


def _CollideWalls(course, ball, events):
    tile = course.TileAt(ball.x, ball.y)
    if tile is None:
        return
    r = BALL_RADIUS
    fx, fy = ball.x - tile.x, ball.y - tile.y
    blockedX = blockedY = False
    if fx > 1 - r and course.BlocksAcross(tile, "e", ball.x, ball.y, ball.z):
        ball.x = tile.x + 1 - r
        blockedX = True
        _Reflect(ball, -1, 0, WALL_BOUNCE, events)
    elif fx < r and course.BlocksAcross(tile, "w", ball.x, ball.y, ball.z):
        ball.x = tile.x + r
        blockedX = True
        _Reflect(ball, 1, 0, WALL_BOUNCE, events)
    if fy > 1 - r and course.BlocksAcross(tile, "s", ball.x, ball.y, ball.z):
        ball.y = tile.y + 1 - r
        blockedY = True
        _Reflect(ball, 0, -1, WALL_BOUNCE, events)
    elif fy < r and course.BlocksAcross(tile, "n", ball.x, ball.y, ball.z):
        ball.y = tile.y + r
        blockedY = True
        _Reflect(ball, 0, 1, WALL_BOUNCE, events)

    # Outside corners of a wall that is only diagonally next to us
    if not blockedX and not blockedY:
        sideX = 1 if fx > 0.5 else -1
        sideY = 1 if fy > 0.5 else -1
        cornerX = tile.x + (1 if sideX > 0 else 0)
        cornerY = tile.y + (1 if sideY > 0 else 0)
        offX, offY = ball.x - cornerX, ball.y - cornerY
        distance = math.hypot(offX, offY)
        if 0.0001 < distance < r:
            diagonal = course.tiles.get((tile.x + sideX, tile.y + sideY))
            if diagonal and course.TileHeightNear(diagonal, ball.x, ball.y) > ball.z + 0.1:
                nx, ny = offX / distance, offY / distance
                ball.x, ball.y = cornerX + nx * r, cornerY + ny * r
                _Reflect(ball, nx, ny, WALL_BOUNCE, events)


def _Lose(ball, reason, events):
    ball.state = BALL_LOST
    ball.lostReason = reason
    events.append(("lost", reason))


def _Land(course, ball, tile, ground, events):
    """The ball came down onto the ground while in the air."""
    fx, fy = ball.x - tile.x, ball.y - tile.y
    gx, gy = tile.GradientAt(fx, fy)
    ball.z = ground
    if tile.surface == "hazard" and not course.IsGateUp(tile) and ball.activePower != "dash":
        _Lose(ball, "hazard", events)
        return
    if ball.activePower == "anchor":
        ball.vx = ball.vy = ball.vz = 0.0
        ball.grounded = True
        ball.activePower = None
        events.append(("slam", ball.Position()))
        return
    if ball.activePower == "spike":
        ball.vx = ball.vy = ball.vz = 0.0
        ball.grounded = True
        events.append(("stick", ball.Position()))
        return
    if ball.activePower == "puff":
        ball.activePower = None

    # Bounce along the surface normal
    length = math.sqrt(1 + gx * gx + gy * gy)
    nx, ny, nz = -gx / length, -gy / length, 1 / length
    into = ball.vx * nx + ball.vy * ny + ball.vz * nz
    perfect = ball.bounceBoost > 0 and into < -1.0
    bounce = PERFECT_BOUNCE if perfect else 0.08 if tile.surface == "sand" else GROUND_BOUNCE
    if into < 0:
        if -into * bounce < 0.75:
            bounce = 0.0
        ball.vx -= (1 + bounce) * into * nx
        ball.vy -= (1 + bounce) * into * ny
        ball.vz -= (1 + bounce) * into * nz
        grip = 0.45 if tile.surface == "sand" else 0.97 if tile.surface == "ice" else 0.86
        if perfect:
            grip = 1.0
        ball.vx *= grip
        ball.vy *= grip
        if -into > 0.8:
            events.append(("perfect" if perfect else "bounce", -into))
    if perfect:
        ball.bounceBoost = 0.0
    if ball.topSpin and tile.surface != "ice":
        ball.vx += math.cos(ball.heading) * ball.topSpin * 0.75
        ball.vy += math.sin(ball.heading) * ball.topSpin * 0.75
        ball.topSpin = 0
    if bounce == 0.0:
        ball.grounded = True
        ball.vz = 0.0


def _OnGround(course, ball, tile, events, dt):
    """Friction, slopes and special surfaces. Returns True if the ball should come to rest."""
    gx, gy = tile.GradientAt(ball.x - tile.x, ball.y - tile.y)
    surface = "grass" if course.IsGateUp(tile) else tile.surface
    dashing = ball.activePower == "dash"
    speed = math.hypot(ball.vx, ball.vy)

    if ball.activePower == "spike":
        ball.vx = ball.vy = 0.0
        events.append(("stick", ball.Position()))
        return True
    if surface == "hazard" and not dashing:
        _Lose(ball, "hazard", events)
        return False
    if surface == "spring" and not dashing:
        ball.vz = 6.0
        ball.grounded = False
        events.append(("spring", (tile.x, tile.y)))
        return False
    if surface == "boost":
        if speed < 6.9 or ball.vx * tile.direction[0] + ball.vy * tile.direction[1] < 6.5:
            events.append(("boost", (tile.x, tile.y)))
        # Pull towards the middle of the strip, so chains of boosters are reliable
        across = tile.y + 0.5 - ball.y if tile.direction[0] else tile.x + 0.5 - ball.x
        ball.vx = tile.direction[0] * 7.0 + (across * 4 if tile.direction[1] else 0)
        ball.vy = tile.direction[1] * 7.0 + (across * 4 if tile.direction[0] else 0)
        return False
    if surface == "current":
        ball.vx += tile.direction[0] * 5.5 * dt
        ball.vy += tile.direction[1] * 5.5 * dt

    if not dashing:
        ball.vx -= gx * SLOPE_PULL * dt
        ball.vy -= gy * SLOPE_PULL * dt
        speed = math.hypot(ball.vx, ball.vy)
        if ball.curve and speed > 0.8:
            turn = ball.curve * 0.24 * dt
            ball.vx, ball.vy = (ball.vx * math.cos(turn) - ball.vy * math.sin(turn),
                                ball.vx * math.sin(turn) + ball.vy * math.cos(turn))
        friction = (ROLL_FRICTION[surface] + speed * 0.12) * dt
        if ball.activePower == "whirl":
            friction = 0.0
        resting = surface != "current" and math.hypot(gx, gy) < 0.03
        if speed <= friction or (resting and speed < 0.07):
            if resting:
                return True
        else:
            ball.vx -= ball.vx / speed * friction
            ball.vy -= ball.vy / speed * friction
    return False


def _TouchActors(course, ball, actors, events):
    for actor in actors:
        if not actor.active:
            continue
        offX, offY = ball.x - actor.x, ball.y - actor.y
        reach = actor.radius + BALL_RADIUS
        if offX * offX + offY * offY > reach * reach:
            if ball.portalLock is actor:
                ball.portalLock = None
            continue
        if ball.z > actor.z + actor.height or ball.z + BALL_RADIUS * 2 < actor.z:
            continue
        kind = actor.kind
        if kind == "hole":
            if math.hypot(offX, offY) < actor.radius + 0.06:
                ball.state = BALL_SUNK
                ball.x, ball.y, ball.z = actor.x, actor.y, actor.z
                events.append(("sunk", actor))
                return
        elif actor.IsEnemy():
            DefeatEnemy(ball, actor, actors, events)
        elif kind == "pearl":
            actor.active = False
            events.append(("pearl", actor))
        elif kind == "switch":
            if ball.grounded or ball.z - actor.z < 0.15:
                if not course.openGates:
                    course.openGates = True
                    events.append(("switch", actor))
        elif kind in ("bumper", "coral"):
            distance = math.hypot(offX, offY) or 0.001
            nx, ny = offX / distance, offY / distance
            ball.x, ball.y = actor.x + nx * reach, actor.y + ny * reach
            if kind == "coral":
                _Reflect(ball, nx, ny, 0.6, events)
            elif ball.vx * nx + ball.vy * ny < 0:
                _Reflect(ball, nx, ny, 1.0, events, "bumper")
                speed = math.hypot(ball.vx, ball.vy) or 0.001
                target = max(4.6, min(7.0, speed * 1.1))
                if ball.activePower != "spike":
                    ball.vx, ball.vy = ball.vx / speed * target, ball.vy / speed * target
                actor.hitTime = ball.shotTime
                events.append(("bumperhit", actor))
        elif kind == "portal" and ball.portalLock is None:
            for other in actors:
                if other.kind == "portal" and other is not actor and other.group == actor.group:
                    events.append(("portal", actor, other))
                    ball.x, ball.y, ball.z = other.x, other.y, other.z + max(0.0, ball.z - actor.z)
                    ball.portalLock = other
                    return


def DefeatEnemy(ball, enemy, actors, events):
    enemy.active = False
    power = ENEMY_POWERS.get(enemy.kind)
    if power:
        ball.power = power
        if ball.activePower not in (None, power):
            ball.activePower = None
        ball.powerUsed = False
    events.append(("defeat", enemy, power))
    OpenHole(actors, events)


def OpenHole(actors, events):
    """The last enemy standing turns into the hole."""
    remaining = [actor for actor in actors if actor.active and actor.IsEnemy()]
    if len(remaining) != 1 or any(actor.kind == "hole" for actor in actors):
        return
    last = remaining[0]
    last.kind = "hole"
    last.patrol = None
    last.radius, last.height = 0.34, 0.45
    events.append(("holeopen", last))


def StepBall(course, ball, actors, events, dt=STEP, steer=0):
    if ball.state != BALL_MOVING:
        return
    ball.shotTime += dt
    ball.bounceBoost = max(0.0, ball.bounceBoost - dt)
    if ball.activePower:
        ball.powerTime -= dt
        if ball.powerTime <= 0:
            ball.activePower = None

    if ball.activePower == "whirl":
        turn = steer * 3.0 * dt
        speed = max(3.6, math.hypot(ball.vx, ball.vy))
        angle = math.atan2(ball.vy, ball.vx) + turn
        ball.vx, ball.vy = math.cos(angle) * speed, math.sin(angle) * speed

    speed = math.hypot(ball.vx, ball.vy)
    if speed > MAX_SPEED:
        ball.vx, ball.vy = ball.vx * MAX_SPEED / speed, ball.vy * MAX_SPEED / speed

    dashing = ball.activePower == "dash"
    startTile = course.TileAt(ball.x, ball.y)
    if ball.grounded and startTile:
        gx, gy = startTile.GradientAt(ball.x - startTile.x, ball.y - startTile.y)
        ball.vz = max(-4.0, ball.vx * gx + ball.vy * gy)
    elif not dashing:
        gravity = GRAVITY
        if ball.activePower == "puff" and ball.vz < 0.6:
            gravity = 1.6
        elif ball.activePower == "spike":
            gravity = GRAVITY * 2.5
            ball.vx *= 1 - 10 * dt
            ball.vy *= 1 - 10 * dt
        ball.vz -= gravity * dt
        if ball.curve:
            turn = ball.curve * 0.1 * dt
            ball.vx, ball.vy = (ball.vx * math.cos(turn) - ball.vy * math.sin(turn),
                                ball.vx * math.sin(turn) + ball.vy * math.cos(turn))

    ball.x += ball.vx * dt
    ball.y += ball.vy * dt
    _CollideWalls(course, ball, events)

    tile = course.TileAt(ball.x, ball.y)
    ground = course.HeightAt(ball.x, ball.y) if tile else NO_GROUND
    if ball.grounded:
        # Leave the ground over a drop, or at the top of a slope when going fast
        predicted = ball.z + ball.vz * dt - 0.5 * GRAVITY * dt * dt
        if predicted > ground + 0.02 and not (dashing and ground > ball.z - 0.05):
            ball.grounded = False
            ball.z = predicted
        else:
            ball.z = ground
    else:
        wasBelow = ball.z < ground - 0.3
        ball.z += ball.vz * dt
        if wasBelow:
            # Came at an island from below its edge, so this is a wall and not the floor
            ball.x -= ball.vx * dt * 2
            ball.y -= ball.vy * dt * 2
            ball.vx, ball.vy = -ball.vx * 0.4, -ball.vy * 0.4
        elif ball.z <= ground:
            _Land(course, ball, tile, ground, events)

    if ball.state != BALL_MOVING:
        return
    if ball.z < -1.6:
        _Lose(ball, "fall", events)
        return

    if ball.vx or ball.vy:
        ball.heading = math.atan2(ball.vy, ball.vx)
        ball.rollAngle += math.hypot(ball.vx, ball.vy) * dt / BALL_RADIUS

    shouldRest = ball.grounded and tile is not None and _OnGround(course, ball, tile, events, dt)
    if ball.state != BALL_MOVING:
        return
    _TouchActors(course, ball, actors, events)
    if ball.state != BALL_MOVING:
        return
    if shouldRest:
        ball.vx = ball.vy = ball.vz = 0.0
        ball.activePower = None
        ball.state = BALL_REST
        events.append(("rest", None))
    elif ball.shotTime > MAX_SHOT_TIME:
        _Lose(ball, "time", events)
