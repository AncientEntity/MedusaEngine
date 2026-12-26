import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.leadthemhome.assets import Image
from game.leadthemhome.components.seacomponents import FlareComponent, GlowComponent, MonsterComponent, ShipComponent
from game.leadthemhome.constants import (BLOOD, BONE, HALF_HEIGHT, HALF_WIDTH, LAMP, LILAC, ORDER_DARKNESS, ORDER_GLOW, ORDER_SEA,
                            ORDER_WORLD, ORDER_WORLD_END, SCREEN_SIZE, SQUASH)
from game.leadthemhome.prefabs.uiprefabs import CreateCanvas
from game.leadthemhome.systems.clocksystem import GameClock

NIGHT = (44, 50, 82)
STORM = (36, 42, 68)
DAWN = (255, 226, 205)

# The light falls off in flat steps, brightest in the middle: (size, brightness)
POOL_STEPS = ((1.0, 0.34), (0.84, 0.58), (0.64, 0.82), (0.42, 1.0))
CONE_STEPS = ((1.0, 0.16), (0.72, 0.26), (0.42, 0.38))


def _Mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _Scale(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


class AtmosphereSystem(EntitySystem):
    """The sea, the dark, and every light in it.

    Lights are added up on a separate surface, and the finished picture is multiplied by it. Then things that shine by
    themselves are drawn on top: the beam's haze, lanterns, eyes, and rain.
    """
    def __init__(self):
        super().__init__([GlowComponent, FlareComponent, MonsterComponent, ShipComponent, SpriteRenderer])
        self.removeOnHeadless = True
        self.scene = None
        self._sprites = []
        self._glows = {}
        self._light = None
        self._beam = None
        self._checker = None
        self._haze = None
        self._glints = [(random.uniform(0, 400), random.uniform(0, 240), random.uniform(0, 6), random.uniform(0.5, 1.4))
                        for i in range(150)]
        self._rain = [[random.uniform(0, 420), random.uniform(0, 260), random.uniform(0.7, 1.3)] for i in range(90)]
        self.rainAmount = 0.0

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene
        self._light = pygame.Surface(SCREEN_SIZE)
        self._beam = pygame.Surface(SCREEN_SIZE)
        self._haze = pygame.Surface(SCREEN_SIZE)
        self._checker = pygame.Surface(SCREEN_SIZE)
        self._checker.fill((255, 255, 255))
        for y in range(SCREEN_SIZE[1]):
            for x in range(y % 2, SCREEN_SIZE[0], 2):
                self._checker.set_at((x, y), (90, 90, 90))
        CreateCanvas(currentScene, self.DrawSea, ORDER_SEA)
        CreateCanvas(currentScene, self.DrawDarkness, ORDER_DARKNESS)
        CreateCanvas(currentScene, self.DrawGlow, ORDER_GLOW)

    def OnNewComponent(self, component):
        if getattr(component, "ySort", False):
            self._sprites.append(component)

    def OnDeleteComponent(self, component):
        if component in self._sprites:
            self._sprites.remove(component)

    def Update(self, currentScene: Scene):
        for renderer in self._sprites:
            depth = (renderer.parentEntity.position[1] + HALF_HEIGHT * 1.5) / (HALF_HEIGHT * 3)
            renderer.drawOrder = ORDER_WORLD + max(0, min(1, depth)) * (ORDER_WORLD_END - ORDER_WORLD)
        RenderingSystem.instance._sortedDrawOrder.sort(key=lambda component: component.drawOrder)
        storm = 1 if currentScene.night and currentScene.night.storm else 0
        self.rainAmount += (storm - self.rainAmount) * min(1, GameClock.dt * 0.8)

    @staticmethod
    def Offset():
        camera = RenderingSystem.instance.cameraPosition
        return HALF_WIDTH - camera[0], HALF_HEIGHT - camera[1]

    # ---------------------------------------- Water
    def DrawSea(self, target):
        ox, oy = self.Offset()
        sea, t = Image("sea", False), GameClock.time + 100
        size = sea.get_width()
        x0 = int(ox + t * 3 + math.sin(t * 0.5) * 3) % size - size
        y0 = int(oy + t * 1.4 + math.sin(t * 0.7) * 2) % size - size
        for y in range(y0, SCREEN_SIZE[1], size):
            for x in range(x0, SCREEN_SIZE[0], size):
                target.blit(sea, (x, y))

        leviathan = self.scene.leviathan
        if leviathan and leviathan.body > 0:
            self.DrawBody(target, ox, oy, leviathan.body)

        for x, y, phase, speed in self._glints:
            length = math.sin(t * speed + phase) * 5
            if length > 1:
                px, py = (x + ox + t * 2.2) % 410 - 5, (y + oy) % 244 - 2
                color = (226, 240, 226) if length > 4 else (150, 196, 200)
                target.fill(color, (px - length / 2, py, length, 1))

    def DrawBody(self, target, ox, oy, amount):
        """The leviathan, lying in a ring just under the water."""
        home, t = self.scene.home, GameClock.time
        for i in range(46):
            angle = i / 46 * math.tau + t * 0.06
            wave = math.sin(angle * 5 + t * 1.2) * 4
            x = home[0] + math.cos(angle) * (142 + wave) + ox
            y = home[1] - 6 + math.sin(angle) * (84 + wave) + oy
            radius = (15 + 4 * math.sin(angle * 3 + 1)) * amount
            pygame.draw.circle(target, (22, 32, 60), (x, y + 2), radius)
        for i in range(46):
            angle = i / 46 * math.tau + t * 0.06
            wave = math.sin(angle * 5 + t * 1.2) * 4
            x = home[0] + math.cos(angle) * (142 + wave) + ox
            y = home[1] - 6 + math.sin(angle) * (84 + wave) + oy
            radius = (9 + 3 * math.sin(angle * 3 + 1)) * amount
            pygame.draw.circle(target, (36, 54, 88), (x, y - 1), radius)
            if i % 2 == 0:
                pygame.draw.circle(target, (63, 107, 125), (x, y - 3), 2 * amount)

    # ---------------------------------------- Light
    def Ambient(self):
        night = self.scene.night
        color = _Mix(NIGHT, STORM, self.rainAmount)
        if night:
            if night.isDawn:
                color = _Mix(color, DAWN, min(1, night.dawn / 4.5))
            if night.flash > 0:
                color = _Mix(color, (225, 232, 255), night.flash ** 2 * 0.85)
        return _Scale(_Mix(color, DAWN, self.scene.daylight), 1)

    def Glow(self, radius, color):
        radius = max(2, int(radius))
        key = (radius, color)
        if key not in self._glows:
            if len(self._glows) > 400:
                self._glows.clear()
            surface = pygame.Surface((radius * 2, int(radius * 2 * SQUASH)))
            for size, strength in ((1.0, 0.3), (0.72, 0.62), (0.42, 1.0)):
                rect = pygame.Rect(0, 0, radius * 2 * size, radius * 2 * size * SQUASH)
                rect.center = surface.get_rect().center
                pygame.draw.ellipse(surface, _Scale(color, strength), rect)
            self._glows[key] = surface
        return self._glows[key]

    def AddGlow(self, position, radius, color):
        glow = self.Glow(radius, color)
        self._light.blit(glow, (position[0] - glow.get_width() / 2, position[1] - glow.get_height() / 2), special_flags=pygame.BLEND_ADD)

    def DrawBeam(self, ox, oy):
        """Draws the lamp's beam and its pool of light onto self._beam."""
        lamp = self.scene.lamp
        self._beam.fill((0, 0, 0))
        if lamp.power < 0.02:
            return
        t = GameClock.time
        flicker = 1 + 0.02 * math.sin(t * 13) + 0.015 * math.sin(t * 31)
        if lamp.sputtering:
            flicker *= 0.75 + 0.25 * math.sin(t * 24) * math.sin(t * 7)
        color = _Scale(_Mix((255, 192, 128), (255, 238, 210), lamp.focus), lamp.power * flicker)
        start = lamp.Position(self.scene)
        start = (start[0] + ox, start[1] + oy)
        aim = (lamp.aim[0] + ox, lamp.aim[1] + oy)
        radius = lamp.Radius(self.scene) * flicker
        across = math.atan2((aim[1] - start[1]) / SQUASH, aim[0] - start[0]) + math.pi / 2
        boost = 1 + lamp.focus * 0.9

        for i, (size, strength) in enumerate(CONE_STEPS):
            dx, dy = math.cos(across) * radius * size, math.sin(across) * radius * size * SQUASH
            narrow = 3 * size
            nx, ny = math.cos(across) * narrow, math.sin(across) * narrow
            pygame.draw.polygon(self._beam, _Scale(color, strength * boost),
                                [(start[0] - nx, start[1] - ny), (start[0] + nx, start[1] + ny),
                                 (aim[0] + dx, aim[1] + dy), (aim[0] - dx, aim[1] - dy)])
            if i == 0:
                self._beam.blit(self._checker, (0, 0), special_flags=pygame.BLEND_MULT)
        for size, strength in POOL_STEPS:
            rect = pygame.Rect(0, 0, radius * 2 * size, radius * 2 * size * SQUASH)
            rect.center = aim
            pygame.draw.ellipse(self._beam, _Scale(color, strength), rect)

    def DrawDarkness(self, target):
        ox, oy = self.Offset()
        self._light.fill(self.Ambient())
        self.DrawBeam(ox, oy)
        self._light.blit(self._beam, (0, 0), special_flags=pygame.BLEND_ADD)

        t = GameClock.time
        for glow in self.scene.components[GlowComponent]:
            position = glow.parentEntity.position
            radius = glow.radius * (1 + glow.flicker * math.sin(t * 5 + position[0]))
            self.AddGlow((position[0] + glow.offset[0] + ox, position[1] + glow.offset[1] + oy), radius, glow.color)
        for flare in self.scene.components[FlareComponent]:
            position = flare.parentEntity.position
            self.AddGlow((position[0] + ox, position[1] + oy), flare.radius * (1.15 + 0.06 * math.sin(t * 27)), (255, 150, 105))

        home, power = self.scene.home, self.scene.lamp.power
        self.AddGlow((home[0] + ox, home[1] + oy), 62, _Scale((95, 78, 52), 0.3 + 0.7 * power))
        self.AddGlow((home[0] + ox, home[1] - 60 + oy), 30, _Scale((255, 190, 110), power))
        self.AddGlow((home[0] + 14 + ox, home[1] - 11 + oy), 12, (170, 110, 50))  # The cottage window
        target.blit(self._light, (0, 0), special_flags=pygame.BLEND_MULT)

        # What's left in the air after the light has passed through it.
        self._haze.blit(self._beam, (0, 0))
        haze = int(46 + 44 * self.scene.lamp.focus)
        self._haze.fill((haze * 1.7, haze * 1.05, haze * 0.4), special_flags=pygame.BLEND_MULT)
        target.blit(self._haze, (0, 0), special_flags=pygame.BLEND_ADD)

    # ---------------------------------------- Things that shine
    def DrawGlow(self, target):
        ox, oy = self.Offset()
        t = GameClock.time
        lamp = self.scene.lamp

        if self.rainAmount > 0.03:
            self.DrawRain(target)

        for ship in self.scene.components[ShipComponent]:
            self.DrawShipLights(target, ship, ox, oy, t)
        for monster in self.scene.components[MonsterComponent]:
            self.DrawMonsterLights(target, monster, ox, oy, t)
        for flare in self.scene.components[FlareComponent]:
            x, y = flare.parentEntity.position[0] + ox, flare.parentEntity.position[1] + oy
            pygame.draw.circle(target, (255, 150, 105), (x, y), 3 + math.sin(t * 40))
            pygame.draw.circle(target, (255, 250, 230), (x, y), 2)

        if lamp.power > 0.05:
            x, y = lamp.Position(self.scene)
            glare = lamp.power * (4 + lamp.focus * 3 + math.sin(t * 17) * 0.6)
            pygame.draw.circle(target, _Scale(LAMP, 0.6 + 0.4 * lamp.power), (x + ox, y + oy), glare)
            pygame.draw.circle(target, (255, 250, 232), (x + ox, y + oy), glare * 0.6)

    def DrawShipLights(self, target, ship, ox, oy, t):
        x, y = ship.parentEntity.position[0] + ox, ship.parentEntity.position[1] + oy
        side = -1 if math.cos(ship.heading) < 0 else 1
        plague = ship.name == "plague"
        bright = (160, 255, 110) if plague else (255, 230, 160)
        lx, ly = int(x + side * 8), int(y + math.sin(ship.age * 2.2 + ship.bob) * 1.2 - 1 + ship.sinking * 7)
        target.fill((90, 160, 70) if plague else EMBER_DIM, (lx - 1, ly, 3, 1))
        target.fill((90, 160, 70) if plague else EMBER_DIM, (lx, ly - 1, 1, 3))
        target.set_at((lx, ly), bright)

        if ship.age < 3.5 and int(ship.age * 4) % 2 == 0:  # Point out new arrivals at the edge of the screen
            ax, ay = max(6, min(SCREEN_SIZE[0] - 7, x)), max(6, min(SCREEN_SIZE[1] - 7, y))
            color = (143, 209, 106) if plague else LAMP
            dx, dy = math.cos(ship.heading), math.sin(ship.heading)
            pygame.draw.polygon(target, color, [(ax + dx * 5, ay + dy * 5), (ax - dx * 3 - dy * 4, ay - dy * 3 + dx * 4),
                                                (ax - dx * 3 + dy * 4, ay - dy * 3 - dx * 4)])
        if ship.heldBy or ship.sinking > 0:
            self.DrawMeter(target, x, y + 9, 1 - ship.sinking, BLOOD if int(t * 8) % 2 else BONE)

    def DrawMonsterLights(self, target, monster, ox, oy, t):
        x, y = monster.parentEntity.position[0] + ox, monster.parentEntity.position[1] + oy
        renderer = monster.parentEntity.GetComponent(SpriteRenderer)
        x, y = int(x + renderer.offset[0]), int(y + renderer.offset[1])
        if monster.name == "husk" and monster.age % 4 > 0.15:
            for eye in (-1, 2):
                target.fill((255, 70, 60), (x + eye - 1, y - 2, 1, 1))
        elif monster.name == "moth":
            for wing in (-1, 1):
                target.set_at((x + wing * 5 - (wing < 0), y - 2), BLOOD if monster.angry else LILAC)
        elif monster.name == "siren":
            if monster.lit or monster.burning > 0:
                target.fill((255, 70, 60), (x - 3, y - 4, 2, 1))
                target.fill((255, 70, 60), (x + 1, y - 4, 2, 1))
            else:
                pygame.draw.circle(target, (255, 214, 140), (x, y - 14 + math.sin(t * 2)), 2)
        elif monster.name in ("eye", "heart") and monster.vulnerable:
            size = 2 if monster.name == "heart" else 1
            pygame.draw.circle(target, (255, 120, 60), (x, y), 9 * size + math.sin(t * 6), 1)
        if monster.health < monster.kind.health and monster.name not in ("moth", "spit", "heart"):
            self.DrawMeter(target, x, y + (17 if monster.name == "eye" else 11), max(0, monster.health / monster.kind.health), LAMP)

    @staticmethod
    def DrawMeter(target, x, y, amount, color):
        target.fill((13, 14, 28), (x - 8, y, 16, 3))
        target.fill(color, (x - 7, y + 1, 14 * amount, 1))

    def DrawRain(self, target):
        dt = GameClock.dt
        for drop in self._rain[:int(len(self._rain) * self.rainAmount)]:
            drop[0] -= 90 * dt * drop[2]
            drop[1] += 330 * dt * drop[2]
            if drop[1] > 250:
                drop[0], drop[1] = random.uniform(0, 460), -10
            pygame.draw.line(target, (70, 86, 124), (drop[0], drop[1]), (drop[0] - 2, drop[1] + 7 * drop[2]))


EMBER_DIM = (190, 115, 60)
