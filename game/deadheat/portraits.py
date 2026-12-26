"""Suspect portraits, lit from one side and drawn from a short description so cold cases can invent new faces."""
import random

import pygame

from game.deadheat.palette import *

W, H = 48, 56
SKINS = [((232, 190, 154), (150, 98, 92)), ((206, 152, 116), (124, 76, 78)), ((150, 100, 80), (86, 54, 62)), ((240, 208, 180), (164, 114, 110))]
HAIRS = {"black": (34, 32, 48), "brown": (92, 58, 48), "blonde": (226, 184, 104), "grey": (150, 152, 170), "red": (170, 74, 52), "white": (220, 218, 220)}
BACKS = {"RED": (92, 30, 48), "BLUE": (34, 52, 104), "GREEN": (28, 74, 64), "CREAM": (112, 88, 72), "BLACK": (30, 28, 44), "YELLOW": (120, 78, 36), "GREY": (56, 62, 86)}
_cache = {}


def Portrait(face, back="GREY"):
    key = (tuple(sorted(face.items())), back)
    if key not in _cache:
        _cache[key] = _Paint(face, back)
    return _cache[key]


def RandomFace(rng, woman):
    return {"skin": rng.randrange(4), "hair": rng.choice(list(HAIRS)), "woman": woman,
            "style": rng.choice(("bob", "long", "bun", "curls") if woman else ("short", "slick", "bald", "short")),
            "hat": rng.choice((None, None, "cloche") if woman else (None, "fedora", "flat", "bowler", None)),
            "glasses": rng.random() < 0.28, "tache": not woman and rng.random() < 0.4, "beard": not woman and rng.random() < 0.2,
            "wide": rng.choice((-1, 0, 1)), "coat": rng.choice(("navy", "plum", "olive", "grey", "white"))}


COATS = {"navy": (42, 50, 86), "plum": (92, 42, 72), "olive": (78, 82, 62), "grey": (96, 100, 122), "white": (212, 206, 200), "black": (28, 28, 40), "red": (164, 44, 58)}


def _Paint(f, back):
    s = pygame.Surface((W, H))
    base = BACKS.get(back, BACKS["GREY"])
    s.fill(base)
    lighter = tuple(min(255, int(c * 1.45)) for c in base)
    for i in range(0, H, 6):  # window-blind light
        pygame.draw.line(s, lighter, (0, i + 6), (W, i), 2)
    lit, dark = SKINS[f.get("skin", 0)]
    hair = HAIRS[f.get("hair", "black")]
    hairDark = tuple(int(c * 0.6) for c in hair)
    woman, wide = f.get("woman", False), f.get("wide", 0)
    coat = COATS[f.get("coat", "navy")]
    coatDark = tuple(int(c * 0.6) for c in coat)
    cx, top = 24, 13
    half = 9 + wide + (0 if woman else 1)
    chin = 38 if woman else 40

    if woman and f.get("style") == "long":
        pygame.draw.ellipse(s, hairDark, (cx - half - 5, 8, half * 2 + 10, 42))
        pygame.draw.ellipse(s, hair, (cx - half - 5, 8, half + 6, 42))
    # Shoulders
    sw = 17 if woman else 21
    pygame.draw.polygon(s, coatDark, [(cx - sw, H), (cx - sw + 3, 47), (cx - 5, 43), (cx + 5, 43), (cx + sw - 3, 47), (cx + sw, H)])
    pygame.draw.polygon(s, coat, [(cx - sw, H), (cx - sw + 3, 47), (cx - 5, 43), (cx, 43), (cx, H)])
    # Neck
    pygame.draw.rect(s, dark, (cx - 5, 36, 10, 10))
    pygame.draw.rect(s, lit, (cx - 5, 40, 4, 5))
    if woman:
        pygame.draw.polygon(s, dark, [(cx - 7, 44), (cx + 7, 44), (cx, 51)])
        pygame.draw.polygon(s, lit, [(cx - 7, 44), (cx, 44), (cx, 51)])
        for i in range(-6, 7, 3):
            s.set_at((cx + i, 45 + (3 - abs(i) // 3)), WHITE)
    else:
        pygame.draw.polygon(s, (228, 222, 214), [(cx - 7, 44), (cx + 7, 44), (cx, 54)])
        pygame.draw.polygon(s, RED_DARK, [(cx - 2, 46), (cx + 2, 46), (cx + 3, H), (cx - 3, H)])
    # Head
    head = [(cx - half, top + 6), (cx - half + 3, top), (cx + half - 3, top), (cx + half, top + 6), (cx + half, 30), (cx + half - 4, chin - 2), (cx + 3, chin), (cx - 3, chin), (cx - half + 4, chin - 2), (cx - half, 30)]
    pygame.draw.polygon(s, dark, head)
    pygame.draw.polygon(s, lit, [(cx - half, top + 6), (cx - half + 3, top), (cx + 1, top), (cx + 1, 24), (cx + 4, 29), (cx + 1, 31), (cx + 2, chin), (cx - 3, chin), (cx - half + 4, chin - 2), (cx - half, 30)])
    pygame.draw.rect(s, lit, (cx - half - 2, 24, 3, 6))
    pygame.draw.rect(s, dark, (cx + half - 1, 24, 3, 6))
    pygame.draw.line(s, lit, (cx + 4, 30), (cx + half - 4, 30))  # a sliver of light on the far cheek
    # Eyes and brows
    for ex in (cx - 6, cx + 4):
        pygame.draw.rect(s, (236, 232, 226) if ex < cx else (170, 160, 168), (ex, 24, 3, 2))
        s.set_at((ex + 1, 24), INK)
        s.set_at((ex + 1, 25), INK)
        pygame.draw.line(s, hairDark, (ex - 1, 21 if not woman else 22), (ex + 3, 21 if ex < cx else 21))
        if woman:
            pygame.draw.line(s, INK, (ex - 1, 23), (ex + 3, 23))
    pygame.draw.line(s, dark, (cx, 25), (cx - 1, 30))
    pygame.draw.line(s, dark, (cx - 1, 31), (cx + 2, 31))
    if woman:
        pygame.draw.rect(s, RED, (cx - 3, 34, 6, 2))
    else:
        pygame.draw.line(s, (96, 52, 58), (cx - 4, 35), (cx + 4, 35))
    if f.get("tache"):
        pygame.draw.polygon(s, hair, [(cx - 6, 34), (cx, 31), (cx + 6, 34), (cx, 33)])
    if f.get("beard"):
        pygame.draw.polygon(s, hairDark, [(cx - half, 30), (cx - 5, 36), (cx + 5, 36), (cx + half, 30), (cx + half - 3, chin + 1), (cx, chin + 4), (cx - half + 3, chin + 1)])
        pygame.draw.polygon(s, hair, [(cx - half, 30), (cx - 5, 36), (cx, 36), (cx, chin + 4), (cx - half + 3, chin + 1)])
    # Hair
    style = f.get("style", "short")
    if style in ("short", "slick"):
        pygame.draw.polygon(s, hairDark, [(cx - half - 1, 22), (cx - half, 12), (cx - 4, 8), (cx + half - 2, 9), (cx + half + 1, 14), (cx + half + 1, 22), (cx + half - 2, 16), (cx - half + 3, 16)])
        pygame.draw.polygon(s, hair, [(cx - half - 1, 22), (cx - half, 12), (cx - 4, 8), (cx + 1, 8), (cx + 1, 16), (cx - half + 3, 16)])
        if style == "slick":
            pygame.draw.line(s, lit, (cx - 4, 9), (cx - 6, 15))
    elif style == "bald":
        pygame.draw.rect(s, hair, (cx - half - 1, 19, 2, 7))
        pygame.draw.rect(s, hairDark, (cx + half, 19, 2, 7))
        pygame.draw.ellipse(s, lit, (cx - half + 1, 9, half * 2 - 2, 10))
        pygame.draw.ellipse(s, dark, (cx + 1, 10, half - 2, 9))
        pygame.draw.line(s, WHITE, (cx - 5, 12), (cx - 3, 11))
    else:
        pygame.draw.ellipse(s, hairDark, (cx - half - 3, 6, half * 2 + 6, 15))
        pygame.draw.ellipse(s, hair, (cx - half - 3, 6, half + 5, 15))
        length = {"bob": 34, "long": 40, "bun": 24, "curls": 30}[style]
        pygame.draw.rect(s, hair, (cx - half - 3, 14, 4, length - 14))
        pygame.draw.rect(s, hairDark, (cx + half - 1, 14, 4, length - 14))
        if style == "bun":
            pygame.draw.circle(s, hair, (cx, 5), 5)
            pygame.draw.circle(s, hairDark, (cx + 2, 6), 3)
        if style == "curls":
            for i in range(5):
                pygame.draw.circle(s, hair if i < 3 else hairDark, (cx - 10 + i * 5, 9 + abs(i - 2)), 4)
    if f.get("glasses"):
        for ex in (cx - 7, cx + 3):
            pygame.draw.rect(s, INK, (ex, 22, 6, 5), 1)
        pygame.draw.line(s, INK, (cx - 1, 24), (cx + 3, 24))
        s.set_at((cx - 6, 23), WHITE)
    hat = f.get("hat")
    if hat == "fedora":
        pygame.draw.polygon(s, coatDark, [(cx - 9, 14), (cx - 7, 3), (cx - 1, 5), (cx + 7, 3), (cx + 9, 14)])
        pygame.draw.polygon(s, coat, [(cx - 9, 14), (cx - 7, 3), (cx - 1, 5), (cx, 14)])
        pygame.draw.rect(s, INK, (cx - 9, 11, 19, 3))
        pygame.draw.ellipse(s, coatDark, (cx - 17, 13, 34, 6))
        pygame.draw.ellipse(s, coat, (cx - 17, 13, 18, 5))
    elif hat == "bowler":
        pygame.draw.ellipse(s, INK, (cx - 10, 2, 20, 20))
        pygame.draw.ellipse(s, (60, 58, 78), (cx - 8, 4, 6, 8))
        pygame.draw.rect(s, INK, (cx - 14, 13, 28, 3))
    elif hat == "flat":
        pygame.draw.ellipse(s, coatDark, (cx - 12, 6, 25, 11))
        pygame.draw.ellipse(s, coat, (cx - 12, 6, 14, 10))
        pygame.draw.rect(s, INK, (cx - 13, 14, 16, 3))
    elif hat == "cloche":
        pygame.draw.ellipse(s, tuple(int(c * 0.7) for c in RED), (cx - 12, 4, 24, 20))
        pygame.draw.ellipse(s, RED, (cx - 12, 4, 13, 20))
        pygame.draw.rect(s, CREAM, (cx - 12, 16, 24, 2))
        pygame.draw.polygon(s, lit, [(cx - half + 1, 20), (cx, 20), (cx, 25), (cx - half + 1, 25)])
        for ex in (cx - 6, cx + 4):
            pygame.draw.rect(s, INK, (ex, 23, 4, 2))
    elif hat == "cap":
        pygame.draw.ellipse(s, (30, 40, 78), (cx - 13, 3, 26, 11))
        pygame.draw.rect(s, (22, 28, 58), (cx - 11, 10, 22, 5))
        pygame.draw.rect(s, INK, (cx - 11, 15, 20, 2))
        pygame.draw.rect(s, AMBER, (cx - 2, 7, 4, 5))
    if f.get("cigar"):
        pygame.draw.line(s, (110, 70, 50), (cx + 2, 36), (cx + 10, 38), 2)
        s.set_at((cx + 11, 38), AMBER)
        for i in range(4):
            pygame.draw.circle(s, (150, 150, 170), (cx + 12 + (i % 2) * 2, 33 - i * 6), 1 + i % 2)
    if f.get("headset"):
        pygame.draw.arc(s, (60, 60, 80), (cx - 13, 5, 26, 28), 0.2, 2.95, 2)
        pygame.draw.rect(s, (60, 60, 80), (cx - 14, 22, 4, 8))
        pygame.draw.line(s, (60, 60, 80), (cx - 12, 30), (cx - 5, 35))
    return s
