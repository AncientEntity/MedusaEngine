import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.components.stitchcomponents import NeedleComponent
from game.constants import CORAL, CREAM, HALF_HEIGHT, HALF_WIDTH, INK, PINK, RENDER_SCALE, WHITE
from game.geometry import DirectionTo, PolygonArea, SegmentIntersection

STEP = 3                # Distance between points on the trail
DASH_SPEED = 340
DASH_SECONDS = 0.16
CLOSE_DISTANCE = 7      # Nearly touching the loose end of the thread counts as closing the loop
MIN_LOOP_AREA = 110


class NeedleSystem(EntitySystem):
    """Moves the needle, trails thread behind it, and notices when the thread crosses itself."""
    def __init__(self):
        super().__init__([NeedleComponent])
        self.useMouse = True
        self.canDash = True
        self.frozen = False             # For cutscenes
        self.threadLength = None        # Overrides the run's thread length, for the menus
        self._lastMouse = None
        self._mouseWasDown = True       # So that the click that opened this scene is not also a dash

    # ------------------------------------------------------------ input
    @staticmethod
    def MouseWorldPosition():
        x, y = pygame.mouse.get_pos()
        return x / RENDER_SCALE - HALF_WIDTH, y / RENDER_SCALE - HALF_HEIGHT

    def ReadSteering(self, needle):
        """(direction x, direction y, throttle 0 to 1)"""
        keyX = (Input.ActionPressed("right") or Input.KeyPressed(pygame.K_RIGHT)) - \
               (Input.ActionPressed("left") or Input.KeyPressed(pygame.K_LEFT))
        keyY = (Input.ActionPressed("down") or Input.KeyPressed(pygame.K_DOWN)) - \
               (Input.ActionPressed("up") or Input.KeyPressed(pygame.K_UP))
        mouse = pygame.mouse.get_pos()
        if self._lastMouse is not None and math.dist(mouse, self._lastMouse) > 2:
            self.useMouse = True
        self._lastMouse = mouse
        if keyX or keyY:
            self.useMouse = False
            length = math.hypot(keyX, keyY)
            return keyX / length, keyY / length, 1.0
        if not self.useMouse:
            return 0.0, 0.0, 0.0
        x, y, distance = DirectionTo(needle.parentEntity.position, self.MouseWorldPosition())
        return x, y, min(1.0, distance / 9) if distance > 1.5 else 0.0

    def DashPressed(self):
        down = Input.MouseButtonPressed(0)
        clicked = down and not self._mouseWasDown
        self._mouseWasDown = down
        return clicked or Input.ActionDown("dash")

    # ------------------------------------------------------------ update
    def Update(self, currentScene : Scene):
        dashPressed = self.DashPressed()
        for needle in currentScene.components[NeedleComponent]:
            if currentScene.dt > 0 and not self.frozen:
                self.Move(currentScene, needle, currentScene.dt, dashPressed and self.canDash)
            self.Draw(currentScene, needle)

    def Move(self, scene, needle, dt, dashPressed):
        run = scene.run
        position = needle.parentEntity.position
        for timer in ("dashTime", "dashCooldown", "stunTime", "safeTime", "steelTime"):
            setattr(needle, timer, max(0.0, getattr(needle, timer) - dt))

        x, y, throttle = self.ReadSteering(needle)
        if dashPressed and needle.dashCooldown <= 0 and needle.stunTime <= 0:
            needle.dashTime = DASH_SECONDS
            needle.dashCooldown = run.dashCooldown
            if throttle > 0:
                needle.direction = (x, y)
            scene.sound.Play("dash", 0.5)
            scene.fx.Burst(position, CREAM, 5, 40)

        if needle.stunTime > 0:
            needle.velocity = [v * math.exp(-5 * dt) for v in needle.velocity]
        elif needle.dashTime > 0:
            needle.velocity = [needle.direction[0] * DASH_SPEED, needle.direction[1] * DASH_SPEED]
        else:
            blend = 1 - math.exp(-15 * dt)
            for axis, target in ((0, x), (1, y)):
                needle.velocity[axis] += (target * throttle * run.needleSpeed - needle.velocity[axis]) * blend
        speed = math.hypot(*needle.velocity)
        if speed > 8 and needle.stunTime <= 0:
            needle.direction = (needle.velocity[0] / speed, needle.velocity[1] / speed)

        # Walk there in small steps, so that a dash or a slow frame still leaves a smooth trail.
        steps = max(1, math.ceil(speed * dt / STEP))
        for _ in range(steps):
            position[0] = max(4 - HALF_WIDTH, min(HALF_WIDTH - 4, position[0] + needle.velocity[0] * dt / steps))
            position[1] = max(4 - HALF_HEIGHT, min(HALF_HEIGHT - 4, position[1] + needle.velocity[1] * dt / steps))
            if self.ExtendTrail(scene, needle, (position[0], position[1])):
                break
        self.TrimTrail(needle, self.threadLength or run.threadLength)

    # ------------------------------------------------------------ thread
    def ExtendTrail(self, scene, needle, point):
        """Returns True if that closed a loop."""
        trail = needle.trail
        if not trail:
            trail.append(point)
            return False
        distance = math.dist(trail[-1], point)
        if distance < STEP * 0.95:
            return False
        trail.append(point)
        needle.trailLength += distance

        a, b = trail[-2], trail[-1]
        for i in range(len(trail) - 4, 0, -1):
            crossing = SegmentIntersection(a, b, trail[i - 1], trail[i])
            if crossing:
                return self.TryClose(scene, needle, [crossing] + trail[i:-1])
        if needle.trailLength > 50 and math.dist(point, trail[0]) < CLOSE_DISTANCE:
            return self.TryClose(scene, needle, trail[:])
        return False

    def TryClose(self, scene, needle, polygon):
        if len(polygon) < 4 or PolygonArea(polygon) < MIN_LOOP_AREA:
            return False
        self.DropThread(needle)
        scene.loops.CloseLoop(scene, polygon)
        return True

    def TrimTrail(self, needle, maxLength):
        while needle.trailLength > maxLength and len(needle.trail) > 1:
            self._PopOldest(needle)

    @staticmethod
    def _PopOldest(needle):
        length = math.dist(needle.trail[0], needle.trail[1])
        needle.trail.pop(0)
        needle.trailLength -= length
        needle.trailStart += length

    def DropThread(self, needle):
        needle.trail = [tuple(needle.parentEntity.position)]
        needle.trailLength = 0.0
        needle.trailStart = 0.0

    def CutThread(self, scene, needle, index):
        """Loses the thread from the loose end up to the given point."""
        for point in needle.trail[:index:3]:
            scene.fx.Fluff(point, CORAL)
        for _ in range(min(index, len(needle.trail) - 1)):
            self._PopOldest(needle)

    def Snag(self, scene, needle, awayFrom):
        """The needle ran into something. It loses its thread and bounces off."""
        for point in needle.trail[::3]:
            scene.fx.Fluff(point, CORAL)
        self.DropThread(needle)
        x, y, _ = DirectionTo(awayFrom, needle.parentEntity.position)
        needle.velocity = [x * 150, y * 150]
        needle.stunTime = 0.3
        needle.safeTime = 1.0
        scene.sound.Play("snag", 0.8)
        scene.fx.Shake(2)

    # ------------------------------------------------------------ drawing
    def Draw(self, scene, needle):
        fx = scene.fx
        x, y = needle.parentEntity.position
        dx, dy = needle.direction
        eye = (x - dx * 6, y - dy * 6)
        tip = (x + dx * 8, y + dy * 8)

        points = [fx.ToCanvas(p) for p in needle.trail]
        if len(points) >= 2:
            points[-1] = fx.ToCanvas(eye) if math.dist(needle.trail[-1], (x, y)) < 8 else points[-1]
            bright = PINK if scene.run.yarnTime > 0 else CORAL
            pygame.draw.lines(fx.under, INK + (90,), False, [(p[0] + 1, p[1] + 2) for p in points], 3)
            pygame.draw.lines(fx.under, INK, False, points, 4)
            pygame.draw.lines(fx.under, bright, False, points, 2)
            travelled = needle.trailStart
            for i in range(1, len(points)):
                travelled += math.dist(needle.trail[i - 1], needle.trail[i])
                if int(travelled / STEP) % 3 == 0:
                    pygame.draw.line(fx.under, CREAM, points[i - 1], points[i], 2)
            # The loose end, which is also a place to close a loop on.
            if needle.trailLength > 50:
                pygame.draw.circle(fx.under, INK, points[0], 4)
                pygame.draw.circle(fx.under, MixPulse(scene.time, bright), points[0], 2)

        if needle.safeTime > 0 and int(scene.time * 20) % 2:
            return
        shaft = WHITE if needle.dashTime > 0 or needle.dashCooldown <= 0 else (178, 182, 214)
        start, end = fx.ToCanvas(eye), fx.ToCanvas(tip)
        pygame.draw.line(fx.over, INK, start, end, 5)
        pygame.draw.circle(fx.over, INK, start, 4)
        pygame.draw.line(fx.over, shaft, start, end, 2)
        pygame.draw.circle(fx.over, shaft, start, 3)
        pygame.draw.circle(fx.over, INK, start, 1)


def MixPulse(time, color):
    return CREAM if int(time * 5) % 2 else color
