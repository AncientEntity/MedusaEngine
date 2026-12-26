import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene
from game.assets import GetFlashFrames, GetFrames
from game.components.stitchcomponents import NeedleComponent, NightmareComponent
from game.constants import CAT_POSITION, CAT_RADIUS, CORAL, CREAM, HALF_HEIGHT, HALF_WIDTH, INK, LAVENDER, MINT, \
    MUSTARD, SKY
from game.geometry import DirectionTo

PRAISE = {2: "NICE", 3: "COSY", 4: "SNUG", 5: "TOASTY", 6: "BLISSFUL", 7: "PURRFECT", 8: "SO CLOSE"}
COLORS = {"cucumber": MINT, "flea": LAVENDER, "sockleft": CORAL, "sockright": CORAL, "scissors": CREAM, "spray": SKY,
          "drop": SKY, "dog": (196, 148, 108), "duck": MUSTARD, "vacuum": CORAL, "bath": CREAM}


class NightmareSystem(EntitySystem):
    """How each nightmare moves, what it does to the thread and the cat, and what happens when it is caught."""
    def __init__(self):
        super().__init__([NightmareComponent])
        self._scene = None
        self._behaviours = {
            "flea": self.Hop, "sockleft": self.SockWalk, "sockright": self.SockWalk, "scissors": self.HuntThread,
            "spray": self.StandAndSpray, "drop": self.Fly, "dog": self.WalkThenCharge, "vacuum": self.VacuumBrain,
            "bath": self.BathBrain,
        }

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        currentScene.loops.onLoopFinished.append(self.OnLoopFinished)

    def GetNightmares(self):
        return self._scene.components[NightmareComponent]

    def GetNeedle(self):
        needles = self._scene.components[NeedleComponent]
        return needles[0] if needles else None

    # ------------------------------------------------------------ update
    def Update(self, currentScene : Scene):
        dt = currentScene.dt
        needle = self.GetNeedle()
        for nightmare in currentScene.components[NightmareComponent][:]:
            if not nightmare.parentEntity.IsAlive():
                continue
            if dt > 0:
                self.Tick(currentScene, nightmare, needle, dt)
            if nightmare.parentEntity.IsAlive():
                self.Draw(currentScene, nightmare)

    def Tick(self, scene, nightmare, needle, dt):
        position = nightmare.parentEntity.position
        nightmare.stateTime += dt
        nightmare.phase += dt
        nightmare.flashTime = max(0, nightmare.flashTime - dt)
        nightmare.cooldown = max(0, nightmare.cooldown - dt)

        nightmare.slow = scene.run.nightmareSpeed
        if scene.run.Has("wadding") and nightmare.kind != "drop" and scene.quilt.IsPatched(position):
            nightmare.slow *= 0.65
        if scene.run.Has("sticky") and needle and nightmare.kind != "scissors" and \
                any(abs(p[0] - position[0]) + abs(p[1] - position[1]) < nightmare.radius + 5 for p in needle.trail[::2]):
            nightmare.slow *= 0.45

        for axis in (0, 1):
            position[axis] += nightmare.push[axis] * dt
            nightmare.push[axis] *= math.exp(-5 * dt)
        if nightmare.stunTime > 0:
            nightmare.stunTime -= dt
        else:
            self._behaviours.get(nightmare.kind, self.Walk)(scene, nightmare, needle, dt * nightmare.slow)
        if not nightmare.parentEntity.IsAlive():
            return
        self.KeepApart(nightmare, dt)
        if nightmare.isBoss and nightmare.stateTime > 1:
            position[0] = max(-112, min(112, position[0]))
        if nightmare.isBoss and (nightmare.push[1] > 5 or nightmare.stunTime > 0):
            position[1] = max(-52, min(54, position[1]))

        if needle and math.dist(needle.parentEntity.position, position) < nightmare.radius + (-1 if nightmare.isBoss else 2):
            self.TouchNeedle(scene, nightmare, needle)
        if nightmare.parentEntity.IsAlive() and nightmare.damage and \
                math.dist(position, CAT_POSITION) < CAT_RADIUS + nightmare.radius * 0.5:
            self.ReachCat(scene, nightmare)

    def KeepApart(self, nightmare, dt):
        if nightmare.kind == "drop" or nightmare.isBoss:
            return
        position = nightmare.parentEntity.position
        for other in self.GetNightmares():
            if other is nightmare or other.isBoss or other.kind == "drop":
                continue
            x, y, distance = DirectionTo(other.parentEntity.position, position)
            gap = (nightmare.radius + other.radius) * 0.85
            if 0 < distance < gap:
                position[0] += x * (gap - distance) * 3 * dt
                position[1] += y * (gap - distance) * 3 * dt

    def TouchNeedle(self, scene, nightmare, needle):
        if needle.dashTime > 0 or needle.safeTime > 0:
            return
        if nightmare.kind == "drop":        # The needle can swat these
            scene.fx.Burst(nightmare.parentEntity.position, SKY, 7, 50)
            scene.sound.Play("pop", 0.6)
            scene.DeleteEntity(nightmare.parentEntity)
            return
        scene.needles.Snag(scene, needle, nightmare.parentEntity.position)
        if not nightmare.isBoss:
            x, y, _ = DirectionTo(needle.parentEntity.position, nightmare.parentEntity.position)
            nightmare.push = [x * 40, y * 40]

    def ReachCat(self, scene, nightmare):
        position = nightmare.parentEntity.position
        scene.cats.Hurt(scene, nightmare.damage, position)
        if nightmare.isBoss:
            x, y, _ = DirectionTo(CAT_POSITION, position)
            force = 300 if abs(x) > abs(y) else 200
            nightmare.push = [x * force, y * force]
            nightmare.stunTime = 3.0        # Winded. The best moment to get a loop around it
            self.SetState(nightmare, "walk")
            scene.fx.Popup((position[0], position[1] - 30), "WHEEZE" if nightmare.kind == "vacuum" else "SLOSH", MUSTARD, 8, 1.6)
            return
        scene.fx.Burst(position, COLORS[nightmare.kind], 10, 70)
        scene.DeleteEntity(nightmare.parentEntity)

    # ------------------------------------------------------------ behaviours
    @staticmethod
    def SetState(nightmare, state):
        nightmare.state = state
        nightmare.stateTime = 0

    @staticmethod
    def Step(nightmare, x, y, speed, dt):
        position = nightmare.parentEntity.position
        position[0] += x * speed * dt
        position[1] += y * speed * dt

    def Walk(self, scene, nightmare, needle, dt):
        """Towards the cat, with a bit of a sway."""
        x, y, distance = DirectionTo(nightmare.parentEntity.position, CAT_POSITION)
        sway = math.sin(nightmare.phase * 2.2) * 0.45 if distance > 40 else 0
        self.Step(nightmare, x - y * sway, y + x * sway, nightmare.speed, dt)

    def Hop(self, scene, nightmare, needle, dt):
        beat = (nightmare.phase * 1.7) % 1
        if beat < 0.5:
            x, y, _ = DirectionTo(nightmare.parentEntity.position, CAT_POSITION)
            sway = math.sin(nightmare.phase * 0.9) * 0.5
            self.Step(nightmare, x - y * sway, y + x * sway, nightmare.speed * 2, dt)

    def SockWalk(self, scene, nightmare, needle, dt):
        """The two drift apart and together again. A sock that has lost its partner just walks."""
        partner = nightmare.partner
        if not partner or not partner.parentEntity.IsAlive():
            nightmare.partner = None
            return self.Walk(scene, nightmare, needle, dt)
        position, other = nightmare.parentEntity.position, partner.parentEntity.position
        x, y, _ = DirectionTo(position, CAT_POSITION)
        apartX, apartY, gap = DirectionTo(other, position)
        wanted = 30 + 14 * math.sin(scene.time * 1.1)
        pull = max(-1.2, min(1.2, (wanted - gap) * 0.12))
        self.Step(nightmare, x + apartX * pull, y + apartY * pull, nightmare.speed, dt)
        if nightmare.kind == "sockleft":    # Draw the line between them once
            a, b = scene.fx.ToCanvas(position), scene.fx.ToCanvas(other)
            for i in range(1, 8):
                k = (i + scene.time * 2 % 1) / 8
                scene.fx.under.fill(CORAL, (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, 2, 2))

    def HuntThread(self, scene, nightmare, needle, dt):
        """Scissors. They close in on the thread, open wide, and snip."""
        position = nightmare.parentEntity.position
        trail = needle.trail if needle else []
        nearest = min(range(len(trail)), key=lambda i: math.dist(trail[i], position)) if trail else None

        if nightmare.state == "snip":
            if nightmare.stateTime > 0.62:
                self.SetState(nightmare, "walk")
                nightmare.cooldown = 1.5
                if nearest and math.dist(trail[nearest], position) < 15:
                    if scene.run.Has("steel") and needle.steelTime <= 0:
                        needle.steelTime = 6.0
                        nightmare.cooldown = 2.5
                        scene.fx.Popup(position, "CLINK", CREAM)
                        scene.fx.Burst(position, MUSTARD, 8, 80)
                        scene.sound.Play("block", 0.7)
                    else:
                        scene.needles.CutThread(scene, needle, nearest)
                        scene.fx.Popup(position, "SNIP", CORAL)
                        scene.sound.Play("snip")
                        scene.fx.Shake(1.5)
            return
        if nearest is not None and len(trail) > 8:
            target = trail[nearest]
            if nightmare.cooldown <= 0 and math.dist(target, position) < 7:
                self.SetState(nightmare, "snip")
                return
        else:
            target = needle.parentEntity.position if needle else CAT_POSITION
        x, y, distance = DirectionTo(position, target)
        if distance > 4:
            self.Step(nightmare, x, y, nightmare.speed * (0.45 if nightmare.cooldown > 0 else 1), dt)

    def StandAndSpray(self, scene, nightmare, needle, dt):
        position = nightmare.parentEntity.position
        if math.dist(position, CAT_POSITION) > 74:
            nightmare.stateTime = 0
            return self.Walk(scene, nightmare, needle, dt)
        if nightmare.stateTime > 2.7:
            nightmare.stateTime = 0
            nightmare.flashTime = 0.08
            self.SpawnDrop(scene, position)

    def SpawnDrop(self, scene, position, spread=0.0):
        x, y, _ = DirectionTo(position, CAT_POSITION)
        angle = math.atan2(y, x) + spread
        drop = assets.Instantiate("drop", scene, position=[position[0], position[1] - 3]).GetComponent(NightmareComponent)
        drop.velocity = [math.cos(angle) * drop.speed, math.sin(angle) * drop.speed]
        scene.sound.Play("spray", 0.7)

    def Fly(self, scene, nightmare, needle, dt):
        self.Step(nightmare, nightmare.velocity[0], nightmare.velocity[1], 1, dt)
        if nightmare.phase % 0.2 < dt:
            scene.fx.Fluff(nightmare.parentEntity.position, SKY)
        if math.dist(nightmare.parentEntity.position, CAT_POSITION) > 230:
            scene.DeleteEntity(nightmare.parentEntity)

    def WalkThenCharge(self, scene, nightmare, needle, dt):
        position = nightmare.parentEntity.position
        x, y, distance = DirectionTo(position, CAT_POSITION)
        if nightmare.state == "walk":
            self.Walk(scene, nightmare, needle, dt)
            if distance < 88 and nightmare.stateTime > 1.2:
                self.SetState(nightmare, "growl")
                scene.sound.Play("bark", 0.8)
                scene.fx.Popup((position[0], position[1] - 14), "WOOF", MUSTARD)
        elif nightmare.state == "growl":
            self.DrawWarning(scene, position, nightmare.stateTime / 1.3)
            if nightmare.stateTime > 1.3:
                self.SetState(nightmare, "charge")
                scene.sound.Play("bark")
        else:
            self.Step(nightmare, x, y, 95, dt)
            scene.fx.Fluff(position, CREAM)

    def DrawWarning(self, scene, position, amount):
        """A dotted line to the cat that fills up before a charge."""
        for i in range(1, 12):
            k = i / 12
            point = scene.fx.ToCanvas((position[0] + (CAT_POSITION[0] - position[0]) * k, position[1] + (CAT_POSITION[1] - position[1]) * k))
            pygame.draw.circle(scene.fx.under, CORAL if k < amount else (90, 60, 120), point, 2)

    # ------------------------------------------------------------ bosses
    def VacuumBrain(self, scene, nightmare, needle, dt):
        """Circles the bed drinking thread, then charges. A loop at any point breaks its concentration."""
        position = nightmare.parentEntity.position
        x, y, _ = DirectionTo(position, CAT_POSITION)
        if nightmare.state == "walk":
            # An oval round the bed, never so near the edge that a needle could not get round it.
            speed = nightmare.speed * (1 + 0.1 * (nightmare.maxHealth - nightmare.health))
            angle = math.atan2((position[1] - CAT_POSITION[1]) / 46, position[0] / 95) + 0.4
            goal = (95 * math.cos(angle), CAT_POSITION[1] + 46 * math.sin(angle))
            goalX, goalY, _ = DirectionTo(position, goal)
            self.Step(nightmare, goalX, goalY, speed, dt)
            self.Suck(scene, nightmare, needle, dt)
            if nightmare.stateTime > 6:
                self.SetState(nightmare, "growl")
                scene.sound.Play("vacuum")
        elif nightmare.state == "growl":
            self.DrawWarning(scene, position, nightmare.stateTime / 1.4)
            self.Suck(scene, nightmare, needle, dt)
            position[0] += random.uniform(-1, 1)
            if nightmare.stateTime > 1.4:
                self.SetState(nightmare, "charge")
                scene.sound.Play("roar", 0.8)
        else:
            self.Step(nightmare, x, y, 105, dt)

    def Suck(self, scene, nightmare, needle, dt):
        """Pulls the needle in, and eats any thread left within reach of the nozzle."""
        x, y = nightmare.parentEntity.position
        nozzle = (x - 20, y + 15)
        if random.random() < dt * 22:
            angle = random.uniform(0, math.tau)
            start = (nozzle[0] + math.cos(angle) * 26, nozzle[1] + math.sin(angle) * 26)
            scene.fx._bits.append([start[0], start[1], -math.cos(angle) * 60, -math.sin(angle) * 60, 0, 0.4, CREAM, 1, 0, 0])
        if not needle:
            return
        eaten = [i for i, point in enumerate(needle.trail[:-6]) if math.dist(point, nozzle) < 9]
        if eaten and nightmare.cooldown <= 0:
            scene.needles.CutThread(scene, needle, eaten[-1])
            scene.sound.Play("pop", 0.7)
            nightmare.cooldown = 0.8
        pullX, pullY, distance = DirectionTo(needle.parentEntity.position, nozzle)
        if distance < 46 and needle.dashTime <= 0:
            needle.parentEntity.position[0] += pullX * 26 * dt
            needle.parentEntity.position[1] += pullY * 26 * dt

    def BathBrain(self, scene, nightmare, needle, dt):
        """Slow and certain. It brings ducks, and splashes harder as it is worn down."""
        position = nightmare.parentEntity.position
        x, y, distance = DirectionTo(position, CAT_POSITION)
        self.Step(nightmare, x, y, nightmare.speed, dt)
        angry = nightmare.health <= 3
        if nightmare.stateTime > (2.6 if angry else 3.4):
            nightmare.stateTime = 0
            nightmare.state = "splash" if nightmare.state == "walk" else "walk"
            if nightmare.state == "splash":
                for spread in ((-0.35, 0, 0.35) if angry else (-0.2, 0.2)):
                    self.SpawnDrop(scene, position, spread)
                nightmare.flashTime = 0.1
            else:
                for side in (-1, 1):
                    duck = assets.Instantiate("duck", scene, position=[position[0] + side * 30, position[1] + 4])
                    duck.GetComponent(NightmareComponent).push = [side * 90, random.uniform(-40, 40)]
                scene.sound.Play("quack", 0.8)

    # ------------------------------------------------------------ being caught
    def OnLooped(self, loopable, loop):
        nightmare = loopable.parentEntity.GetComponent(NightmareComponent)
        scene, position = self._scene, nightmare.parentEntity.position
        partner = nightmare.partner
        if partner and partner.parentEntity.IsAlive() and partner.parentEntity not in loop.inside:
            scene.fx.Popup((position[0], position[1] - 10), "NEEDS ITS PAIR", MUSTARD)
            nightmare.flashTime = 0.1
            return
        self.TakeStitch(nightmare, loop)

    def TakeStitch(self, nightmare, loop, amount=1):
        scene, position = self._scene, nightmare.parentEntity.position
        loop.touched = True
        nightmare.health -= amount
        if nightmare.health > 0:
            nightmare.flashTime = 0.18
            nightmare.stunTime = 0.9
            self.SetState(nightmare, "walk")
            nightmare.cooldown = max(nightmare.cooldown, 1)
            x, y, _ = DirectionTo(CAT_POSITION, position)
            force = (240 if abs(x) > abs(y) else 130) if nightmare.isBoss else 170
            nightmare.push = [x * force, y * force]
            scene.fx.Burst(position, CREAM, 18, 110, gravity=40)
            scene.fx.Popup((position[0], position[1] - nightmare.radius - 6), f"{nightmare.health} MORE", MUSTARD)
            scene.sound.Play("roar" if nightmare.isBoss else "bark", 0.7)
            return
        loop.caught.append(nightmare)
        scene.fx.Ghost(GetFrames(nightmare.art, 2)[0], position, loop.center, 0.7 if nightmare.isBoss else 0.32)
        scene.fx.Burst(position, COLORS[nightmare.kind], 34 if nightmare.isBoss else 9, 130 if nightmare.isBoss else 80)
        scene.DeleteEntity(nightmare.parentEntity)

    def OnLoopFinished(self, loop):
        scene, run = self._scene, self._scene.run
        count = len(loop.caught)
        savedNine = count >= 9
        if savedNine:
            # A stitch in time. Everything else on the quilt goes too.
            for nightmare in self.GetNightmares()[:]:
                if nightmare.parentEntity.IsAlive():
                    self.TakeStitch(nightmare, loop, 2)
            count = len(loop.caught)
            run.savedNine = True

        if not loop.touched:
            scene.sound.Play("empty", 0.6)
            return
        biggest = max(loop.caught, key=lambda n: n.points, default=None)
        scene.quilt.Sew(loop.polygon, GetFrames(biggest.art, 2)[0] if biggest and loop.area > 260 else None)
        scene.fx.Cinch(loop.polygon)
        if not count:
            scene.sound.Play("stitch1", 0.7)
            scene.clock.Freeze(0.05)
            return

        points = sum(n.points for n in loop.caught) * count
        run.score += points
        run.caught += count
        run.bestLoop = max(run.bestLoop, count)
        scene.sound.Play(f"stitch{min(9, count)}", 0.9)
        scene.clock.Freeze(min(0.12, 0.03 + 0.012 * count))
        scene.fx.Shake(min(5, count * 0.7))
        top = (loop.center[0], min(p[1] for p in loop.polygon) - 4)
        if savedNine:
            scene.sound.Play("savesnine")
            scene.clock.Slow(1.2)
            scene.fx.Shake(8)
            scene.fx.Popup((0, -34), "A STITCH IN TIME", MUSTARD, 16, 2.0)
            scene.fx.Popup((0, -16), "SAVES NINE!", CREAM, 16, 2.0)
            for radius in (60, 120, 190):
                scene.fx.Ring(loop.center, MUSTARD, radius, 0.8)
        elif count > 1:
            scene.fx.Popup(top, f"{count} {PRAISE[count]}", MUSTARD, 16 if count >= 4 else 8, 1.1)
            scene.fx.Ring(loop.center, MUSTARD, 16 + count * 6)
        scene.fx.Popup((0, 40) if savedNine else (loop.center[0], top[1] + 11), f"+{points}", CREAM)

    # ------------------------------------------------------------ drawing
    def Draw(self, scene, nightmare):
        renderer = nightmare.parentEntity.GetComponent(SpriteRenderer)
        frames = (GetFlashFrames if nightmare.flashTime > 0 else GetFrames)(nightmare.art, 2)
        if nightmare.kind == "scissors":
            frame = 0 if nightmare.state == "snip" and nightmare.stateTime < 0.5 else 1 if nightmare.state == "snip" else int(nightmare.phase * 3) % 2
        elif nightmare.kind == "dog":
            frame = 0 if nightmare.state == "walk" else 1
        elif nightmare.kind == "spray":
            frame = 1 if nightmare.stateTime > 2.3 else 0
        else:
            frame = int(nightmare.phase * (2 if nightmare.isBoss else 4)) % 2
        renderer.sprite = frames[frame]

        hop = 0
        if nightmare.kind == "flea":
            hop = math.sin(min(1, (nightmare.phase * 1.7) % 1 * 2) * math.pi) * 7
        elif nightmare.kind not in ("drop", "scissors") and nightmare.stunTime <= 0:
            hop = abs(math.sin(nightmare.phase * 5)) * 1.6
        renderer.offset[1] = -hop
        renderer.offset[0] = math.sin(scene.time * 60) * 1.5 if nightmare.stunTime > 0 or \
            nightmare.kind == "scissors" and nightmare.state == "snip" else 0

        x, y = scene.fx.ToCanvas(nightmare.parentEntity.position)
        width = renderer.sprite.get_width() * 0.7
        bottom = y + renderer.sprite.get_height() // 2 - 2
        pygame.draw.ellipse(scene.fx.under, INK + (80,), (x - width / 2, bottom - 2, width, 5))
        self.DrawPointer(scene, nightmare)

    def DrawPointer(self, scene, nightmare):
        """An arrow at the edge of the screen for anything that is still out of sight."""
        x, y = nightmare.parentEntity.position
        if abs(x) < HALF_WIDTH + 2 and abs(y) < HALF_HEIGHT + 2 or int(scene.time * 6) % 2:
            return
        px, py = max(5 - HALF_WIDTH, min(HALF_WIDTH - 5, x)), max(5 - HALF_HEIGHT, min(HALF_HEIGHT - 5, y))
        pygame.draw.circle(scene.fx.over, INK, scene.fx.ToCanvas((px, py)), 4)
        pygame.draw.circle(scene.fx.over, COLORS[nightmare.kind], scene.fx.ToCanvas((px, py)), 2)
