import copy
import math

from engine.ecs import EntitySystem, Scene
from game.jellylinks import controls, ui
from game.jellylinks.components.actorcomponent import ActorComponent
from game.jellylinks.components.ballcomponent import BALL_MOVING, BALL_REST, BallComponent
from game.jellylinks.course.coursebaker import ToScreen
from game.jellylinks.course.physics import ActivatePower, DefeatEnemy, Launch, SHOTS, STEP, StepBall
from game.jellylinks.save import CONTINUE_PENALTY, PEARLS_FOR_LIFE, START_LIVES, save, session
from game.jellylinks.sound import PlayJingle, PlaySound
from game.jellylinks.systems.ballsystem import BallSystem
from game.jellylinks.systems.courserendersystem import CourseRenderSystem

INTRO, AIM, POWER, ROLL, SINK, LOSE, RESULT, GAMEOVER = range(8)

MAX_ENERGY = 4
BAR_TIME = 1.05         # Seconds for the power bar to fill
BOUNCE_WINDOW = 0.14
SLAM_RADIUS = 1.3
GUIDE_TIME = (0, 0.75, 3.0)

POWER_NAMES = {"spike": "Spikes", "puff": "Puff", "dash": "Zap Dash", "anchor": "Anchor", "whirl": "Whirl"}
POWER_HELP = {"spike": "stop dead", "puff": "float up", "dash": "zoom ahead", "anchor": "drop straight down", "whirl": "steer with LEFT and RIGHT"}


def ScoreName(strokes, par):
    if strokes == 1:
        return "Hole in One!"
    names = {-3: "Albatross!", -2: "Eagle!", -1: "Birdie!", 0: "Par", 1: "Bogey", 2: "Double Bogey"}
    return names.get(strokes - par, "Amazing!" if strokes < par else f"{strokes - par} over par")


class HoleSystem(EntitySystem):
    """The rules: aiming, taking shots, and what happens when the ball does something."""
    def __init__(self):
        super().__init__([BallComponent])
        self.state = INTRO
        self.stateTime = 0.0
        self.ball = None
        self.shotStart = None

        self.angle = 0.0
        self.turnTime = 0.0
        self.shot = 0
        self.curve = 0
        self.spin = 0
        self.barTime = 0.0
        self.barPower = 0.0
        self.lockedPower = None

        self.strokes = 0
        self.energy = MAX_ENERGY
        self.pearlsHere = 0
        self.messages = []          # [text, colour, time left]
        self.popups = []            # [text, colour, world position, time left]
        self.result = None
        self.looking = False
        self.paused = False
        self.justResumed = False    # The key that closed the menu shouldn't also do something here
        self._guideKey = None
        self._introFrom = None

    def OnNewComponent(self, component):
        if isinstance(component, BallComponent):
            self.ball = component

    # ---- Frame ----
    def Update(self, currentScene: Scene):
        if self.ball is None:
            return
        self.scene = currentScene
        self.view = currentScene.GetSystemByClass(CourseRenderSystem)
        self.physics = currentScene.GetSystemByClass(BallSystem)
        if self._introFrom is None:
            self._StartIntro()
        self.physics.paused = self.paused
        if self.paused:
            return
        if self.justResumed:
            self.justResumed = False
            return
        deltaTime = self.game.deltaTime
        self.stateTime += deltaTime
        for entries in (self.messages, self.popups):
            for entry in entries[:]:
                entry[-1] -= deltaTime
                if entry[-1] <= 0:
                    entries.remove(entry)
        self._HandleEvents()

        if self.state in (AIM, POWER, ROLL) and controls.Down("pause") and not self.scene.transition.IsBusy():
            if self.state == POWER:     # Escape backs out of the shot first
                self._SetState(AIM)
                PlaySound(self.scene, "ui_back")
            else:
                self.scene.Pause()
            return

        {INTRO: self._Intro, AIM: self._Aim, POWER: self._Power, ROLL: self._Roll,
         SINK: self._Sink, LOSE: self._Lose, RESULT: self._Idle, GAMEOVER: self._Idle}[self.state]()
        if self.scene.course.openGates:
            self.view.gateDrop = min(1.0, self.view.gateDrop + deltaTime * 2.5)

    def _SetState(self, state):
        self.state = state
        self.stateTime = 0.0
        self.view.guide = []
        self.view.aim = None
        self._guideKey = None

    def _Idle(self):
        pass

    def Say(self, text, color=ui.WHITE, seconds=1.6):
        self.messages = [[text, color, seconds]]

    def Popup(self, text, color, position):
        self.popups.append([text, color, position, 1.1])

    def Enemies(self):
        return [a for a in self.scene.components[ActorComponent] if a.active and (a.IsEnemy() or a.kind == "hole")]

    # ---- Intro ----
    def _StartIntro(self):
        target = max(self.Enemies(), key=lambda a: math.dist((a.x, a.y), (self.ball.x, self.ball.y)))
        self._introFrom = (target.x, target.y, target.z)
        self.shotStart = self.ball.Position()
        self._AimAtNearest()
        self.view.SnapCamera(self._introFrom)

    def _Intro(self):
        skip = controls.Down("shoot") or controls.Down("confirm")
        if self.stateTime > 1.3 or skip:
            self.view.cameraTarget = self.ball.Position()
        if self.stateTime > 2.6 or skip:
            self._SetState(AIM)

    def _AimAtNearest(self):
        targets = self.Enemies()
        if targets:
            nearest = min(targets, key=lambda a: math.dist((a.x, a.y), (self.ball.x, self.ball.y)))
            self.angle = math.atan2(nearest.y - self.ball.y, nearest.x - self.ball.x)
        self.ball.heading = self.angle

    # ---- Taking a shot ----
    def _Look(self):
        """Pans the camera while the look key is held."""
        self.looking = controls.Pressed("look")
        if not self.looking:
            self.view.cameraTarget = self.ball.Position()
            return False
        x, y = self.view.camera
        step = 330 * self.game.deltaTime
        x += (controls.Pressed("right") - controls.Pressed("left")) * step
        y += (controls.Pressed("down") - controls.Pressed("up")) * step
        left, top = -self.view.baked.offset[0], -self.view.baked.offset[1]
        width, height = self.view.baked.surface.get_size()
        self.view.camera = [min(left + width, max(left, x)), min(top + height, max(top, y))]
        self.view.cameraTarget = None
        return True

    def _Aim(self):
        looking = self._Look()
        if not looking:
            turn = controls.Pressed("right") - controls.Pressed("left")
            if turn:
                if self.turnTime == 0 or int(self.turnTime * 9) != int((self.turnTime + self.game.deltaTime) * 9):
                    PlaySound(self.scene, "aim", 0.7)
                self.turnTime += self.game.deltaTime
                self.angle += turn * min(2.4, 0.5 + self.turnTime * 2.2) * self.game.deltaTime
            else:
                self.turnTime = 0.0
            change = controls.Down("up") - controls.Down("down")
            if change:
                newShot = min(len(SHOTS) - 1, max(0, self.shot + change))
                if newShot != self.shot:
                    self.shot = newShot
                    PlaySound(self.scene, "loft")
        self.ball.heading = self.angle
        self.view.aim = (self.ball.Position(), self.angle)
        self._UpdateGuide(1.0)
        if not looking and (controls.Down("shoot") or controls.Down("confirm")):
            self._SetState(POWER)
            self.barTime = 0.0
            self.barPower = 0.0
            self.curve = self.spin = 0
            PlaySound(self.scene, "charge")

    def _Power(self):
        self.barTime += self.game.deltaTime
        cycle = (self.barTime / BAR_TIME) % 2
        self.barPower = cycle if cycle <= 1 else 2 - cycle
        oldSpin = (self.curve, self.spin)
        self.curve = min(3, max(-3, self.curve + controls.Down("right") - controls.Down("left")))
        if self.shot:
            self.spin = min(3, max(-3, self.spin + controls.Down("up") - controls.Down("down")))
        if (self.curve, self.spin) != oldSpin:
            PlaySound(self.scene, "aim")
        self.view.aim = (self.ball.Position(), self.angle)
        self._UpdateGuide(self.barPower)
        if controls.Down("back"):
            self._SetState(AIM)
        elif controls.Down("shoot") or controls.Down("confirm"):
            self._Shoot()

    def _Shoot(self):
        self.shotStart = self.ball.Position()
        self.strokes += 1
        self.energy -= 1
        Launch(self.ball, self.angle, self.shot, self.barPower, self.curve, self.spin)
        self._SetState(ROLL)
        self.view.Burst("mist", self.ball.Position(), 8, 1.2, 1.2, 0.4)
        PlaySound(self.scene, "shot_big" if self.barPower > 0.8 else "shot", 0.5 + self.barPower * 0.5)
        if self.barPower > 0.97:
            self.Say("Full power!", ui.GOLD, 0.8)
            self.view.Shake(3)

    def _UpdateGuide(self, power):
        """Plays the shot ahead of time to show where it would go."""
        length = GUIDE_TIME[save.settings["guide"]]
        if length == 0:
            return
        key = (round(self.angle, 3), self.shot, round(power, 2), self.curve, self.spin)
        if key == self._guideKey:
            return
        self._guideKey = key
        ball = copy.copy(self.ball)
        ball.power = None
        Launch(ball, self.angle, self.shot, power, self.curve, self.spin)
        actors = [copy.copy(a) for a in self.scene.components[ActorComponent] if a.active and a.kind in ("bumper", "coral", "portal")]
        course = copy.copy(self.scene.course)
        points, events, travelled = [], [], 0.0
        for _ in range(int(length / STEP)):
            x, y, z = ball.Position()
            StepBall(course, ball, actors, events)
            if ball.state != BALL_MOVING:
                break
            moved = math.dist((x, y, z), ball.Position())
            travelled = travelled + moved if moved < 0.5 else 0.38     # A jump is a portal
            if travelled >= 0.38:
                travelled = 0.0
                points.append((ball.x, ball.y, ball.z + 0.12))
        points.append((ball.x, ball.y, ball.z + 0.05))
        self.view.guide = points if ball.z > -1 else points[:-1]

    # ---- While it's moving ----
    def _Roll(self):
        ball = self.ball
        self.view.cameraTarget = (ball.x, ball.y, max(-0.3, ball.z))
        self.physics.steer = controls.Pressed("right") - controls.Pressed("left")
        if ball.state != BALL_MOVING:
            return
        if controls.Down("shoot") and not ball.grounded:
            ball.bounceBoost = BOUNCE_WINDOW
        if controls.Down("power"):
            events = []
            if ActivatePower(ball, events):
                self.scene.events.extend(events)
        if ball.activePower == "dash":
            self.view.Burst("spark", ball.Position(), 1, 0.4, 0.5, 0.4, 0)
        elif ball.activePower == "whirl":
            self.view.Burst("bubble_small", ball.Position(), 1, 0.8, 0.8, 0.5, 0)
        elif ball.activePower == "puff":
            self.view.Burst("mist", ball.Position(), 1, 0.3, -0.5, 0.4, 0)

    def _HandleEvents(self):
        events, self.scene.events = self.scene.events, []
        for event in events:
            handler = getattr(self, "_On_" + event[0], None)
            if handler:
                handler(*event[1:])

    def _On_wall(self, speed):
        PlaySound(self.scene, "wall", min(1, speed / 5))
        self.view.Burst("glint", self.ball.Position(), 3, 1, 1, 0.3)

    def _On_bounce(self, speed):
        PlaySound(self.scene, "bounce", min(1, 0.2 + speed / 6))
        self.view.Burst("mist", self.ball.Position(), 4, 1, 0.8, 0.3)

    def _On_perfect(self, speed):
        PlaySound(self.scene, "perfect")
        self.view.Burst("spark", self.ball.Position(), 10, 2, 2, 0.5)
        self.Popup("Perfect bounce!", ui.GOLD, self.ball.Position())

    def _On_bumperhit(self, actor):
        actor.hitTime = self.view.time
        PlaySound(self.scene, "bumper")
        self.view.Shake(2)

    def _On_spring(self, tile):
        PlaySound(self.scene, "spring")
        self.view.Burst("spark", self.ball.Position(), 6, 1.4, 2, 0.4)

    def _On_boost(self, tile):
        PlaySound(self.scene, "boost", 0.8)
        self.view.Burst("ember", self.ball.Position(), 5, 1, 1, 0.4)

    def _On_portal(self, entrance, leave):
        PlaySound(self.scene, "portal")
        for actor in (entrance, leave):
            self.view.Burst("bubble", (actor.x, actor.y, actor.z), 7, 1.4, 1.6, 0.5, 1)

    def _On_switch(self, actor):
        PlaySound(self.scene, "switch")
        self.view.Shake(5)
        self.Say("Gates open!", ui.GREEN)

    def _On_pearl(self, actor):
        PlaySound(self.scene, "pearl")
        self.view.Burst("glint", (actor.x, actor.y, actor.z + 0.3), 8, 1.4, 1.6, 0.5)
        session.pearlsTaken.add((session.hole, actor.homeX, actor.homeY))
        session.pearls += 1
        self.pearlsHere += 1
        if session.pearls >= PEARLS_FOR_LIFE:
            session.pearls -= PEARLS_FOR_LIFE
            session.lives += 1
            PlaySound(self.scene, "extra_life")
            self.Say("Extra life!", ui.GREEN)

    def _On_defeat(self, enemy, power):
        PlaySound(self.scene, "defeat")
        position = (enemy.x, enemy.y, enemy.z + 0.25)
        self.view.Burst("bubble", position, 6, 1.8, 2.4, 0.7, 2)
        self.view.Burst("pop", position, 8, 2.2, 2, 0.5)
        self.view.Shake(3)
        if self.energy < MAX_ENERGY:
            self.energy += 1
            self.Popup("+1 energy", ui.AQUA, position)
        if power:
            PlaySound(self.scene, "power_get", 0.9)
            self.Say(f"{POWER_NAMES[power]}! {controls.KeyName('power')}: {POWER_HELP[power]}", ui.GOLD, 2.6)

    def _On_holeopen(self, actor):
        PlaySound(self.scene, "holeopen")
        self.view.Burst("spark", (actor.x, actor.y, actor.z), 14, 1.6, 3, 0.9, 3)
        if not self.messages:
            self.Say("The hole is open!", ui.AQUA)

    def _On_power(self, power):
        PlaySound(self.scene, power)

    def _On_stick(self, position):
        self.view.Burst("glint", position, 6, 1.4, 1, 0.3)

    def _On_slam(self, position):
        PlaySound(self.scene, "slam")
        self.view.Shake(8)
        self.view.Burst("mist", position, 16, 3, 0.8, 0.5)
        actors = self.scene.components[ActorComponent]
        for actor in actors:
            if actor.active and actor.IsEnemy() and math.dist((actor.x, actor.y, actor.z), position) < SLAM_RADIUS:
                DefeatEnemy(self.ball, actor, actors, self.scene.events)

    def _On_rest(self, _):
        if self.energy <= 0:
            self.Say("Out of energy!", ui.PINK)
            self._LoseLife()
            return
        self._SetState(AIM)
        self._AimAtNearest()

    def _On_lost(self, reason):
        position = self.ball.Position()
        if reason == "hazard":
            isLava = self.view.theme == "ember"
            PlaySound(self.scene, "sizzle" if isLava else "splash")
            self.view.Burst("ember" if isLava else "drop", position, 18, 1.6, 4, 0.7, 9)
        elif reason == "fall":
            PlaySound(self.scene, "fall")
        self.energy -= 1
        self.view.Shake(4)
        if self.energy <= 0:
            self.Say("Out of energy!", ui.PINK)
            self._LoseLife()
            return
        self.Say({"hazard": "Splash! -1 energy", "fall": "Overboard! -1 energy"}.get(reason, "Lost! -1 energy"), ui.PINK)
        self._SetState(LOSE)

    def _LoseLife(self):
        self._SetState(LOSE)
        session.lives -= 1
        PlaySound(self.scene, "life_lost")

    def _Lose(self):
        if self.stateTime < 1.1:
            return
        if self.energy > 0:
            self.ball.Place(self.shotStart)
            self.view.Burst("bubble", self.shotStart, 10, 1, 1.5, 0.6, 1)
            self._SetState(AIM)
            self._AimAtNearest()
        elif session.lives > 0 or session.practice:
            self.scene.GoTo(type(self.scene))   # Start the hole again
            self._SetState(RESULT)
        else:
            self._SetState(GAMEOVER)
            PlayJingle(self.scene, "gameover")
            self.scene.ShowGameOver()

    # ---- The end of the hole ----
    def _On_sunk(self, actor):
        self._SetState(SINK)
        PlaySound(self.scene, "sunk")
        self.view.cameraTarget = (actor.x, actor.y, actor.z)

    def _Sink(self):
        # Swirl down into the hole
        amount = min(1.0, self.stateTime / 0.7)
        self.ball.rollAngle += self.game.deltaTime * 22
        self.ball.heading += self.game.deltaTime * 12
        self.view.ballScale = 1 - amount * 0.85
        self.view.ballVisible = amount < 1
        if self.stateTime > 0.75 and self.result is None:
            par = self.scene.hole["par"]
            isRecord = save.RecordHole(session.course, session.hole, self.strokes)
            self.result = {"strokes": self.strokes, "name": ScoreName(self.strokes, par), "record": isRecord, "par": par}
            for effect in ("spark", "bubble", "pop"):
                self.view.Burst(effect, self.ball.Position(), 14, 2.2, 5, 1.1, 6)
            self.view.Shake(4)
            PlayJingle(self.scene, "clear")
        if self.stateTime > 1.5:
            self._SetState(RESULT)
            self.scene.ShowResult()

    def ContinueAfterGameOver(self):
        session.lives = START_LIVES
        session.penalty += CONTINUE_PENALTY
