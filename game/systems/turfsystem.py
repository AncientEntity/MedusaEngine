import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.course import WIDTH, HEIGHT, BLUE, RED, MOWN
from game.holes import TILE

MARGIN = 8      # The pictures reach this far past the course on each side
NAMES = {BLUE: "blue", RED: "red", MOWN: "none"}


class TurfSystem(EntitySystem):
    """Owns the picture of the course, and cuts the grass in it."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.picture = None
        self.mown = {}
        self.stamps = {}
        self._entity = None

    def OnEnable(self, currentScene : Scene):
        key = currentScene.hole.key
        self.picture = pygame.image.load(f"game/art/course_{key}.png").convert()
        for team, name in NAMES.items():
            self.mown[team] = pygame.image.load(f"game/art/course_{key}_{name}.png").convert_alpha()
        renderer = SpriteRenderer(self, drawOrder=0)
        currentScene.CreateEntity("Course", [WIDTH / 2, HEIGHT / 2], [renderer])

    def GetSprite(self):        # The renderer asks for this, as it would of a Sprite
        return self.picture

    def Stamp(self, radius):
        if radius not in self.stamps:
            stamp = pygame.Surface((radius * 2 + 1, radius * 2 + 1), pygame.SRCALPHA)
            stamp.fill((255, 255, 255, 0))
            pygame.draw.circle(stamp, (255, 255, 255, 255), (radius, radius), radius)
            self.stamps[radius] = stamp
        return self.stamps[radius]

    def Cut(self, x, y, radius, team):
        if not self.picture:
            return
        stamp = self.Stamp(radius)
        area = pygame.Rect(int(x) + MARGIN - radius, int(y) + MARGIN - radius, radius * 2 + 1, radius * 2 + 1)
        piece = pygame.Surface(area.size, pygame.SRCALPHA)
        piece.blit(self.mown[team], (0, 0), area)
        piece.blit(stamp, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.picture.blit(piece, area)
