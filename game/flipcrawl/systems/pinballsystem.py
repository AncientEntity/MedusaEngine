"""Runs the pinball table and decides what each hit means for the dungeon crawl."""
import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.flipcrawl import assets, difficulty
from game.flipcrawl.audio import Sfx
from game.flipcrawl.components.gameplay import BallComponent, MonsterComponent, FixtureComponent, \
    PedestalComponent
from game.flipcrawl.pinball import Table, Ball
from game.flipcrawl.settings import *

SLING_LIMIT = 6      # Hits in a row before the slingshots throw the ball upwards


class PinballSystem(EntitySystem):
    def __init__(self):
        super().__init__([BallComponent, FixtureComponent, PedestalComponent])
        self.table = Table()
        self.table.onHit = self._OnHit
        self._ghostTable = Table()       # For PredictShot
        self.balls = []                  # BallComponents in play
        self.fixtures = []               # FixtureComponents standing
        self.kickbacks = [True, True]
        self.kickbackTurns = [0, 0]
        self.slingFlash = [0.0, 0.0]
        self.tilt = 0                    # Turns of tilted gravity left, signed by direction
        self._time = 0.0
        self._scene = None
        self._wallSound = 0.0

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene

    # ------------------------------------------------------------ balls
    def AddBall(self, x, y, vx, vy):
        scene = self._scene
        ball = Ball(x, y, vx, vy, scene.run.ballRadius)
        component = BallComponent(ball)
        component.grace = difficulty.Current().ward
        scene.CreateEntity("Ball", [x, y], [SpriteRenderer(assets.Frame("ball_" + scene.run.hero, 0, 16), ORDER_BALL),
                                            component])
        self.balls.append(component)
        return component

    def RemoveBall(self, component):
        if component in self.balls:
            self.balls.remove(component)
            self._scene.DeleteEntity(component.parentEntity)

    def Nudge(self):
        scene = self._scene
        if not self.balls or scene.director.state in ("launch", "enter", "dead"):
            return
        if scene.run.nudges <= 0:
            Sfx("deny")
            return
        scene.run.nudges -= 1
        for component in self.balls:
            ball = component.ball
            ball.vy = min(ball.vy, 0) - 150
            ball.vx += 70 * (1 if ball.x > 112 else -1 if ball.x < 112 else random.choice((-1, 1)))
            if scene.run.Has("boots"):
                component.charge = min(scene.run.MaxCharge(), component.charge + 1)
        scene.fx.Shake(5)
        scene.fx.Ring(112, 290, Pal.SKY, 120)
        Sfx("nudge")

    def PredictShot(self, component):
        """Where the ball would go if its flipper swung now: a list of points, or None if it isn't resting on one."""
        ball = component.ball
        side = 0 if ball.x < 112 else 1
        flipper = self.table.flippers[side]
        if ball.onFlipper > 0.1 or flipper.held or flipper.angle > -0.2 or self._scene.controls.webbed[side]:
            return None
        ghost = self._ghostTable
        ghost.gravity = self.table.gravity
        twin = ghost.flippers[side]
        twin.angle, twin.length, twin.held = flipper.angle, flipper.length, True
        copy = Ball(ball.x, ball.y, ball.vx, ball.vy, ball.radius)
        points = []
        for step in range(84):
            twin.Step(PHYSICS_DT)
            ghost.StepBall(copy, PHYSICS_DT)
            if step % 7 == 6:
                points.append((copy.x, copy.y))
        return points if points[-1][1] < ball.y - 40 else None

    # ------------------------------------------------------------ frame
    def Update(self, currentScene : Scene):
        scene = currentScene
        dt = scene.clock.dt
        table = self.table
        lean = 0 if self.tilt == 0 else math.copysign(130, self.tilt)
        table.gravity[0] += (lean - table.gravity[0]) * min(1, dt * 4)

        self._time += dt * difficulty.Current().ballSpeed
        self._wallSound -= dt
        steps = 0
        while self._time >= PHYSICS_DT:
            self._time -= PHYSICS_DT
            steps += 1
            if steps > 14:
                self._time = 0
                break
            table.Step([component.ball for component in self.balls], PHYSICS_DT)

        slow = False
        for component in self.balls[:]:
            ball = component.ball
            component.grace = max(0, component.grace - dt)
            component.parentEntity.position[0] = ball.x
            component.parentEntity.position[1] = ball.y
            component.spin += ball.vx * dt / 14
            frame = int(component.spin / math.tau * 16) % 16
            component.parentEntity.GetComponent(SpriteRenderer).sprite = \
                assets.Frame("ball_" + scene.run.hero, frame, 16)
            if dt > 0:
                component.trail.append((ball.x, ball.y))
                del component.trail[:-9]
            if ball.onFlipper < 0.05:
                component.combo = 0
            if ball.onFlipper < 0.05 or ball.y < 180:
                component.slingHits = 0
            if ball.vy > 0 and 205 < ball.y < 275 and scene.run.Has("breath"):
                slow = True
            self._CheckLanes(component)
            self._CheckStuck(component, dt)
            if ball.y > DRAIN_Y:
                self.RemoveBall(component)
                scene.director.OnDrain(component)
        if scene.director.state != "dead":
            scene.clock.targetScale = 0.55 if slow else 1.0

        self.slingFlash = [max(0, value - dt) for value in self.slingFlash]
        for fixture in self.fixtures:
            fixture.flash = max(0, fixture.flash - dt)
            if fixture.kind == "bumper":
                fixture.parentEntity.GetComponent(SpriteRenderer).sprite = \
                    assets.Frame("bumper", 1 if fixture.flash > 0 else 0, 20)

    def _CheckLanes(self, component):
        ball = component.ball
        if ball.y < 292 or ball.vy < 0 or 26 < ball.x < 198:
            return
        side = 0 if ball.x < 112 else 1
        if not self.kickbacks[side]:
            return
        self.kickbacks[side] = False
        self.kickbackTurns[side] = 5
        ball.x = 15 if side == 0 else 209
        ball.vx, ball.vy = 0, -440
        component.grace = max(component.grace, 1.0)
        scene = self._scene
        scene.fx.Burst(ball.x, ball.y + 6, Pal.ORANGE, 18, 120, up=True)
        scene.fx.Float(ball.x + (16 if side == 0 else -16), 270, "SAVED!", Pal.GOLD)
        scene.fx.Shake(3)
        Sfx("kickback")

    def _CheckStuck(self, component, dt):
        """A ball resting on something other than a flipper hops off by itself."""
        ball = component.ball
        if ball.onFlipper < 0.4 or math.hypot(ball.vx, ball.vy) > 22 or ball.y > 245:
            component.stuckTime = 0
            return
        component.stuckTime += dt
        if component.stuckTime > 0.5:
            component.stuckTime = 0
            ball.vx, ball.vy = random.uniform(-130, 130), -190
            Sfx("wall", 0.6)

    # ------------------------------------------------------------ hits
    def _OnHit(self, ball, body, nx, ny, speed):
        """Called by the table before a bounce. True lets the ball straight through."""
        owner = body.owner
        if owner is None:
            if speed > 60 and self._wallSound <= 0:
                self._wallSound = 0.05
                Sfx("wall", min(1, speed / 350))
            return False
        component = next((c for c in self.balls if c.ball is ball), None)
        if component is None:
            return False
        if isinstance(owner, str):
            if owner == "ceiling":
                return self._scene.director.OnCeiling(component)
            if speed > 12:
                side = 0 if owner == "slingL" else 1
                self.slingFlash[side] = 0.12
                self._scene.fx.Burst(ball.x, ball.y, Pal.GOLD, 5, 60)
                self._scene.run.score += 10
                Sfx("sling")
                # The two slingshots can otherwise volley a ball between them forever.
                component.slingHits += 1
                if component.slingHits > SLING_LIMIT:
                    ball.vy -= random.uniform(60, 160)
            return False
        if isinstance(owner, MonsterComponent):
            return self._HitMonster(component, owner, nx, ny, speed)
        if isinstance(owner, FixtureComponent):
            return self._HitFixture(component, owner, speed)
        if isinstance(owner, PedestalComponent):
            return self._scene.director.OnPedestal(owner, speed)
        return False

    def _HitFixture(self, component, fixture, speed):
        scene = self._scene
        ball = component.ball
        x, y = fixture.parentEntity.position
        if fixture.kind == "bumper":
            if speed > 12:
                fixture.flash = 0.14
                gain = 2 if scene.run.Has("overload") else 1
                before = component.charge
                component.charge = min(scene.run.MaxCharge(), component.charge + gain)
                scene.run.score += 25
                scene.fx.Ring(x, y, Pal.TEAL, 20)
                scene.fx.Burst(ball.x, ball.y, Pal.TEAL, 6, 90)
                scene.fx.Shake(1.5)
                Sfx("bumper" + str(min(3, component.charge)))
                if component.charge > before:
                    scene.director.Hint("charge")
                if scene.run.Has("thunder"):
                    scene.turns.Zap(x, y, 1)
            return False
        if fixture.kind == "keg":
            scene.turns.Explode(fixture)
            ball.vx, ball.vy = ball.vx * 0.4 + (ball.x - x) * 14, ball.vy * 0.4 + (ball.y - y) * 14 - 60
            return True
        if fixture.kind == "chest" and speed > 20:
            fixture.hp -= 1
            fixture.flash = 0.1
            scene.fx.Burst(x, y, Pal.GOLD, 8, 80)
            if fixture.hp <= 0:
                scene.director.GiveGold(12, x, y)
                scene.fx.Float(x, y - 8, "CHEST!", Pal.GOLD)
                self.RemoveFixture(fixture)
                Sfx("relic", 0.7)
            else:
                Sfx("clang", 0.6)
        elif speed > 60:
            Sfx("wall", 0.8)
        return False

    def RemoveFixture(self, fixture):
        if fixture.disc in self.table.discs:
            self.table.discs.remove(fixture.disc)
        if fixture in self.fixtures:
            self.fixtures.remove(fixture)
        self._scene.DeleteEntity(fixture.parentEntity)

    def _HitMonster(self, component, monster, nx, ny, speed):
        scene = self._scene
        if monster.dead:
            return True
        if monster.hitCooldown > 0 or speed < 25:
            return False
        ball = component.ball
        x, y = monster.disc.x, monster.disc.y
        monster.hitCooldown = 0.14
        monster.recoil = [-nx * 4, -ny * 4]
        fromBelow = ny > 0.3

        if (monster.shield or monster.guard) and fromBelow:
            if component.charge > 0 and monster.shield:
                component.charge -= 1
                monster.shield = False
                scene.fx.Float(x, y - 12, "SHIELD BROKEN", Pal.SKY)
                scene.fx.Burst(x, y + 6, Pal.BLUE, 16, 120)
                scene.fx.Shake(3)
                Sfx("break")
            else:
                scene.fx.Float(x, y - 12, "BLOCKED", Pal.FOG)
                scene.fx.Burst(ball.x, ball.y, Pal.WHITE, 6, 100)
                Sfx("clang")
            return False

        damage = scene.run.power
        if scene.run.Has("berserk"):
            damage += component.combo
        if scene.run.Has("dagger") and ny < -0.2:
            damage += 2
        # Charge is spent only as far as it is needed, so a charged ball can carve through several monsters.
        spend = min(component.charge, max(0, monster.hp - damage))
        component.charge -= spend
        damage += spend

        if scene.run.Has("ember"):
            monster.burning = 2
        if scene.run.Has("frost") and not monster.isBoss:
            monster.frozen = 1
        scene.fx.Burst(ball.x - nx * 5, ball.y - ny * 5, Pal.WHITE, 5 + damage * 2, 80 + damage * 25)
        scene.clock.HitStop(0.02 + 0.012 * min(4, damage))
        scene.fx.Shake(1 + damage * 0.8)
        killed = scene.turns.Damage(monster, damage, component)
        if not killed:
            if fromBelow and speed > 90:
                scene.turns.KnockBack(monster)
            Sfx("crit" if spend else "hit")
            return False
        # A killed monster doesn't stop the ball.
        ball.vx *= 0.92
        ball.vy *= 0.92
        return True
