import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.constants import CREAM, HALF_HEIGHT, HALF_WIDTH, INK, ORDER_OVER, ORDER_UNDER, SCREEN_HEIGHT, SCREEN_WIDTH
from game.datatypes.pixelfont import PixelFont
from game.geometry import Lerp
from game.prefabs.stitchprefabs import ShowSurface


class EffectSystem(EntitySystem):
    """Two see-through canvases, one under the cat and one over everything, that are wiped and redrawn every frame.
    Goes right after ClockSystem, so that anything updating later can draw on them."""
    def __init__(self):
        super().__init__([])
        self.under = None
        self.over = None
        self.camera = (0, 0)
        self._shake = 0.0
        self._bits = []         # [x, y, vx, vy, age, life, color, size, drag, gravity]
        self._ghosts = []       # [surface, from, to, age, life]
        self._rings = []        # [position, age, life, color, radius]
        self._popups = []       # [surface, x, y, age, life]
        self._cinches = []      # [polygon, age]
        self._faces = {}

    def OnEnable(self, currentScene : Scene):
        self.under = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.over = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        currentScene.CreateEntity("UnderCanvas", [0, 0], [ShowSurface(self.under, ORDER_UNDER, True)])
        currentScene.CreateEntity("OverCanvas", [0, 0], [ShowSurface(self.over, ORDER_OVER, True)])

    def ToCanvas(self, position):
        return round(position[0] - self.camera[0] + HALF_WIDTH), round(position[1] - self.camera[1] + HALF_HEIGHT)

    # ------------------------------------------------------------ things to call
    def Shake(self, amount):
        self._shake = max(self._shake, amount)

    def Burst(self, position, color, count=8, speed=60, life=0.45, gravity=0):
        for _ in range(count):
            angle, pace = random.uniform(0, math.tau), random.uniform(0.3, 1) * speed
            self._bits.append([position[0], position[1], math.cos(angle) * pace, math.sin(angle) * pace, 0,
                               random.uniform(0.5, 1) * life, color, random.choice((1, 2, 2, 3)), 3, gravity])

    def Fluff(self, position, color):
        """A scrap that drifts."""
        self._bits.append([position[0], position[1], random.uniform(-14, 14), random.uniform(-16, 4), 0,
                           random.uniform(0.4, 0.9), color, 2, 1.5, 26])

    def Ghost(self, surface, start, end, life=0.32):
        """A caught nightmare spinning down to nothing."""
        self._ghosts.append([surface, tuple(start), tuple(end), 0, life])

    def Ring(self, position, color, radius=22, life=0.35):
        self._rings.append([tuple(position), 0, life, color, radius])

    def Popup(self, position, text, color=CREAM, size=8, life=0.9):
        if size not in self._faces:
            self._faces[size] = PixelFont(INK).GetPygameFont(size)
        surface = self._faces[size].render(text, False, color)
        half = surface.get_width() / 2 + 3
        x = max(half - HALF_WIDTH, min(HALF_WIDTH - half, position[0]))
        self._popups.append([surface, x, max(38 - HALF_HEIGHT, position[1]), 0, life])

    def Cinch(self, polygon):
        """The flash as a loop is pulled tight."""
        self._cinches.append([polygon, 0])

    # ------------------------------------------------------------ update
    def Update(self, currentScene : Scene):
        delta = self.game.deltaTime if not currentScene.clock.paused else 0
        self.under.fill((0, 0, 0, 0))
        self.over.fill((0, 0, 0, 0))

        self._shake = max(0, self._shake - delta * 14)
        camera = RenderingSystem.instance.cameraPosition
        camera[0] = round(random.uniform(-self._shake, self._shake)) if self._shake > 0.3 else 0
        camera[1] = round(random.uniform(-self._shake, self._shake)) if self._shake > 0.3 else 0
        self.camera = tuple(camera)

        for cinch in self._cinches[:]:
            polygon, age = cinch
            cinch[1] = age = age + delta
            k = age / 0.35
            if k >= 1:
                self._cinches.remove(cinch)
                continue
            points = [self.ToCanvas(p) for p in polygon]
            if k < 0.7:
                pygame.draw.polygon(self.under, (255, 250, 230, int(210 * (1 - k / 0.7))), points)
            pygame.draw.lines(self.under, CREAM + (int(255 * (1 - k)),), True, points, 3)

        for bit in self._bits[:]:
            bit[4] += delta
            if bit[4] >= bit[5]:
                self._bits.remove(bit)
                continue
            drag = math.exp(-bit[8] * delta)
            bit[2] *= drag
            bit[3] = bit[3] * drag + bit[9] * delta
            bit[0] += bit[2] * delta
            bit[1] += bit[3] * delta
            size = bit[7] if bit[4] < bit[5] * 0.6 else 1
            self.over.fill(bit[6], (self.ToCanvas(bit), (size, size)))

        for ghost in self._ghosts[:]:
            ghost[3] += delta
            surface, start, end, age, life = ghost
            k = age / life
            if k >= 1:
                self._ghosts.remove(ghost)
                continue
            spun = pygame.transform.rotozoom(surface, k * 400, max(0.08, 1 - k * k))
            x, y = self.ToCanvas((Lerp(start[0], end[0], k * k), Lerp(start[1], end[1], k * k) - math.sin(k * math.pi) * 9))
            self.over.blit(spun, (x - spun.get_width() // 2, y - spun.get_height() // 2))

        for ring in self._rings[:]:
            ring[1] += delta
            position, age, life, color, radius = ring
            k = age / life
            if k >= 1:
                self._rings.remove(ring)
                continue
            pygame.draw.circle(self.over, tuple(color) + (int(255 * (1 - k)),), self.ToCanvas(position),
                               max(2, int(radius * (1 - (1 - k) ** 2))), 2)

        for popup in self._popups[:]:
            popup[3] += delta
            surface, x, y, age, life = popup
            if age >= life:
                self._popups.remove(popup)
                continue
            if age > life * 0.75 and int(age * 24) % 2:
                continue
            rise = 13 * (1 - math.exp(-age * 7))
            px, py = self.ToCanvas((x, y - rise))
            self.over.blit(surface, (px - surface.get_width() // 2, py - surface.get_height() // 2))
