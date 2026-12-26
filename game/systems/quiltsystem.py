import random

import pygame

from engine.ecs import EntitySystem, Scene
from game.assets import GetFrames, GetImage, Silhouette
from game.constants import CREAM, INK, ORDER_QUILT, ORDER_VIGNETTE, ORDER_WINDOW_LIGHT, SCREEN_HEIGHT, SCREEN_WIDTH
from game.geometry import Lerp, LerpColor
from game.prefabs.stitchprefabs import ShowSurface

FABRIC_COUNT = 8
MARGIN = 16             # Quilt beyond each edge of the screen, for when the camera shakes
NIGHT_TINT = (116, 104, 178)
DAWN_TINT = (236, 208, 206)
MOONLIGHT = (120, 150, 255)
SUNLIGHT = (255, 196, 120)


class QuiltSystem(EntitySystem):
    """The bed itself. Every successful loop is sewn onto it for good."""
    def __init__(self, picture=None):
        super().__init__([])
        self.picture = picture          # A finished quilt to start from
        self.surface = None             # In full daylight colors
        self._shown = None              # What is on screen: the same, tinted for the time of night
        self._covered = None
        self._fabrics = []
        self._lastFabric = -1
        self._light = 0.0
        self._windowEntity = None
        self._windowRenderer = None

    def OnEnable(self, currentScene : Scene):
        self.surface = GetImage("cloth").copy().convert()
        if self.picture:
            self.surface.blit(self.picture, (MARGIN, MARGIN))
        self._shown = self.surface.copy()
        self._covered = pygame.mask.Mask((SCREEN_WIDTH, SCREEN_HEIGHT))
        for tile in GetFrames("fabrics", FABRIC_COUNT):
            sheet = pygame.Surface(self.surface.get_size(), pygame.SRCALPHA)
            for x in range(0, sheet.get_width(), 16):
                for y in range(0, sheet.get_height(), 16):
                    sheet.blit(tile, (x, y))
            self._fabrics.append(sheet)
        currentScene.CreateEntity("Quilt", [0, 0], [ShowSurface(self._shown, ORDER_QUILT)])
        self._windowRenderer = ShowSurface(None, ORDER_WINDOW_LIGHT)
        self._windowEntity = currentScene.CreateEntity("WindowLight", [0, 0], [self._windowRenderer])
        currentScene.CreateEntity("Vignette", [0, 0], [ShowSurface(GetImage("vignette"), ORDER_VIGNETTE, True)])
        self.SetLight(0)

    def SetLight(self, amount):
        """0 is the dead of night, 1 is dawn, and 2 is broad daylight."""
        self._light = amount
        self._Repaint()
        # The renderer cannot add light, but a pale, mostly transparent shape looks close enough.
        color = LerpColor(MOONLIGHT, SUNLIGHT, min(1, amount)) + (int(Lerp(40, 80, min(1, amount))),)
        self._windowRenderer.sprite = pygame.mask.from_surface(GetImage("window"), 100).to_surface(
            setcolor=color, unsetcolor=(0, 0, 0, 0))
        self._windowEntity.position = [Lerp(-95, 80, min(1, amount)), 0]

    def _Repaint(self, area=None):
        self._shown.blit(self.surface, area.topleft if area else (0, 0), area)
        if self._light < 2:
            tint = LerpColor(NIGHT_TINT, DAWN_TINT, self._light) if self._light <= 1 else \
                LerpColor(DAWN_TINT, (255, 255, 255), self._light - 1)
            self._shown.fill(tint, area, special_flags=pygame.BLEND_RGB_MULT)

    def Sew(self, polygon, motif=None):
        """Adds a patch. The motif is a small picture stitched into the middle."""
        offset = (SCREEN_WIDTH // 2 + MARGIN, SCREEN_HEIGHT // 2 + MARGIN)
        points = [(round(x + offset[0]), round(y + offset[1])) for x, y in polygon]
        fabric = random.choice([i for i in range(FABRIC_COUNT) if i != self._lastFabric])
        self._lastFabric = fabric

        patch = pygame.Surface(self.surface.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(patch, (255, 255, 255, 255), points)
        self._covered.draw(pygame.mask.from_surface(patch), (-MARGIN, -MARGIN))
        patch.blit(self._fabrics[fabric], (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        if motif:
            middle = (round(sum(p[0] for p in points) / len(points)), round(sum(p[1] for p in points) / len(points)))
            corner = (middle[0] - motif.get_width() // 2, middle[1] - motif.get_height() // 2)
            patch.blit(Silhouette(motif, INK, 70), corner)
            outline = [(corner[0] + x, corner[1] + y) for x, y in pygame.mask.from_surface(motif, 100).outline()]
            for i, point in enumerate(outline):
                if i % 4 < 2 and patch.get_rect().collidepoint(point):
                    patch.set_at(point, CREAM + (255,))
        shadow = pygame.Surface(patch.get_size(), pygame.SRCALPHA)
        pygame.draw.lines(shadow, INK + (120,), True, [(x + 1, y + 2) for x, y in points], 3)
        self.surface.blit(shadow, (0, 0))
        self.surface.blit(patch, (0, 0))
        pygame.draw.lines(self.surface, LerpColor(INK, (90, 60, 110), 0.5), True, points, 1)

        # Running stitch, a little way in from the edge.
        cx, cy = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
        inner = []
        for x, y in points:
            length = max(1, ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5)
            shrink = max(0, length - 3) / length
            inner.append((cx + (x - cx) * shrink, cy + (y - cy) * shrink))
        for i in range(0, len(inner) - 1, 2):
            pygame.draw.line(self.surface, CREAM, inner[i], inner[i + 1])
        self._Repaint(patch.get_bounding_rect().inflate(10, 10).clip(self.surface.get_rect()))

    def IsPatched(self, position):
        x, y = int(position[0] + SCREEN_WIDTH // 2), int(position[1] + SCREEN_HEIGHT // 2)
        return 0 <= x < SCREEN_WIDTH and 0 <= y < SCREEN_HEIGHT and bool(self._covered.get_at((x, y)))

    def GetCoverage(self):
        return self._covered.count() / (SCREEN_WIDTH * SCREEN_HEIGHT)

    def GetPicture(self):
        return self.surface.subsurface((MARGIN, MARGIN, SCREEN_WIDTH, SCREEN_HEIGHT)).copy()

