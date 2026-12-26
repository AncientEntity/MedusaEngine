import math

import pygame

from engine.datatypes.sprites import StackedSprite
from game.keeptime.constants import INK

SCALE = 2           # Each voxel is this many pixels across
ANGLES = 72         # Turning smoothly doesn't need all 360
FILL_STEPS = 12     # Likewise for filling with colour


class InkStack(StackedSprite):
    """
    A StackedSprite with an ink outline and a shadow, which can be filled with a colour from the bottom up.
    The engine's draws all 360 angles up front. This draws each picture when it's first needed, then keeps it, as the
    game has a lot of models and most are only seen from a few angles.
    """
    _slices = {}
    _pictures = {}

    def __init__(self, name):
        super().__init__([pygame.Surface((1, 1), pygame.SRCALPHA)])
        self.name = name
        self.fill = 0.0         # How much is coloured in, from 0 to 1
        self.fillColor = None
        self.flash = False
        self.silenced = False
        self.slices = self.LoadSlices(name)
        self.height = len(self.slices)

    @staticmethod
    def LoadSlices(name):
        if name not in InkStack._slices:
            strip = pygame.image.load(f"game/keeptime/art/stacks/{name}.png").convert_alpha()
            size = strip.get_height()
            InkStack._slices[name] = [
                pygame.transform.scale(strip.subsurface((i * size, 0, size, size)), (size * SCALE, size * SCALE))
                for i in range(strip.get_width() // size)]
        return InkStack._slices[name]

    def SetModel(self, name):
        if name != self.name:
            self.name = name
            self.slices = self.LoadSlices(name)
            self.height = len(self.slices)

    def GetSprite(self):
        step = round(self.rotation % 360 / 360 * ANGLES) % ANGLES
        layers = math.ceil(math.ceil(self.fill * FILL_STEPS) / FILL_STEPS * self.height) if self.fillColor else 0
        key = (self.name, step, layers, self.fillColor if layers else None, self.flash, self.silenced)
        if key not in InkStack._pictures:
            if len(InkStack._pictures) > 6000:
                InkStack._pictures.clear()
            InkStack._pictures[key] = self.Draw(step * 360 / ANGLES, layers)
        return InkStack._pictures[key]

    def Draw(self, angle, filled):
        turned = [pygame.transform.rotate(piece, angle) for piece in self.slices]
        width, depth = turned[0].get_size()
        size = (width + 4, depth + self.height * SCALE + 4)
        body = pygame.Surface(size, pygame.SRCALPHA)
        for z, piece in enumerate(turned):
            if z < filled:
                piece.fill(self.fillColor + (0,), special_flags=pygame.BLEND_RGB_MAX)
            y = 2 + (self.height - z) * SCALE
            for lift in range(SCALE):
                body.blit(piece, (2, y - lift))
        if self.flash:
            body.fill((130, 130, 130, 0), special_flags=pygame.BLEND_RGB_ADD)
        if self.silenced:
            body = pygame.transform.grayscale(body)

        picture = pygame.Surface(size, pygame.SRCALPHA)
        shadow = pygame.mask.from_surface(turned[0]).to_surface(setcolor=INK + (70,), unsetcolor=(0, 0, 0, 0))
        picture.blit(shadow, (6, self.height * SCALE + 5))
        outline = pygame.mask.from_surface(body).to_surface(setcolor=INK + (255,), unsetcolor=(0, 0, 0, 0))
        for offset in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            picture.blit(outline, offset)
        picture.blit(body, (0, 0))
        return picture

    @property
    def lift(self):
        """How far up to draw it for its base to be on its entity's position."""
        return -self.height * SCALE / 2
