"""Draws the city: ground, cars, buildings that lean away from the camera, trees and signs."""
import math
import random

import pygame

from engine.ecs import Component, EntitySystem, Scene
from game.deadheat import carart, pixelfont
from game.deadheat.city import City
from game.deadheat.citymap import *
from game.deadheat.components.car import CarComponent
from game.deadheat.palette import *
from game.deadheat.systems.rendering import CanvasComponent, VIEW_H, VIEW_W

ORDER_GROUND, ORDER_SKIDS, ORDER_GLOW, ORDER_PROPS, ORDER_CARS, ORDER_SMOKE = 0, 1, 2, 3, 4, 5
ORDER_BUILDINGS, ORDER_BEACONS, ORDER_WEATHER, ORDER_HUD, ORDER_PANEL, ORDER_FADE = 10, 13, 15, 100, 200, 300

WALL_STYLES = {
    "brick": ((92, 58, 70), (60, 38, 56), (72, 46, 60)), "slate": ((66, 72, 104), (42, 46, 76), (54, 60, 90)),
    "stone": ((104, 100, 112), (66, 64, 84), (84, 82, 98)), "plum": ((82, 54, 92), (52, 36, 66), (66, 44, 78)),
    "viaduct": ((110, 72, 72), (70, 46, 58), (128, 92, 84)), "wagon": ((128, 62, 58), (82, 40, 50), (150, 80, 66)),
    "place": ((108, 92, 96), (68, 58, 76), (88, 76, 88)),
}


class Building:
    def __init__(self, data, rng):
        x, y, w, h, height, style = data
        self.rect = pygame.Rect(x, y, w, h)
        self.k = 1 + height
        self.node = style[6:] if style.startswith("place:") else None
        style = "place" if self.node else style
        self.style = style
        self.light, self.dark, roof = WALL_STYLES[style]
        self.roof = self._Roof(roof, rng)
        self.reach = int(400 * height + 20)
        self.windows = [[rng.random() < 0.34 for _ in range(40)] for _ in range(4)] if style not in ("viaduct", "wagon") else None
        self.glass = rng.choice(((248, 196, 104), (240, 178, 84), (255, 214, 140), (150, 200, 214)))
        self.sign = None
        if self.node:
            name = PLACES[self.node][1]
            scale = 2 if pixelfont.Width(name, 2) < self.roof.get_width() - 16 else 1
            colour = NEON[PLACES[self.node][3]]
            self.sign = pixelfont.Render(name, colour, scale)
            self.signDim = pixelfont.Render(name, tuple(int(c * 0.35) for c in colour), scale)
            self.signGlow = pygame.transform.smoothscale(self.sign, (max(1, self.sign.get_width() // 4), max(1, self.sign.get_height() // 4)))
            self.signGlow = pygame.transform.smoothscale(self.signGlow, (self.sign.get_width() + 10, self.sign.get_height() + 10))
            self.signGlow.set_alpha(150)
            self.flicker = rng.random() * 10

    def _Roof(self, colour, rng):
        w, h = max(4, int(self.rect.w * self.k)), max(4, int(self.rect.h * self.k))
        s = pygame.Surface((w, h))
        dark = tuple(int(c * 0.52) for c in colour)
        mid = tuple(int(c * 0.86) for c in colour)
        s.fill(mid)
        if self.style == "viaduct":
            s.fill((60, 54, 66))
            across = w >= h
            for i in range(0, w if across else h, 9):
                pygame.draw.rect(s, (84, 62, 60), (i, 8, 4, h - 16) if across else (8, i, w - 16, 4))
            for off in (0.34, 0.66):
                if across:
                    pygame.draw.line(s, (156, 154, 170), (0, int(h * off)), (w, int(h * off)), 2)
                else:
                    pygame.draw.line(s, (156, 154, 170), (int(w * off), 0), (int(w * off), h), 2)
            return s.convert()
        if self.style == "wagon":
            s.fill(colour)
            for i in range(6, w, 12):
                pygame.draw.line(s, dark, (i, 2), (i, h - 3))
            pygame.draw.rect(s, dark, (0, 0, w, h), 2)
            return s.convert()
        for _ in range(w * h // 380):
            s.fill(tuple(int(c * 0.76) for c in colour), (rng.randrange(w), rng.randrange(h), rng.randint(2, 9), 2))
        pygame.draw.rect(s, colour, (0, 0, w, h), 3)
        pygame.draw.rect(s, dark, (3, 3, w - 6, h - 6), 2)
        if not self.node:
            for _ in range(max(1, w * h // 6500)):  # vents, tanks and skylights
                bw, bh = rng.randint(10, 22), rng.randint(8, 18)
                if w - bw < 26 or h - bh < 26:
                    continue
                bx, by = rng.randint(10, w - bw - 12), rng.randint(10, h - bh - 12)
                kind = rng.random()
                pygame.draw.rect(s, dark, (bx + 3, by + 3, bw, bh))
                if kind < 0.45:
                    pygame.draw.rect(s, colour, (bx, by, bw, bh))
                    for i in range(2, bh - 1, 3):
                        pygame.draw.line(s, dark, (bx + 2, by + i), (bx + bw - 3, by + i))
                elif kind < 0.75:
                    pygame.draw.rect(s, (222, 168, 92) if rng.random() < 0.5 else (70, 90, 120), (bx, by, bw, bh))
                    pygame.draw.rect(s, dark, (bx, by, bw, bh), 1)
                    pygame.draw.line(s, dark, (bx + bw // 2, by), (bx + bw // 2, by + bh))
                else:
                    r = min(bw, bh) // 2 + 2
                    pygame.draw.circle(s, dark, (bx + r + 2, by + r + 2), r)
                    pygame.draw.circle(s, (120, 84, 70), (bx + r, by + r), r)
                    pygame.draw.circle(s, (150, 108, 84), (bx + r - 1, by + r - 1), r // 2)
        return s.convert()


class WorldArt:
    """Loaded once for the life of the program."""
    _loaded = None

    def __init__(self):
        self.ground = pygame.image.load("game/deadheat/art/city.png").convert()
        self.map = pygame.image.load("game/deadheat/art/city_map.png").convert()
        rng = random.Random(3)
        self.buildings = [Building(b, rng) for b in City.Get().buildings]
        self.trees = []
        for x, y, r in City.Get().trees:
            self.trees.append((x, y, self._Tree(r, rng)))

    @staticmethod
    def Get():
        if WorldArt._loaded is None:
            WorldArt._loaded = WorldArt()
        return WorldArt._loaded

    @staticmethod
    def _Tree(r, rng):
        layers = []
        for i, colour in enumerate(((20, 44, 50), (30, 66, 62), (46, 92, 74))):
            size = int(r * (1 - i * 0.24))
            s = pygame.Surface((size * 2 + 2, size * 2 + 2), pygame.SRCALPHA)
            for a in range(9):
                angle = a / 9 * math.tau + rng.random()
                pygame.draw.circle(s, colour, (size + 1 + math.cos(angle) * size * 0.45, size + 1 + math.sin(angle) * size * 0.45), size * 0.52)
            layers.append(s)
        return layers


class WorldSystem(EntitySystem):
    """Owns the canvases for the city itself. Cars are drawn from their components."""
    def __init__(self, clock):
        super().__init__([CarComponent])
        self.clock = clock
        self.removeOnHeadless = True
        self.scene = None
        self.ghost = None  # (kind, colour, x, y, heading) of an earlier attempt

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.art = WorldArt.Get()
        self.city = City.Get()
        for draw, order in ((self.DrawGround, ORDER_GROUND), (self.DrawCars, ORDER_CARS), (self.DrawBuildings, ORDER_BUILDINGS)):
            currentScene.CreateEntity("City canvas", [0, 0], [CanvasComponent(draw, order)])

    def DrawGround(self, target, camera):
        target.blit(self.art.ground, (0, 0), (camera[0], camera[1], VIEW_W, VIEW_H))
        if self.city.barriers:
            self._DrawRaisedBridge(target, camera)

    def _DrawRaisedBridge(self, target, camera):
        deck = pygame.Rect(824 - camera[0], RIVER[1] - camera[1], 112, RIVER[3])
        if not deck.colliderect(target.get_rect()):
            return
        middle = deck.inflate(0, -70)
        target.fill((24, 48, 76), middle)
        for y in range(middle.top + 8, middle.bottom, 14):
            pygame.draw.line(target, (44, 82, 108), (middle.left + (y * 7) % 60, y), (middle.left + (y * 7) % 60 + 34, y - 2))
        for y in (deck.top - 18, deck.bottom - 2):
            for i in range(8):
                pygame.draw.rect(target, RED if i % 2 else CREAM, (deck.left + i * 14, y, 14, 10))
        if int(self.clock.time * 3) % 2:
            for x in (deck.left + 4, deck.right - 8):
                for y in (deck.top - 20, deck.bottom - 4):
                    pygame.draw.circle(target, (255, 90, 90), (x + 2, y), 4)

    def DrawCars(self, target, camera):
        shadows, beams = carart.ShadowSprites(), carart.BeamSprites()
        if self.ghost:
            kind, colour, x, y, heading = self.ghost
            frame = carart.CarSprites(kind, colour)[carart.AngleIndex(heading)].copy()
            frame.fill((90, 220, 230, 110), special_flags=pygame.BLEND_RGBA_MULT)
            target.blit(frame, (x - camera[0] - 26, y - camera[1] - 34))
        cars = []
        for car in self.scene.components.get(CarComponent, []):
            x, y = car.parentEntity.position
            sx, sy = round(x) - camera[0], round(y) - camera[1]
            if -170 < sx < VIEW_W + 170 and -170 < sy < VIEW_H + 170:
                cars.append((sy, sx, car))
        cars.sort(key=lambda c: c[0])
        for sy, sx, car in cars:
            if car.headlights and car.sinking <= 0:
                target.blit(beams[carart.AngleIndex(car.heading)], (sx - 140, sy - 140), special_flags=pygame.BLEND_ADD)
        for sy, sx, car in cars:
            if car.sinking > 0:
                continue
            index = carart.AngleIndex(car.heading)
            shadow = shadows[index]
            lift = int(car.height)
            target.blit(shadow, (sx - shadow.get_width() // 2 + 2 + lift // 2, sy - shadow.get_height() // 2 + 3 + lift))
            frame = carart.CarSprites(car.kind, car.colour)[index]
            if lift > 2:
                size = 1 + lift / 90
                frame = pygame.transform.scale(frame, (int(52 * size), int(60 * size)))
            target.blit(frame, (sx - frame.get_width() // 2, sy - frame.get_height() * 34 // 60 - lift))
            if car.boosting:
                back = car.heading + math.pi
                for i in range(3):
                    fx, fy = sx + math.cos(back) * (18 + i * 5), sy + math.sin(back) * (18 + i * 5) - 3
                    pygame.draw.circle(target, (WHITE, AMBER, (226, 90, 60))[i], (fx + random.randint(-1, 1), fy + random.randint(-1, 1)), 4 - i)

    def DrawBuildings(self, target, camera):
        cx, cy = VIEW_W / 2, VIEW_H / 2
        midX, midY = camera[0] + cx, camera[1] + cy
        for x, y, layers in self.art.trees:
            sx, sy = x - camera[0], y - camera[1]
            if -40 < sx < VIEW_W + 40 and -40 < sy < VIEW_H + 40:
                for i, layer in enumerate(layers):
                    k = 1.02 + i * 0.05
                    target.blit(layer, (cx + (sx - cx) * k - layer.get_width() / 2, cy + (sy - cy) * k - layer.get_height() / 2))
        visible = []
        view = pygame.Rect(camera[0], camera[1], VIEW_W, VIEW_H)
        for b in self.art.buildings:
            if view.colliderect(b.rect.inflate(30, 30)):
                visible.append(((b.rect.centerx - midX) ** 2 + (b.rect.centery - midY) ** 2, b))
        visible.sort(key=lambda v: -v[0])
        for _, b in visible:
            self._DrawBuilding(target, b, b.rect.x - camera[0], b.rect.y - camera[1], cx, cy)

    def _DrawBuilding(self, target, b, left, top, cx, cy):
        k = b.k
        right, bottom = left + b.rect.w, top + b.rect.h
        rl, rt = cx + (left - cx) * k, cy + (top - cy) * k
        rr, rb = rl + b.roof.get_width(), rt + b.roof.get_height()
        if left > cx:
            self._Wall(target, b, (left, top), (left, bottom), (rl, rb), (rl, rt), b.light, 0)
        elif right < cx:
            self._Wall(target, b, (right, top), (right, bottom), (rr, rb), (rr, rt), b.dark, 1)
        if top > cy:
            self._Wall(target, b, (left, top), (right, top), (rr, rt), (rl, rt), b.dark, 2)
        elif bottom < cy:
            self._Wall(target, b, (left, bottom), (right, bottom), (rr, rb), (rl, rb), b.light, 3)
        target.blit(b.roof, (rl, rt))
        if b.sign:
            x, y = (rl + rr) / 2 - b.sign.get_width() / 2, (rt + rb) / 2 - b.sign.get_height() / 2
            t = (self.clock.time + b.flicker) % 9
            if 0.1 < t < 0.18 or 0.3 < t < 0.36:
                target.blit(b.signDim, (x, y))
            else:
                target.blit(b.signGlow, (x - 5, y - 5))
                target.blit(b.sign, (x, y))

    @staticmethod
    def _Wall(target, b, g0, g1, r1, r0, colour, side):
        """g0-g1 is the foot of the wall, r0-r1 the matching top edge."""
        pygame.draw.polygon(target, colour, (g0, g1, r1, r0))
        lean = abs(r0[0] - g0[0]) + abs(r0[1] - g0[1]) if side < 2 else abs(r0[1] - g0[1])
        if side < 2:
            lean = abs(r0[0] - g0[0])
        if b.windows is None or lean < 7:
            return
        length = b.rect.h if side < 2 else b.rect.w
        count = length // 15
        rows = 2 if lean < 24 else 3
        lit = b.windows[side]
        for row in range(rows):
            t = (row + 0.7) / (rows + 0.4)
            ax, ay = g0[0] + (r0[0] - g0[0]) * t, g0[1] + (r0[1] - g0[1]) * t
            bx, by = g1[0] + (r1[0] - g1[0]) * t, g1[1] + (r1[1] - g1[1]) * t
            dx, dy = (bx - ax) / count, (by - ay) / count
            for i in range(count):
                if lit[(i * 3 + row * 11) % 40]:
                    x, y = ax + dx * (i + 0.3), ay + dy * (i + 0.3)
                    pygame.draw.line(target, b.glass, (x, y), (x + dx * 0.45, y + dy * 0.45), 2 if lean < 40 else 3)
