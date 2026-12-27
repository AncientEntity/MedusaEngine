"""Pictures and text, loaded once and shared. Everything here is a plain Surface, made on first use as it needs the display."""
import math

import pygame

from game.course import NONE, BLUE, RED

FONT = "game/art/thistle.ttf"
TEAM_NAMES = {NONE: "none", BLUE: "blue", RED: "red"}

INK = (24, 26, 42)
CREAM = (246, 234, 204)
GOLD = (244, 190, 72)
DEW = (120, 206, 250)
GREY = (150, 146, 160)
GOOD = (150, 224, 130)
BAD = (255, 132, 104)
BROWN = (92, 62, 58)
TEAM_COLORS = {NONE: (230, 220, 196), BLUE: (92, 158, 244), RED: (244, 122, 74)}

_images = {}
_sheets = {}
_texts = {}
_fonts = {}
_slices = {}


def Image(name):
    if name not in _images:
        _images[name] = pygame.image.load(f"game/art/{name}.png").convert_alpha()
    return _images[name]

def Frames(name, width, height):
    """Cuts a sheet into frames, left to right then down."""
    if name not in _sheets:
        sheet = Image(name)
        _sheets[name] = [sheet.subsurface((x, y, width, height)) for y in range(0, sheet.get_height(), height) for x in range(0, sheet.get_width(), width)]
    return _sheets[name]

def White(name, width, height):
    """The same frames in solid white, for hit flashes."""
    key = name + "/white"
    if key not in _sheets:
        _sheets[key] = []
        for frame in Frames(name, width, height):
            frame = frame.copy()
            frame.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            _sheets[key].append(frame)
    return _sheets[key]

def Facing(angle):      # Index into the 16 directions of a beetle sheet
    return round(angle / math.tau * 16) % 16

def Text(text, color=CREAM, size=10, shadow=INK):
    key = (text, color, size, shadow)
    if key not in _texts:
        if len(_texts) > 600:
            _texts.clear()
        if size not in _fonts:
            _fonts[size] = pygame.font.Font(FONT, size)
        front = _fonts[size].render(text, False, color)
        if shadow:
            step = size // 10
            surface = pygame.Surface((front.get_width() + step, front.get_height() + step), pygame.SRCALPHA)
            surface.blit(_fonts[size].render(text, False, shadow), (step, step))
            surface.blit(front, (0, 0))
            front = surface
        _texts[key] = front
    return _texts[key]

def DrawText(target, text, x, y, color=CREAM, size=10, align=0.0, shadow=INK):
    """align is 0 for x at the left, 0.5 for the middle and 1 for the right."""
    surface = Text(text, color, size, shadow)
    target.blit(surface, (int(x - surface.get_width() * align), int(y)))
    return surface.get_width()

def Slice(name, width, height, corner=6):
    """Stretches a small frame picture to any size without stretching its corners."""
    key = (name, width, height)
    if key not in _slices:
        source = Image(name)
        size = source.get_width()
        out = pygame.Surface((width, height), pygame.SRCALPHA)
        inner = size - corner * 2
        for sx, sw, dx, dw in ((0, corner, 0, corner), (corner, inner, corner, width - corner * 2), (size - corner, corner, width - corner, corner)):
            for sy, sh, dy, dh in ((0, corner, 0, corner), (corner, inner, corner, height - corner * 2), (size - corner, corner, height - corner, corner)):
                if dw > 0 and dh > 0:
                    out.blit(pygame.transform.scale(source.subsurface((sx, sy, sw, sh)), (dw, dh)), (dx, dy))
        _slices[key] = out
    return _slices[key]
