"""Draws cards, and the panel that explains one. Card faces are cached by what they show."""
import pygame

from game.deckhand import gfx
from game.deckhand.cards import KIND_COLORS, SIZE_NAMES, SPECIES
from game.deckhand.constants import *

CARD_W, CARD_H = 62, 82
_faces = {}


def FishImage(id, width=None, frame=0, flip=False, style=None):
    """A fish frame. If it is wider than `width`, only the head end is kept."""
    image = gfx.Frames(f"fish/{id}", 4, flip, style)[frame % 4]
    if width and image.get_width() > width:
        image = image.subsurface((0 if flip else image.get_width() - width, 0, width, image.get_height()))
    return image


def CardFace(card, usable=True, glow=False):
    key = (card.id, card.up, tuple(c.id for c in card.belly), usable, glow)
    if key in _faces:
        return _faces[key]
    s = pygame.Surface((CARD_W + 2, CARD_H + 3), pygame.SRCALPHA)
    dark, light = KIND_COLORS[card.species.kind]
    border = YELLOW if glow else (GOLD if card.belly else (CREAM if usable else GREY))
    gfx.Box(s, (0, 0, CARD_W, CARD_H), dark, border)
    pygame.draw.rect(s, light, (3, 3, CARD_W - 6, 12))
    name = card.species.name
    x = 16 if card.cost or card.species.junk else 5
    if gfx.TextWidth(name) > CARD_W - x - 2:
        name = name.split(" ")[-1]
    gfx.Text(s, name, x, 5, LIME if card.up else CREAM, shadow=INK)
    # window
    water = (24, 66, 92)
    pygame.draw.rect(s, INK, (4, 16, CARD_W - 8, 33))
    pygame.draw.rect(s, water, (5, 17, CARD_W - 10, 31))
    pygame.draw.rect(s, TEAL, (5, 17, CARD_W - 10, 3))
    image = FishImage(card.id, CARD_W - 12)
    s.set_clip((5, 17, CARD_W - 10, 31))
    s.blit(image, (CARD_W // 2 - image.get_width() // 2, 33 - image.get_height() // 2))
    s.set_clip(None)
    # cost
    if card.cost or card.species.junk:
        pygame.draw.circle(s, INK, (8, 9), 8)
        pygame.draw.circle(s, GOLD if usable else SLATE, (8, 9), 7)
        gfx.Text(s, str(card.cost), 9, 6, CREAM, .5, shadow=INK)
    # effects, two per line
    parts = card.Face()
    lines, line = [], ""
    for p in parts:
        attempt = line + (" " if line else "") + p
        if line and gfx.TextWidth(attempt) > CARD_W - 6:
            lines.append(line)
            line = p
        else:
            line = attempt
    lines.append(line)
    y = 58 if len(lines) == 1 else 52
    for text in lines[:2]:
        gfx.Text(s, text, CARD_W / 2, y, CREAM, .5, shadow=INK)
        y += 11
    # size pips
    for i in range(4):
        r = (CARD_W // 2 - 13 + i * 7, CARD_H - 8, 5, 3)
        pygame.draw.rect(s, CREAM if i < card.size else INK, r)
    if card.belly:
        n = len(card.belly)
        pygame.draw.circle(s, INK, (11, 43), 9)
        pygame.draw.circle(s, YELLOW, (11, 43), 8)
        gfx.Text(s, f"+{n}", 12, 40, UMBER, .5)
    if not usable:
        gfx.Shade(s, (1, 1, CARD_W - 2, CARD_H - 2), 110)
    if len(_faces) > 300:
        _faces.clear()
    _faces[key] = s
    return s


TIP_W = 142


GLOSSARY = {"weak": "{weak}: it hits 25% softer", "expose": "{expose}: it takes 50% more", "venom": "{venom}: hurts each turn, fading"}


def TipLines(card):
    lines = gfx.Wrap(card.Text(), TIP_W - 12)
    for effect in card.effects:
        if effect[0] in GLOSSARY:
            lines.append("{#s}" + GLOSSARY[effect[0]] + "{#}")
    if card.belly:
        lines.append("{#y}In its belly, thrown free:{#}")
        names = ", ".join(c.name for c in card.belly)
        lines += gfx.Wrap(names, TIP_W - 12)
    return lines


def DrawTip(target, card, x, y, extra=None):
    """The explanation panel, kept on screen."""
    lines = TipLines(card)
    if extra:
        lines += gfx.Wrap(extra, TIP_W - 12)
    h = 28 + len(lines) * gfx.LINE_H
    x = max(3, min(VIEW_W - TIP_W - 3, x))
    y = max(3, min(VIEW_H - h - 4, y))
    dark, light = KIND_COLORS[card.species.kind]
    gfx.Box(target, (x, y, TIP_W, h), INK, light)
    gfx.Text(target, card.name, x + 6, y + 6, LIME if card.up else CREAM)
    cost = "free" if card.cost == 0 else "%d{energy}" % card.cost
    gfx.Text(target, cost, x + TIP_W - 6, y + 6, YELLOW, 1)
    size = SIZE_NAMES[card.size]
    if card.size == 4:
        size += ": only bites live bait"
    elif card.size == 3:
        size += ": shy of a bare hook"
    gfx.Text(target, size, x + 6, y + 16, GREY)
    ty = y + 27
    for line in lines:
        gfx.Text(target, line, x + 6, ty)
        ty += gfx.LINE_H
