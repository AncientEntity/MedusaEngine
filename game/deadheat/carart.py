"""Cars are stacks of flat slices, rotated and piled up to look solid. Every angle is drawn once and kept."""
import math

import pygame

from game.deadheat.palette import *

ANGLES = 64
_cache = {}
_glow = {}


def _Shade(colour, amount):
    return tuple(max(0, min(255, int(c * amount))) for c in colour)


def _Slices(kind, colour):
    paint = CAR_COLOURS[colour]
    dark, light = _Shade(paint, 0.55), _Shade(paint, 1.28)
    glass, tyre = (52, 78, 110), (18, 18, 28)
    length, width = {"ROADSTER": (32, 14), "SPECIAL": (32, 15), "SALOON": (32, 15), "TAXI": (32, 15), "VAN": (35, 17), "LIMO": (40, 15), "CLEANER": (34, 15)}[kind]
    size = (44, 22)
    x0, y0 = (size[0] - length) // 2, (size[1] - width) // 2
    slices = []

    def New():
        s = pygame.Surface(size, pygame.SRCALPHA)
        slices.append(s)
        return s

    def Body(s, c, inset=0, front=0, back=0):
        pygame.draw.rect(s, c, (x0 + back, y0 + inset, length - front - back, width - inset * 2), border_radius=3)

    for _ in range(2):
        s = New()
        for wx in (x0 + 4, x0 + length - 10):
            pygame.draw.rect(s, tyre, (wx, y0 - 1, 6, width + 2))
        Body(s, tyre, 2, 2, 2)
    s = New()
    Body(s, dark)
    for _ in range(2):
        s = New()
        Body(s, paint)
        pygame.draw.rect(s, dark, (x0 + 1, y0 + 1, length - 2, width - 2), 1, border_radius=2)
        pygame.draw.rect(s, WHITE, (x0 + length - 2, y0 + 1, 2, 3))
        pygame.draw.rect(s, WHITE, (x0 + length - 2, y0 + width - 4, 2, 3))
        pygame.draw.rect(s, RED, (x0, y0 + 1, 2, 3))
        pygame.draw.rect(s, RED, (x0, y0 + width - 4, 2, 3))
    s = New()
    Body(s, light, 1, 2, 2)
    pygame.draw.rect(s, paint, (x0 + 3, y0 + 2, length - 6, width - 4))
    if kind == "SPECIAL":
        pygame.draw.rect(s, INK, (x0 + 2, y0 + width // 2 - 2, length - 4, 2))
        pygame.draw.rect(s, INK, (x0 + 2, y0 + width // 2 + 1, length - 4, 2))
    if kind == "VAN":
        for i in range(5):
            s = New()
            pygame.draw.rect(s, dark if i % 2 else paint, (x0 + 1, y0 + 1, length - 9, width - 2), border_radius=2)
            pygame.draw.rect(s, glass, (x0 + length - 11, y0 + 2, 4, width - 4))
        s = New()
        pygame.draw.rect(s, light, (x0 + 1, y0 + 1, length - 9, width - 2), border_radius=2)
        pygame.draw.rect(s, paint, (x0 + 3, y0 + 3, length - 13, width - 6))
    else:
        cabX, cabW = {"ROADSTER": (6, 11), "SPECIAL": (7, 14), "LIMO": (7, 21)}.get(kind, (7, 16))
        open_top = kind == "ROADSTER"
        for i in range(1 if open_top else 3):
            s = New()
            pygame.draw.rect(s, glass, (x0 + cabX, y0 + 2, cabW, width - 4), border_radius=2)
            pygame.draw.rect(s, _Shade(glass, 1.6), (x0 + cabX + cabW - 2, y0 + 3, 2, width - 6))
            if open_top:
                pygame.draw.rect(s, (92, 58, 48), (x0 + cabX, y0 + 3, cabW - 3, width - 6))
                pygame.draw.circle(s, (226, 190, 154), (x0 + cabX + 5, y0 + 5), 2)
        if not open_top:
            s = New()
            pygame.draw.rect(s, light, (x0 + cabX + 1, y0 + 3, cabW - 3, width - 6), border_radius=2)
            pygame.draw.rect(s, paint, (x0 + cabX + 2, y0 + 4, cabW - 5, width - 8))
            if kind == "SPECIAL":
                pygame.draw.rect(s, INK, (x0 + cabX + 1, y0 + width // 2 - 2, cabW - 3, 2))
                pygame.draw.rect(s, INK, (x0 + cabX + 1, y0 + width // 2 + 1, cabW - 3, 2))
        if kind == "TAXI":
            for _ in range(2):
                s = New()
                pygame.draw.rect(s, WHITE, (x0 + cabX + 5, y0 + width // 2 - 3, 4, 6))
    return slices


def CarSprites(kind, colour):
    """A list of ANGLES surfaces, index 0 facing right and turning clockwise."""
    key = (kind, colour)
    if key not in _cache:
        slices = _Slices(kind, colour)
        frames = []
        for i in range(ANGLES):
            degrees = -i * 360 / ANGLES
            frame = pygame.Surface((52, 60), pygame.SRCALPHA)
            for level, piece in enumerate(slices):
                turned = pygame.transform.rotate(piece, degrees)
                frame.blit(turned, (26 - turned.get_width() // 2, 34 - turned.get_height() // 2 - level))
            frames.append(frame)
        _cache[key] = frames
    return _cache[key]


def ShadowSprites():
    if "shadow" not in _cache:
        piece = pygame.Surface((44, 22), pygame.SRCALPHA)
        pygame.draw.rect(piece, (4, 5, 14, 120), (5, 2, 34, 18), border_radius=5)
        _cache["shadow"] = [pygame.transform.rotate(piece, -i * 360 / ANGLES) for i in range(ANGLES)]
    return _cache["shadow"]


def BeamSprites():
    """Headlight cones, added onto the street."""
    if "beam" not in _glow:
        size = 280
        cone = pygame.Surface((size, size))
        middle = size // 2
        for i in range(9, 0, -1):
            reach = 14 + i * 14
            spread = 0.20 + i * 0.024
            strength = (10 - i) * 6
            points = [(middle + 10, middle)] + [(middle + math.cos(a * spread / 4) * reach, middle + math.sin(a * spread / 4) * reach) for a in range(-4, 5)]
            pygame.draw.polygon(cone, (strength, int(strength * 0.88), int(strength * 0.6)), points)
        frames = []
        for i in range(ANGLES):
            turned = pygame.transform.rotate(cone, -i * 360 / ANGLES)
            crop = pygame.Surface((size, size))
            crop.blit(turned, (middle - turned.get_width() // 2, middle - turned.get_height() // 2))
            frames.append(crop)
        _glow["beam"] = frames
    return _glow["beam"]


def AngleIndex(heading):
    return round(heading / (2 * math.pi) * ANGLES) % ANGLES
