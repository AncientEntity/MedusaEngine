"""Everything that makes a hit feel like a hit: particles, tyre marks, rain, camera shake and smashed street furniture."""
import math
import random
from collections import deque

import pygame

from engine.ecs import Component, EntitySystem, Scene
from game.deadheat import pixelfont
from game.deadheat.city import City
from game.deadheat.citymap import *
from game.deadheat.components.car import CarComponent
from game.deadheat.palette import *
from game.deadheat.sound import Audio, SoundSystem
from game.deadheat.systems.driving import DRIFT_SLIP
from game.deadheat.systems.rendering import CanvasComponent, NoirRenderingSystem, VIEW_H, VIEW_W
from game.deadheat.systems.world import *


class PropComponent(Component):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.broken = False


PROP_ART = {
    # kind: (width, height, main, light, debris)
    "bin": (9, 9, (70, 92, 96), (110, 138, 136), "paper"), "crate": (13, 13, (150, 104, 66), (196, 146, 92), "wood"),
    "barrel": (12, 12, (120, 70, 58), (170, 110, 78), "wood"), "hydrant": (8, 8, (206, 52, 72), (255, 120, 120), "water"),
    "paper": (11, 9, (64, 104, 200), (130, 160, 230), "paper"), "mailbox": (10, 9, (206, 52, 72), (240, 226, 192), "paper"),
    "board": (17, 7, (156, 118, 82), (206, 166, 116), "wood"),
}
DEBRIS = {"paper": (CREAM, PAPER, (200, 200, 210)), "wood": ((150, 104, 66), (196, 146, 92), (110, 74, 54)), "water": (CYAN, (180, 230, 240), (120, 170, 210))}


class EffectsSystem(EntitySystem):
    def __init__(self, clock):
        super().__init__([PropComponent, CarComponent])
        self.clock = clock
        self.player = None      # CarComponent the camera and sounds follow
        self.focus = None       # Where the camera goes with no player
        self.rain = False
        self.shake = 0.0
        self.sparks = []        # [x, y, vx, vy, life, full life, colour, size, drag, rises]
        self.floats = []        # Words that pop up in the world: [text, x, y, life, colour]
        self.skids = deque(maxlen=700)
        self.lastWheel = {}
        self.drops = [[random.random() * VIEW_W, random.random() * VIEW_H, random.uniform(0.7, 1.3)] for _ in range(110)]
        self.fountains = []
        self.onSmash = []
        self.onNearMiss = []
        self.flash = 0.0
        self.zoomOut = 0.0

    def OnEnable(self, currentScene : Scene):
        for kind, x, y in City.Get().props:
            currentScene.CreateEntity("Prop " + kind, [x, y], [PropComponent(kind)])
        self.scene = currentScene
        self.soundSystem = currentScene.GetSystemByClass(SoundSystem)
        self.view = currentScene.GetSystemByClass(NoirRenderingSystem)
        for draw, order in ((self.DrawSkids, ORDER_SKIDS), (self.DrawProps, ORDER_PROPS), (self.DrawSparks, ORDER_SMOKE), (self.DrawWeather, ORDER_WEATHER)):
            currentScene.CreateEntity("Effects canvas", [0, 0], [CanvasComponent(draw, order)])
        self.propArt = {}
        for kind, (w, h, main, light, _) in PROP_ART.items():
            s = pygame.Surface((w + 3, h + 6), pygame.SRCALPHA)
            pygame.draw.rect(s, (6, 7, 16, 130), (3, 5, w, h))
            pygame.draw.rect(s, tuple(int(c * 0.5) for c in main), (0, 4, w, h))
            pygame.draw.rect(s, main, (0, 0, w, h))
            pygame.draw.rect(s, light, (1, 1, w - 2, 2))
            if kind in ("crate", "board"):
                pygame.draw.rect(s, tuple(int(c * 0.6) for c in main), (0, 0, w, h), 1)
                pygame.draw.line(s, light, (1, 1), (w - 2, h - 2))
            self.propArt[kind] = s
        self.vignette = self._Vignette()

    @staticmethod
    def _Vignette():
        small = pygame.Surface((64, 36), pygame.SRCALPHA)
        for y in range(36):
            for x in range(64):
                d = math.hypot((x - 31.5) / 32, (y - 17.5) / 18)
                small.set_at((x, y), (6, 6, 20, int(max(0, min(1, (d - 0.72) / 0.75)) * 150)))
        return pygame.transform.smoothscale(small, (VIEW_W, VIEW_H)).convert_alpha()

    # ------------------------------------------------------------------ things other systems call
    def Shake(self, amount):
        self.shake = min(14, max(self.shake, amount))

    def Float(self, text, x, y, colour=AMBER):
        self.floats.append([text, x, y, 1.0, colour])

    def Burst(self, x, y, count, colours, speed, life=0.5, size=2, drag=3.0, rise=0.0):
        for _ in range(count):
            angle, s = random.random() * math.tau, random.uniform(0.2, 1) * speed
            t = random.uniform(0.5, 1) * life
            self.sparks.append([x, y, math.cos(angle) * s, math.sin(angle) * s, t, t, random.choice(colours), size, drag, rise])

    # ------------------------------------------------------------------ simulation
    def Update(self, currentScene : Scene):
        dt = self.clock.dt
        real = self.game.deltaTime
        self.shake = max(0.0, self.shake - self.shake * 7 * real - 0.5 * real)
        self.flash = max(0.0, self.flash - real * 3)
        cars = currentScene.components[CarComponent]
        if dt > 0:
            for car in cars:
                self.CarEffects(car, dt)
            self.SmashProps(currentScene, cars)
            for s in self.sparks:
                s[0] += s[2] * dt
                s[1] += (s[3] - s[9]) * dt
                fade = max(0.0, 1 - s[8] * dt)
                s[2] *= fade
                s[3] *= fade
                s[4] -= dt
            self.sparks = [s for s in self.sparks if s[4] > 0][-420:]
            for f in self.floats:
                f[2] -= 26 * dt
                f[3] -= dt
            self.floats = [f for f in self.floats if f[3] > 0]
            for f in self.fountains:
                f[2] -= dt
                if random.random() < dt * 40:
                    self.sparks.append([f[0], f[1], random.uniform(-26, 26), random.uniform(-26, 26), 0.5, 0.5, random.choice(DEBRIS["water"]), 2, 1.0, 40])
            self.fountains = [f for f in self.fountains if f[2] > 0]
        self.MoveCamera(real)

    def MoveCamera(self, real):
        camera = self.view.cameraPosition
        if self.player:
            x, y = self.player.parentEntity.position
            vx, vy = self.player.velocity
            goal = (x + vx * 0.34, y + vy * 0.26)
        elif self.focus:
            goal = self.focus
        else:
            return
        self.smooth = getattr(self, "smooth", list(goal))
        rate = 1 - math.exp(-5.0 * real)
        if math.dist(self.smooth, goal) > 700:
            self.smooth = list(goal)
        self.smooth[0] += (goal[0] - self.smooth[0]) * rate
        self.smooth[1] += (goal[1] - self.smooth[1]) * rate
        jx, jy = (random.uniform(-1, 1) * self.shake, random.uniform(-1, 1) * self.shake) if self.shake > 0.3 else (0, 0)
        camera[0] = min(max(self.smooth[0], VIEW_W / 2), WORLD_W - VIEW_W / 2) + jx
        camera[1] = min(max(self.smooth[1], VIEW_H / 2), WORLD_H - VIEW_H / 2) + jy

    def SnapCamera(self):
        if self.player:
            self.smooth = list(self.player.parentEntity.position)
        elif self.focus:
            self.smooth = list(self.focus)

    def CarEffects(self, car, dt):
        x, y = car.parentEntity.position
        mine = car is self.player
        near = self.view.cameraPosition and abs(x - self.view.cameraPosition[0]) < 420 and abs(y - self.view.cameraPosition[1]) < 280
        volume = 1.0 if mine else 0.45
        for event in car.events:
            if not near:
                continue
            kind = event[0]
            if kind == "hit":
                _, force, hx, hy = event
                self.Burst(hx, hy, int(3 + force / 25), (AMBER, WHITE, (255, 214, 140)), 70 + force * 0.7, 0.35, 2, 4)
                Audio.Play("crash_big" if force > 190 else "crash", min(1, 0.25 + force / 300) * volume)
                if mine:
                    self.Shake(force / 34)
                    if force > 190:
                        self.clock.Hit(0.05)
            elif kind == "jump":
                Audio.Play("jump", 0.8 * volume)
                self.Burst(x, y, 14, (PAPER, STEEL), 90, 0.5, 3)
                if mine:
                    self.Float("AIRBORNE!", x, y - 20, CYAN)
            elif kind == "land":
                Audio.Play("land", 0.9 * volume)
                self.Burst(x, y, 22, (FOG, STEEL, AMBER), 130, 0.5, 3)
                if mine:
                    self.Shake(9)
                    self.clock.Hit(0.05)
            elif kind == "splash":
                Audio.Play("splash", volume)
                self.Burst(x, y, 40, DEBRIS["water"], 150, 0.8, 3, 2, 30)
                if mine:
                    self.Shake(7)
                    self.Float("TOO SLOW! HIT THE RAMP HARDER", x, y - 24, CYAN)
        car.events.clear()
        if not near or car.air or car.sinking > 0:
            self.lastWheel.pop(id(car), None)
            if mine and self.soundSystem:
                self.soundSystem.screech = 0
            return
        speed = car.Speed()
        cos, sin = math.cos(car.heading), math.sin(car.heading)
        sliding = (car.slip > DRIFT_SLIP or (car.handbrake and speed > 90) or car.spin > 0) and speed > 60
        if mine and self.soundSystem:
            self.soundSystem.screech = min(1, car.slip / 190) if sliding else 0
        wheels = [(x - cos * 9 - sin * o, y - sin * 9 + cos * o) for o in (-5, 5)]
        if sliding:
            last = self.lastWheel.get(id(car))
            if last and math.dist(last[0], wheels[0]) < 40:
                self.skids.append((*last[0], *wheels[0]))
                self.skids.append((*last[1], *wheels[1]))
            self.lastWheel[id(car)] = wheels
            if random.random() < dt * 40:
                wx, wy = random.choice(wheels)
                self.sparks.append([wx, wy, random.uniform(-14, 14), random.uniform(-14, 14), 0.55, 0.55, random.choice(((150, 150, 172), (120, 122, 150))), 4, 1.5, 8])
        else:
            self.lastWheel.pop(id(car), None)
        dusty = {S_MUD: ((110, 78, 62), (84, 60, 52)), S_CINDER: ((120, 108, 110), (226, 120, 60)), S_GRASS: ((52, 98, 82), (44, 84, 74)),
                 S_MARKET: ((160, 190, 200), (122, 104, 92)), S_DRAIN: ((96, 176, 104), (120, 170, 160))}.get(car.surface)
        if dusty and speed > 80 and random.random() < dt * 45:
            wx, wy = random.choice(wheels)
            self.sparks.append([wx, wy, -car.velocity[0] * 0.15 + random.uniform(-30, 30), -car.velocity[1] * 0.15 + random.uniform(-30, 30), 0.5, 0.5, random.choice(dusty), 3, 2, 10])
        elif self.rain and speed > 120 and random.random() < dt * 30:
            wx, wy = random.choice(wheels)
            self.sparks.append([wx, wy, random.uniform(-26, 26), random.uniform(-26, 26), 0.3, 0.3, (130, 160, 190), 2, 2, 0])

    def SmashProps(self, currentScene, cars):
        smashers = [c for c in cars if c.kind == "CLEANER" or c is self.player]
        for prop in currentScene.components[PropComponent]:
            if prop.broken:
                continue
            px, py = prop.parentEntity.position
            for car in smashers:
                x, y = car.parentEntity.position
                if abs(x - px) < 20 and abs(y - py) < 20 and not car.air and car.Speed() > 40:
                    prop.broken = True
                    colours = DEBRIS[PROP_ART[prop.kind][4]]
                    vx, vy = car.velocity
                    for _ in range(12):
                        life = random.uniform(0.4, 0.9)
                        self.sparks.append([px, py, vx * random.uniform(0.3, 0.9) + random.uniform(-70, 70), vy * random.uniform(0.3, 0.9) + random.uniform(-70, 70),
                                            life, life, random.choice(colours), random.choice((2, 3, 4)), 3, 0])
                    if prop.kind == "hydrant":
                        self.fountains.append([px, py, 9])
                    slow = 0.985 if car.kind == "VAN" else 0.95
                    car.velocity[0] *= slow
                    car.velocity[1] *= slow
                    if car is self.player:
                        Audio.Play("smash_wood" if PROP_ART[prop.kind][4] == "wood" else "smash", 0.6)
                        self.Shake(2.5)
                        for func in self.onSmash:
                            func(prop)
                    break

    def ResetProps(self):
        for prop in self.scene.components[PropComponent]:
            prop.broken = False
        self.fountains.clear()

    # ------------------------------------------------------------------ drawing
    def DrawSkids(self, target, camera):
        cx, cy = camera
        for x0, y0, x1, y1 in self.skids:
            if -20 < x0 - cx < VIEW_W + 20 and -20 < y0 - cy < VIEW_H + 20:
                pygame.draw.line(target, (24, 24, 40), (x0 - cx, y0 - cy), (x1 - cx, y1 - cy), 3)

    def DrawProps(self, target, camera):
        for prop in self.scene.components.get(PropComponent, []):
            if not prop.broken:
                x, y = prop.parentEntity.position
                x, y = x - camera[0], y - camera[1]
                if -16 < x < VIEW_W + 16 and -16 < y < VIEW_H + 16:
                    art = self.propArt[prop.kind]
                    target.blit(art, (x - art.get_width() // 2, y - art.get_height() // 2))

    def DrawSparks(self, target, camera):
        cx, cy = camera
        for s in self.sparks:
            part = s[4] / s[5]
            size = max(1, round(s[7] * (0.4 + part * 0.6)))
            target.fill(s[6], (s[0] - cx - size // 2, s[1] - cy - size // 2, size, size))

    def DrawWeather(self, target, camera):
        dt = self.clock.dt
        if self.rain:
            for d in self.drops:
                d[0] = (d[0] - 90 * dt * d[2]) % VIEW_W
                d[1] = (d[1] + 520 * dt * d[2]) % VIEW_H
                pygame.draw.line(target, (112, 136, 176), (d[0], d[1]), (d[0] - 2, d[1] + 10 * d[2]))
        target.blit(self.vignette, (0, 0))
        for text, x, y, life, colour in self.floats:
            if life > 0.25 or int(life * 30) % 2:
                pixelfont.Draw(target, text, int(x - camera[0]), int(y - camera[1]), colour, 1 if len(text) > 12 else 2, "center", INK)
        if self.flash > 0:
            veil = pygame.Surface((VIEW_W, VIEW_H))
            veil.fill(CREAM)
            veil.set_alpha(int(self.flash * 160))
            target.blit(veil, (0, 0))
