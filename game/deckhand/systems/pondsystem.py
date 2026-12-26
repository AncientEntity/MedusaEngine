"""The water. Every card in the deck is a fish swimming here, and drawing a card means hooking one."""
import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Component, EntitySystem
from engine.input import Input
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.cards import Card
from game.deckhand.constants import *
from game.deckhand.core import ButtonSystem, Clock, DrawComponent, Fx, Mouse, Wipe
from game.deckhand.run import Run
from game.deckhand.save import Save

LEFT, RIGHT = 14, VIEW_W - 14


class FishComponent(Component):
    """A fish in the water. card is None for hazards."""
    def __init__(self, card, sheet, band, speed):
        super().__init__()
        self.card = card
        self.sheet = sheet
        self.band = band
        self.speed = speed
        self.vx = random.choice((-1, 1)) * speed
        self.vy = 0.0
        self.targetY = random.uniform(*band)
        self.turnIn = random.uniform(1, 6)
        self.dartIn = random.uniform(1, 4)
        self.phase = random.uniform(0, 4)
        self.hunting = False
        self.alert = 0.0
        self.resting = False
        self.w, self.h = 10, 8
        self.facing = 1


class StingerComponent(FishComponent):
    pass


class PondSystem(EntitySystem):
    def __init__(self):
        super().__init__([FishComponent, StingerComponent])
        self.fish = []
        self.current = 0
        self.ink = 0.0          # Fades in and out
        self.inkOn = False
        self.calm = False       # True while the player is thinking or throwing
        self._dark = None

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.pond = self
        currentScene.CreateEntity("Ink", [0, 0], [DrawComponent(self.DrawInk, ORDER_DARK)])

    # ---- adding and removing
    def AddCard(self, card, x=None, y=None, resting=False):
        species = card.species
        fish = FishComponent(card, f"fish/{card.id}", species.band, species.speed)
        frame = gfx.Frames(fish.sheet, 4)[0]
        fish.w, fish.h = frame.get_width() * .8, frame.get_height() * .75
        x = random.uniform(LEFT + 20, RIGHT - 20) if x is None else x
        y = random.uniform(*species.band) if y is None else y
        fish.resting = resting
        self._Spawn(fish, x, y)
        return fish

    def _Spawn(self, fish, x, y):
        renderer = SpriteRenderer(gfx.SpriteFrames(fish.sheet, 4)[0], drawOrder=ORDER_FISH - (3 if fish.resting else 0) + random.random())
        fish.renderer = renderer
        self.fish.append(fish)
        self.scene.CreateEntity("Fish", [x, y], [renderer, fish])

    def AddHazard(self, kind):
        if kind == "jelly":
            fish = StingerComponent(None, "stinger", (124, 212), 7)
            fish.w, fish.h = 17, 20
            others = [f.parentEntity.position[0] for f in self.fish if isinstance(f, StingerComponent)]
            x = max((random.uniform(50, 430) for _ in range(8)), key=lambda v: min([abs(v - o) for o in others] or [0]))
            self._Spawn(fish, x, random.uniform(130, 205))
        elif kind == "hunter":
            card = Card("hunter")
            card.temporary = True
            fish = self.AddCard(card, random.choice((LEFT, RIGHT)), random.uniform(150, 210))
            fish.band = (140, 215)
        Fx.Splash(random.uniform(300, 420), .8)

    def Remove(self, fish):
        if fish in self.fish:
            self.fish.remove(fish)
            if fish._registered:
                self.scene.DeleteEntity(fish.parentEntity)
            else:
                fish.renderer.enabled = False

    def ClearHazards(self):
        for fish in self.fish[:]:
            if fish.card is None or fish.card.id == "hunter":
                x, y = fish.parentEntity.position
                for _ in range(5):
                    Fx.Bubble(x, y)
                self.Remove(fish)

    def Wake(self):
        """Start of a turn: fish that have sat out their rest swim again."""
        for fish in self.fish:
            if fish.resting:
                fish.card.rest -= 1
                if fish.card.rest <= 0:
                    fish.resting = False
                    fish.targetY = random.uniform(*fish.band)

    # ---- every frame
    def Update(self, currentScene):
        dt = Clock.dt
        target = 1.0 if self.inkOn else 0.0
        self.ink += (target - self.ink) * min(1, Clock.raw * 3)
        if dt <= 0:
            return
        hook = currentScene.hook
        casting = hook.state != "idle"
        pace = 1.0 if casting else (.35 if self.calm else .7)
        bait = hook.catch
        for fish in self.fish:
            pos = fish.parentEntity.position
            if fish.resting:
                self._Rest(fish, pos, dt)
                continue
            fish.phase += dt * pace * (3 + abs(fish.vx) * .12)
            if isinstance(fish, StingerComponent):
                pos[1] += math.sin(Clock.time * 1.1 + fish.phase) * 9 * dt * pace
                pos[0] += (fish.vx + self.current * .3) * dt * pace
                if pos[0] < LEFT + 20 or pos[0] > RIGHT - 20:
                    fish.vx = abs(fish.vx) if pos[0] < 100 else -abs(fish.vx)
                fish.renderer.sprite = gfx.SpriteFrames(fish.sheet, 4)[int(fish.phase) % 4]
                continue
            speed, species = fish.speed, fish.card.species
            wantX, wantY = math.copysign(speed, fish.vx), (fish.targetY - pos[1]) * .5
            near = math.hypot(hook.x - pos[0], hook.y - pos[1]) if casting else 999
            hungry = False
            if casting and hook.state != "landing":
                dx, dy = hook.x - pos[0], hook.y - pos[1]
                if bait is None:
                    if fish.card.size >= 3 and near < 44 and not hook.big and fish.card.id != "hunter":
                        wantX, wantY = -math.copysign(speed * 2.0 + 10, dx), -dy * .6          # Suspicious
                    elif hook.glow and near < 70:
                        wantX, wantY = dx * 1.2, dy * 1.2
                elif fish.card.id == "hunter":
                    if bait.size < 4 and near < 105:
                        hungry, reach = True, 60
                elif fish.card.CanEat(bait) and near < (62 if not hook.glow else 85):
                    hungry, reach = True, 52 + speed * .7
                if hungry:
                    scale = reach / max(1, near)
                    wantX, wantY = dx * scale, dy * scale
                    if not fish.hunting:
                        fish.alert = .7
                        Audio.Play("alert", .5)
                elif bait and bait.species.lure and fish.card.size == 1 and near < 120:
                    wantX, wantY = dx * .8, dy * .8
            fish.hunting = hungry
            fish.alert = max(0, fish.alert - dt)
            if not hungry:
                if species.dart:
                    fish.dartIn -= dt * pace
                    if fish.dartIn < 0:
                        fish.dartIn = random.uniform(1.5, 4)
                        fish.vx *= 2.6
                if species.lure is False and fish.card.size == 1:
                    for other in self.fish:     # Drawn to an anglerfish's light
                        if other.card and other.card.species.lure and not other.resting:
                            o = other.parentEntity.position
                            if abs(o[0] - pos[0]) < 130:
                                wantX += (o[0] - pos[0]) * .25
                                wantY += (o[1] - 16 - pos[1]) * .25
                            break
                fish.turnIn -= dt * pace
                if fish.turnIn < 0:
                    fish.turnIn = random.uniform(3, 8)
                    fish.targetY = random.uniform(*fish.band)
                    if random.random() < .4:
                        fish.vx = -fish.vx
                        wantX = -wantX
            ease = min(1, dt * (5 if hungry else 1.8))
            fish.vx += (wantX - fish.vx) * ease
            fish.vy += (wantY - fish.vy) * ease
            pos[0] += (fish.vx + self.current * .35) * dt * (1 if hungry else pace)
            pos[1] += fish.vy * dt * (1 if hungry else pace)
            half = fish.w / 2
            if pos[0] < LEFT + half:
                pos[0], fish.vx = LEFT + half, max(abs(fish.vx), speed)
            elif pos[0] > RIGHT - half:
                pos[0], fish.vx = RIGHT - half, -max(abs(fish.vx), speed)
            pos[1] = max(SURFACE_Y + 8 + fish.h / 2, min(238, pos[1]))
            if abs(fish.vx) > 2.5:
                fish.facing = 1 if fish.vx > 0 else -1
            fish.renderer.sprite = gfx.SpriteFrames(fish.sheet, 4, fish.facing < 0)[int(fish.phase) % 4]
            if random.random() < dt * .05 * fish.card.size:
                Fx.Bubble(pos[0] + fish.facing * half, pos[1])

    def _Rest(self, fish, pos, dt):
        floor = 238 - fish.h * .2
        if pos[1] < floor:
            pos[1] += min(70, 30 + pos[1] * .1) * dt
            pos[0] += math.sin(Clock.time * 4 + fish.phase) * 12 * dt
        fish.renderer.sprite = gfx.SpriteFrames(fish.sheet, 4, fish.facing < 0, "dim")[0]
        if random.random() < dt * .25:
            Fx.Float("z", pos[0] + 4, pos[1] - 6, GREY, 1, 1.2, 14)

    def FishAt(self, x, y):
        best, bestD = None, 99
        for fish in self.fish:
            if fish.card is None:
                continue
            pos = fish.parentEntity.position
            dx, dy = abs(x - pos[0]), abs(y - pos[1])
            if dx < fish.w / 2 + 4 and dy < fish.h / 2 + 4 and dx + dy < bestD:
                best, bestD = fish, dx + dy
        return best

    def DrawInk(self, target):
        hook = self.scene.hook
        for fish in self.fish:
            if fish.alert > 0:
                x, y = fish.parentEntity.position
                gfx.Text(target, "!", x, y - fish.h / 2 - 10 - EasePop(fish.alert), YELLOW, .5, 1, outline=INK)
        if self.ink < .02:
            return
        h = VIEW_H - SURFACE_Y - 6
        if self._dark is None:
            self._dark = pygame.Surface((VIEW_W, h), pygame.SRCALPHA)
            self._holes = {}
        goggles = Run.current and Run.current.Has("goggles")
        strength = int(self.ink * (110 if goggles else 242))
        self._dark.fill((12, 11, 28, strength))
        x, y = (hook.x, hook.y) if hook.state != "idle" else (Mouse.x, max(SURFACE_Y + 20, Mouse.y))
        self._Light(x, y - SURFACE_Y - 6, 46 + math.sin(Clock.rawTime * 5) * 1.5)
        for fish in self.fish:
            if fish.card and fish.card.species.lure and not fish.resting:
                fx, fy = fish.parentEntity.position
                self._Light(fx + fish.facing * 16, fy - 10 - SURFACE_Y - 6, 26)
        target.blit(self._dark, (0, SURFACE_Y + 6))

    def _Light(self, x, y, radius):
        r = int(radius)
        if r not in self._holes:
            hole = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            for i, a in ((r, 90), (int(r * .85), 160), (int(r * .68), 255)):
                pygame.draw.circle(hole, (0, 0, 0, a), (r, r), i)
            self._holes[r] = hole
        self._dark.blit(self._holes[r], (x - r, y - r), special_flags=pygame.BLEND_RGBA_SUB)


def EasePop(t):
    return 3 * math.sin(min(1, t / .7) * math.pi)


# ------------------------------------------------------------------------------------------------ the hook
class HookSystem(EntitySystem):
    """Hold to sink, let go to reel, steer with the mouse. Whatever is on the hook is bait for something bigger."""
    CAST_TIME = 7.0

    def __init__(self):
        super().__init__([])
        self.state = "idle"         # idle, cast, landing
        self.x, self.y = 160.0, 40.0
        self.vx = self.vy = 0.0
        self.catch = None           # The Card on the hook, with its belly
        self.time = 0.0
        self.deepest = 0.0
        self.boatX = 120.0
        self.boatV = 0.0
        self.boatKick = 0.0
        self.aimX = 160.0           # Where the keyboard is steering
        self.keySteer = False
        self.gulp = 0.0
        self.facing = 1
        self.snapped = 0.0
        self.sinking = False
        self.reelSound = 0.0
        self._rotated = {}

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.hook = self
        run = Run.current
        self.fast = 1.35 if run.Has("sinker") else 1.0
        self.big = run.Has("bighook")
        self.glow = run.Has("glow")
        self.castTime = self.CAST_TIME + (3 if run.Has("longline") else 0)
        self.boat = SpriteRenderer(gfx.SpriteFrames(f"boat_{run.captain}", 4)[0], drawOrder=ORDER_BOAT)
        self.boatEntity = currentScene.CreateEntity("Boat", [self.boatX, 75], [self.boat])
        currentScene.CreateEntity("Line", [0, 0], [DrawComponent(self.DrawLine, ORDER_LINE), DrawComponent(self.DrawCatch, ORDER_CATCH)])

    def RodTip(self):
        return self.boatEntity.position[0] + 42, self.boatEntity.position[1] - 27

    def Update(self, currentScene):
        dt = Clock.dt
        battle = currentScene.battle
        self._Boat(dt)
        self.gulp = max(0, self.gulp - dt * 4)
        self.snapped = max(0, self.snapped - dt)
        if dt <= 0:
            return
        left = Input.KeyPressed(pygame.K_a) or Input.KeyPressed(pygame.K_LEFT)
        right = Input.KeyPressed(pygame.K_d) or Input.KeyPressed(pygame.K_RIGHT)
        if left or right:
            self.keySteer = True
            self.aimX = max(LEFT, min(RIGHT, self.aimX + (right - left) * 190 * dt))
        elif Mouse.moved:
            self.keySteer = False
        if not self.keySteer:
            self.aimX = Mouse.x
        held = Mouse.held or Input.KeyPressed(pygame.K_SPACE)
        if self.state == "idle":
            tipX, tipY = self.RodTip()
            self.x += (tipX - self.x) * min(1, dt * 14)
            self.y += (tipY + 16 - self.y) * min(1, dt * 14)
            if (Mouse.down or Input.KeyDown(pygame.K_SPACE)) and not Wipe.busy and not currentScene.hand.hover:
                battle.TryCast()
        elif self.state == "cast":
            self._Cast(dt, held, battle)

    def Begin(self, bait=None):
        self.state = "cast"
        self.time = self.castTime
        self.deepest = 0
        self.x = max(LEFT, min(RIGHT, self.aimX if not self.keySteer else self.RodTip()[0]))
        self.y = SURFACE_Y + 3
        self.vx, self.vy = 0, 60
        self.catch = bait
        self.started = 0.0
        Fx.Splash(self.x, .7)
        Audio.Play("cast")
        Audio.Play("plop", .7)

    def _Cast(self, dt, held, battle):
        self.time -= dt
        self.started += dt
        sinking = (held or self.started < .3) and self.time > 0
        self.sinking = sinking
        weight = self.catch.size if self.catch else 0
        speed = (74 if sinking else -(86 - weight * 7)) * self.fast
        self.vy += (speed - self.vy) * min(1, dt * 7)
        steer = max(-1, min(1, (self.aimX - self.x) / 26)) * (128 - weight * 10) * (1 + (self.fast - 1) * .6)
        self.vx += (steer - self.vx) * min(1, dt * 6)
        tug = math.sin(Clock.time * 9) * weight * 5 if weight else 0
        self.x += (self.vx + self.scene.pond.current + tug) * dt
        self.y += self.vy * dt
        self.x = max(LEFT, min(RIGHT, self.x))
        self.y = min(238, self.y)
        self.deepest = max(self.deepest, self.y - SURFACE_Y)
        if abs(self.vx) > 12:
            self.facing = 1 if self.vx > 0 else -1
        self.reelSound -= dt
        if not sinking and self.reelSound <= 0:
            self.reelSound = .09
            Audio.Play("reel", .22)
        if random.random() < dt * (7 if sinking else 4):
            Fx.Bubble(self.x, self.y, 1)
        self._Touch(battle)
        if self.state == "cast" and self.y < SURFACE_Y + 4 and not sinking:
            self._Land(battle)

    def _Touch(self, battle):
        pond = self.scene.pond
        reach = 9 if self.big else 4.5
        for fish in pond.fish[:]:
            if fish.resting:
                continue
            pos = fish.parentEntity.position
            dx, dy = abs(self.x - pos[0]), abs(self.y - pos[1])
            touching = dx < fish.w / 2 + reach and dy < fish.h / 2 + reach
            if not touching:
                continue
            if isinstance(fish, StingerComponent):
                if dx < fish.w / 2 + 1 and dy < fish.h / 2 + 1:
                    self._Snap(battle, "Cut!", "zap", "jelly")
                    return
                continue
            card = fish.card
            if card.id == "hunter" and (self.catch is None or self.catch.size < 4):
                if self.catch:
                    self._Snap(battle, "Stolen!", "chomp", "hunter")
                    fish.vx = math.copysign(90, fish.vx)
                    return
                continue
            if self.catch is None:
                if card.size == 4 and not self.big:
                    continue            # Huge fish ignore a bare hook
                self._Hook(fish)
                return
            if card.CanEat(self.catch) and card.id != "hunter":
                self._Swallow(fish, battle)
                return
            if (self.catch.species.greedy or card.id == "hunter") and self.catch.CanEat(card):
                self._Gobble(fish, battle)
                return

    def _Hook(self, fish):
        self.catch = fish.card
        self.catch.belly = []
        self.scene.pond.Remove(fish)
        self.gulp = 1
        Clock.HitStop(.05)
        Audio.Play("hook")
        Fx.Burst(self.x, self.y, 8, 60, (CREAM, FOAM), .35, 2, 0)
        Fx.Float(fish.card.name, self.x, self.y - 12, CORAL if fish.card.species.junk else CREAM)

    def _Chain(self, battle):
        n = 1 + len(self.catch.belly)
        self.gulp = 1
        Clock.HitStop(.07 + .02 * n)
        Fx.Shake(1.5 + n)
        Audio.Play("chomp")
        Audio.Play(f"chain{min(n, 5)}", .8)
        Fx.Burst(self.x, self.y, 10 + n * 5, 60 + n * 18, (YELLOW, CREAM, CORAL), .5, 2, 0)
        for _ in range(6):
            Fx.Bubble(self.x, self.y)
        Fx.floaters = [f for f in Fx.floaters if abs(f[1] - self.x) > 50 or f[2] < SURFACE_Y]     # Don't pile up on the last one
        Fx.Float("%s ×%d" % (("", "", "GULP!", "FEAST!", "BANQUET!", "LEGENDARY!")[min(n, 5)], n), self.x, self.y - 30, YELLOW, 1 if n < 3 else 2, 1.2)
        battle.Tutorial("fed")

    def _Swallow(self, fish, battle):
        eater, prey = fish.card, self.catch
        eater.belly = prey.belly + [prey]
        prey.belly = []
        self.catch = eater
        self.scene.pond.Remove(fish)
        self._Chain(battle)

    def _Gobble(self, fish, battle):
        self.catch.belly.append(fish.card)
        fish.card.belly = []
        self.scene.pond.Remove(fish)
        self._Chain(battle)

    def _Snap(self, battle, text, sound, hint):
        """The line is lost. The catch swims free, but what it swallowed is worn out."""
        self.snapped = .5
        Audio.Play(sound)
        Fx.Shake(5)
        Clock.HitStop(.08)
        Fx.Float(text, self.x, self.y - 14, CORAL, 2)
        Fx.Burst(self.x, self.y, 14, 90, (YELLOW, CORAL, CREAM), .4, 2, 0)
        self._FreeCatch(hint == "hunter")
        battle.OnCastEnd(False)
        self.state = "idle"

    def _FreeCatch(self, tired=False):
        if self.catch:
            for card in self.catch.belly + [self.catch]:
                card.belly = []
                if card.temporary and not card.species.junk:
                    continue
                if tired:
                    card.rest = 1
                self.scene.pond.AddCard(card, self.x + random.uniform(-14, 14), self.y, resting=tired)
        self.catch = None

    def _Land(self, battle):
        card, self.catch = self.catch, None
        self.state = "idle"
        Audio.Play("splash", .6)
        if card:
            Fx.Splash(self.x, 1 + card.size * .3)
            battle.OnCatch(card, self.x, SURFACE_Y)
            battle.OnCastEnd(True)
        else:
            Fx.Splash(self.x, .5)
            battle.OnCastEnd(None if self.castTime - self.time < .9 else False)

    # ---- drawing
    def _Boat(self, dt):
        run = Run.current
        want = max(46, min(196, self.aimX * .42 + 26))
        if self.state == "cast":
            want = max(46, min(196, self.x * .42 + 26))
        self.boatV += ((want - self.boatX) * 5 - self.boatV * 4.4) * dt
        self.boatX += self.boatV * dt
        self.boatKick += (0 - self.boatKick) * min(1, dt * 6)
        bob = math.sin(Clock.time * 1.9) * 1.6 + self.boatKick * .5
        self.boatEntity.position[0] = self.boatX - self.boatKick
        self.boatEntity.position[1] = 73 + bob
        self.boat.sprite = gfx.SpriteFrames(f"boat_{run.captain}", 4)[int(Clock.time * 3) % 4]

    def DrawLine(self, target):
        sx, sy = Fx.ShakeOffset()
        tx, ty = self.RodTip()
        tx, ty, hx, hy = tx - sx, ty - sy, self.x - sx, self.y - sy
        if self.snapped > 0:
            pygame.draw.line(target, CREAM, (tx, ty), (tx + 10, ty + 14))
            return
        if self.state == "cast":
            # Straight in the air, sagging behind the hook under water
            surfaceX = tx + (hx - tx) * .82
            pygame.draw.line(target, CREAM, (tx, ty), (surfaceX, SURFACE_Y))
            mid = (surfaceX * .4 + hx * .6 - self.vx * .08, (SURFACE_Y + hy) / 2)
            pygame.draw.lines(target, SILVER, False, [(surfaceX, SURFACE_Y), mid, (hx, hy - 6)])
        else:
            pygame.draw.line(target, CREAM, (tx, ty), (hx, hy - 6))
        hook = gfx.Image("hook")
        if not self.catch:
            if self.big:
                hook = gfx.TackleIcon("bighook")
            target.blit(hook, (hx - hook.get_width() // 2, hy - 7))
        if self.glow:
            pygame.draw.circle(target, YELLOW, (hx, hy), 9 + int(Clock.time * 4) % 2, 1)

    def _Rotated(self, id, frame, angle):
        key = (id, frame, angle, self.facing)
        if key not in self._rotated:
            image = gfx.Frames(f"fish/{id}", 4, self.facing < 0)[frame]
            self._rotated[key] = pygame.transform.rotate(image, angle * self.facing)
        return self._rotated[key]

    def DrawCatch(self, target):
        if self.state != "cast":
            return
        sx, sy = Fx.ShakeOffset()
        hx, hy = self.x - sx, self.y - sy
        if self.catch:
            # The fish trails behind the hook, which is in its mouth
            slope = math.degrees(math.atan2(-self.vy, abs(self.vx) + 30))
            angle = int(round(slope / 15)) * 15
            frame = int(Clock.time * 14) % 4
            image = self._Rotated(self.catch.id, frame, angle)
            length = gfx.Frames(f"fish/{self.catch.id}", 4)[0].get_width() * .42
            cx = hx - math.cos(math.radians(angle)) * length * self.facing
            cy = hy + math.sin(math.radians(angle)) * length
            if self.gulp > 0:
                k = 1 + self.gulp * .35
                image = pygame.transform.scale(image, (int(image.get_width() * k), int(image.get_height() * k)))
            target.blit(image, (cx - image.get_width() // 2, cy - image.get_height() // 2))
            if self.catch.belly:
                gfx.Text(target, f"×{1 + len(self.catch.belly)}", hx + 9, hy - 12, YELLOW, outline=INK)
        # The line running out
        left = max(0, self.time / self.castTime)
        color = AQUA if left > .3 else (CORAL if int(Clock.time * 8) % 2 else CREAM)
        gfx.Bar(target, hx - 12, hy - 20 if hy > SURFACE_Y + 26 else hy + 14, 24, 2, left, 0, color)
