import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game import assets
from game.components.battlecomponents import BeetleComponent
from game.course import BLUE, WIDTH, HEIGHT
from game.holes import BALL_ORDER
from game.systems.ballsystem import COSTS, BALL_NAMES, Glide
from game.systems.rivalsystem import SendBeetles
from game.systems.soundsystem import SoundSystem

GRAB = 17               # How close to a tee a swing has to start
DRAG_MIN, DRAG_MAX = 10, 95
TOP, BOTTOM = -24, 336  # Where the screen ends, in course coordinates
KEYS = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]


def FullPull(tee, angle):
    """How far to drag for a full swing. Near the edge of the screen there is less room, so less is needed."""
    backX, backY = -math.cos(angle), -math.sin(angle)
    room = DRAG_MAX
    if abs(backX) > 0.001:
        room = min(room, ((WIDTH if backX > 0 else 0) - tee[0]) / backX - 4)
    if abs(backY) > 0.001:
        room = min(room, ((BOTTOM if backY > 0 else TOP) - tee[1]) / backY - 4)
    return max(room, 32)


class PlayerSystem(EntitySystem):
    """Mouse and keyboard. Left drag from a tee swings, left drag elsewhere selects, right click sends beetles."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.mouse = (0, 0)         # On the course
        self.left = self.right = False
        self.tee = None             # Where the current swing starts
        self.hoverTee = None
        self.angle = self.power = 0.0
        self.path = None            # What the aiming line shows
        self.outcome = None
        self.box = None             # Corner where a selection started
        self.order = None           # [x, y, seconds left] of the last order, for its marker
        self.ordered = 0            # How many orders were given, for the tutorial
        self.sinceDeny = 1.0
        self.hoverCard = None       # Set by HudSystem

    def Update(self, currentScene : Scene):
        renderer = RenderingSystem.instance
        self.mouse = (renderer.screenMousePosition[0] + currentScene.effects.home[0], renderer.screenMousePosition[1] + currentScene.effects.home[1])
        left, right = Input.MouseButtonPressed(0), Input.MouseButtonPressed(2)
        leftDown, leftUp, rightDown = left and not self.left, self.left and not left, right and not self.right
        self.left, self.right = left, right
        scroll, Input.scroll = Input.scroll, 0      # The engine never clears it
        me = currentScene.commanders[BLUE]
        self.sinceDeny += self.game.deltaTime
        if self.order:
            self.order[2] -= self.game.deltaTime
            if self.order[2] <= 0:
                self.order = None

        if currentScene.paused or currentScene.phase != "play":
            self.Cancel(me)
            self.box = None
            return

        # Which ball, and how to hit it
        for i, key in enumerate(KEYS):
            if Input.KeyDown(key):
                self.Pick(currentScene, i)
        if Input.KeyDown(pygame.K_q) or Input.KeyDown(pygame.K_TAB) or scroll:
            self.FlipClub(currentScene)
        if Input.KeyDown(pygame.K_SPACE):
            self.SelectAll(currentScene)

        onCourse = 0 <= self.mouse[1] < HEIGHT
        self.hoverTee = self.FindTee(currentScene) if onCourse and not self.tee and not self.box else None
        if leftDown and onCourse:
            if self.hoverTee:
                self.tee = self.hoverTee
                me.tee = self.tee
            else:
                self.box = self.mouse
        elif leftDown and self.hoverCard is not None:
            if self.hoverCard == "club":
                self.FlipClub(currentScene)
            else:
                self.Pick(currentScene, self.hoverCard)

        if self.tee:
            self.Aim(currentScene, me)
            if rightDown or Input.KeyDown(pygame.K_c):
                self.Cancel(me)
            elif leftUp:
                if self.power is not None:
                    self.Swing(currentScene, me)
                self.Cancel(me)
        elif self.box:
            if leftUp:
                self.Select(currentScene)
                self.box = None
        elif rightDown and onCourse:
            self.Send(currentScene)

    def Cancel(self, me):
        self.tee = self.path = None
        me.pull = 0.0

    def Pick(self, scene, index):
        kind = BALL_ORDER[index]
        if kind not in scene.hole.balls:
            SoundSystem.Play("deny", 0.6)
            return
        scene.commanders[BLUE].kind = kind
        SoundSystem.Play("select", 0.6)

    def FlipClub(self, scene):
        me = scene.commanders[BLUE]
        me.chip = not me.chip
        SoundSystem.Play("select", 0.6)

    # ------------------------------------------------------------ Golf

    def FindTee(self, scene):
        spots = [(cup.pin.x, cup.pin.y) for cup in scene.structures.cups if cup.owner == BLUE]
        spots += [tuple(s.parentEntity.position) for s in scene.combat.Structures(BLUE) if s.kind in ("tee", "nest")]
        best = min(spots, key=lambda spot: math.dist(spot, self.mouse), default=None)
        return best if best and math.dist(best, self.mouse) < GRAB else None

    def Aim(self, scene, me):
        dx, dy = self.tee[0] - self.mouse[0], self.tee[1] - self.mouse[1]
        drag = math.hypot(dx, dy)
        if drag < DRAG_MIN:         # Let go here to change your mind
            self.power = self.path = None
            me.pull = 0.0
            return
        self.angle = math.atan2(dy, dx)
        self.power = min((drag - DRAG_MIN) / (FullPull(self.tee, self.angle) - DRAG_MIN), 1)
        me.pull, me.swingAngle, me.tee = self.power, self.angle, self.tee
        ball, self.path = scene.course.Simulate(*self.tee, self.angle, self.power, me.chip, BLUE, Glide(me.kind))
        self.outcome = ball.state

    def Swing(self, scene, me):
        if scene.balls.Shoot(scene, me, self.tee, self.angle, self.power):
            return
        self.sinceDeny = 0.0
        SoundSystem.Play("deny")
        if me.dew < COSTS[me.kind]:
            scene.effects.Say(self.tee[0], self.tee[1] - 16, f"{BALL_NAMES[me.kind]} costs {COSTS[me.kind]} dew", assets.BAD)
        else:
            scene.effects.Say(self.tee[0], self.tee[1] - 16, "Teeing up...", assets.CREAM)

    # ------------------------------------------------------------ War

    def Mine(self, scene):
        return [b for b in scene.components[BeetleComponent] if b.team == BLUE and b.health > 0]

    def SelectAll(self, scene):
        for beetle in self.Mine(scene):
            beetle.selected = True
        SoundSystem.Play("select")

    def Select(self, scene):
        x0, x1 = sorted((self.box[0], self.mouse[0]))
        y0, y1 = sorted((self.box[1], self.mouse[1]))
        click = x1 - x0 < 6 and y1 - y0 < 6
        if click:                   # A click picks up the beetles right around it
            x0, x1, y0, y1 = x0 - 12, x1 + 12, y0 - 12, y1 + 12
        count = 0
        for beetle in self.Mine(scene):
            x, y = beetle.parentEntity.position
            beetle.selected = x0 - 4 <= x <= x1 + 4 and y0 - 4 <= y <= y1 + 4
            count += beetle.selected
        if count:
            SoundSystem.Play("select")

    def Send(self, scene):
        mine = self.Mine(scene)
        chosen = [b for b in mine if b.selected] or mine    # With nobody selected, everyone goes
        if not chosen:
            scene.effects.Say(*self.mouse, "No beetles yet", assets.CREAM)
            SoundSystem.Play("deny", 0.6)
            return
        for beetle in chosen:
            beetle.order = None
        SendBeetles(scene, chosen, *self.mouse)
        self.order = [*self.mouse, 0.7]
        self.ordered += 1
        SoundSystem.Play("order", 0.7)
