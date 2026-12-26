"""Paper, ink and rubber stamps: the drawing pieces shared by every panel."""
import math
import random

import pygame

from game.deadheat import pixelfont as pf
from game.deadheat.citymap import *
from game.deadheat.controls import Controls
from game.deadheat.palette import *
from game.deadheat.portraits import Portrait
from game.deadheat.sound import Audio

_papers = {}
_icons = {}
_stamps = {}
CARD_W, CARD_H = 121, 130


def Paper(target, rect, tone=PAPER, shadow=True):
    rect = pygame.Rect(rect)
    key = (rect.w, rect.h, tone)
    if key not in _papers:
        rng = random.Random(rect.w * 31 + rect.h)
        s = pygame.Surface(rect.size)
        s.fill(tone)
        speck = tuple(int(c * 0.94) for c in tone)
        for _ in range(rect.w * rect.h // 160):
            s.fill(speck, (rng.randrange(rect.w), rng.randrange(rect.h), rng.randint(1, 3), 1))
        pygame.draw.rect(s, tuple(min(255, int(c * 1.08)) for c in tone), (0, 0, rect.w, rect.h), 1)
        pygame.draw.line(s, PAPER_DARK, (0, rect.h - 1), (rect.w, rect.h - 1))
        pygame.draw.line(s, PAPER_DARK, (rect.w - 1, 0), (rect.w - 1, rect.h))
        _papers[key] = s
    if shadow:
        target.fill((6, 6, 14), rect.move(4, 4))
    target.blit(_papers[key], rect)


def Dim(target, strength=150):
    if "dim" not in _papers:
        _papers["dim"] = pygame.Surface((640, 360))
        _papers["dim"].fill((8, 8, 20))
    _papers["dim"].set_alpha(strength)
    target.blit(_papers["dim"], (0, 0))


def KeyCap(target, key, x, y, label="", colour=CREAM):
    """A little keyboard key followed by what it does. Returns the x after it."""
    width = pf.Width(key) + 8
    pygame.draw.rect(target, INK, (x, y - 1, width, 13), border_radius=2)
    pygame.draw.rect(target, CREAM, (x, y - 3, width, 13), border_radius=2)
    pf.Draw(target, key, x + 4, y, INK)
    x += width + 5
    if label:
        x += pf.Draw(target, label, x, y, colour) + 14
    return x


def KeyRow(target, pairs, centre, y, colour=CREAM):
    total = sum(pf.Width(k) + 13 + pf.Width(v) + 14 for k, v in pairs) - 14
    x = centre - total // 2
    for k, v in pairs:
        x = KeyCap(target, k, x, y, v, colour)


def Stamp(target, text, x, y, colour=RED, scale=3, age=9.0, angle=-9):
    """A rubber stamp that slams down over its first moments."""
    key = (text, colour, scale, angle)
    if key not in _stamps:
        ink = pf.Render(text, colour, scale)
        w, h = ink.get_width() + 8 * scale // 2, 7 * scale + 8 * scale // 2
        s = pygame.Surface((w + 6, h + 6), pygame.SRCALPHA)
        pygame.draw.rect(s, colour, (1, 1, w + 4, h + 4), max(2, scale))
        s.blit(ink, (3 + 2 * scale, 3 + 2 * scale))
        rng = random.Random(5)
        for _ in range(w * h // 26):
            s.fill((0, 0, 0, 0), (rng.randrange(w + 6), rng.randrange(h + 6), rng.randint(1, 2), 1))
        _stamps[key] = pygame.transform.rotate(s, -angle)
    image = _stamps[key]
    if age < 0:
        return
    if age < 0.12:
        grow = 1 + (0.12 - age) * 14
        image = pygame.transform.scale(image, (int(image.get_width() * grow), int(image.get_height() * grow)))
    target.blit(image, (x - image.get_width() // 2, y - image.get_height() // 2))


def Icon(kind):
    """24 by 24 evidence symbols."""
    if kind not in _icons:
        s = pygame.Surface((24, 24), pygame.SRCALPHA)
        d = pygame.draw
        if kind == "tyre":
            for x in (4, 13):
                d.rect(s, INK, (x, 1, 7, 22))
                for y in range(2, 22, 4):
                    d.line(s, FOG, (x + 1, y + 2), (x + 3, y))
                    d.line(s, FOG, (x + 3, y), (x + 5, y + 2))
        elif kind == "paint":
            d.rect(s, RED, (3, 3, 18, 7))
            for x, h in ((4, 9), (9, 15), (14, 6), (18, 11)):
                d.rect(s, RED, (x, 9, 3, h))
                d.circle(s, RED, (x + 1, 9 + h), 2)
            d.rect(s, (255, 140, 150), (5, 4, 9, 2))
        elif kind == "habit":
            d.rect(s, TEAL, (9, 9, 9, 14), border_radius=2)
            d.rect(s, TEAL, (12, 3, 3, 8))
            d.rect(s, AMBER_DARK, (12, 1, 3, 3))
            d.rect(s, CREAM, (10, 13, 7, 5))
            d.line(s, CYAN, (10, 11), (10, 21))
        elif kind == "ash":
            d.polygon(s, SEPIA, [(3, 17), (17, 9), (20, 13), (6, 21)])
            d.polygon(s, AMBER, [(17, 9), (20, 7), (22, 11), (20, 13)])
            for i in range(3):
                d.circle(s, FOG, (18 + i % 2 * 3, 6 - i * 2), 2, 1)
        elif kind == "witness":
            d.ellipse(s, WHITE, (1, 6, 22, 13))
            d.ellipse(s, INK, (1, 6, 22, 13), 2)
            d.circle(s, TEAL, (12, 12), 5)
            d.circle(s, INK, (12, 12), 2)
            d.rect(s, WHITE, (13, 9, 2, 2))
        elif kind == "dirt":
            d.circle(s, SEPIA, (11, 13), 7)
            for x, y, r in ((4, 6, 3), (19, 6, 2), (20, 17, 3), (5, 20, 2), (13, 3, 2)):
                d.circle(s, SEPIA, (x, y), r)
                d.line(s, SEPIA, (11, 13), (x, y), 2)
            d.circle(s, (140, 106, 84), (9, 11), 2)
        elif kind == "log":
            d.rect(s, WHITE, (4, 2, 16, 20))
            d.rect(s, INK, (4, 2, 16, 20), 1)
            for y in range(6, 20, 3):
                d.line(s, STEEL, (7, y), (16 - y % 2 * 3, y))
        elif kind == "skull":
            d.circle(s, INK, (12, 10), 9)
            d.rect(s, INK, (7, 14, 10, 8))
            d.circle(s, CREAM, (12, 10), 8)
            d.rect(s, CREAM, (8, 14, 8, 7))
            d.circle(s, INK, (9, 10), 2)
            d.circle(s, INK, (15, 10), 2)
            for x in (10, 12, 14):
                d.line(s, INK, (x, 18), (x, 20))
            d.line(s, INK, (12, 13), (12, 14))
        elif kind == "gun":
            d.rect(s, INK, (3, 7, 18, 5))
            d.polygon(s, INK, [(4, 11), (10, 11), (8, 20), (3, 20)])
            d.arc(s, INK, (9, 9, 7, 8), 3.1, 6.3, 1)
        elif kind == "finish":
            for y in range(4):
                for x in range(5):
                    d.rect(s, INK if (x + y) % 2 else WHITE, (4 + x * 3, 3 + y * 3, 3, 3))
            d.rect(s, INK, (2, 2, 2, 20))
        _icons[kind] = s
    return _icons[kind]


def Chip(kind, size=16):
    key = (kind, size)
    if key not in _icons:
        _icons[key] = pygame.transform.scale(Icon(kind), (size, size))
    return _icons[key]


def SuspectCard(target, suspect, x, y, number, crossed, selected=False, lift=0, hover=False):
    y -= lift
    Paper(target, (x, y, CARD_W, CARD_H), CREAM if selected or hover else PAPER)
    if selected:
        pygame.draw.rect(target, AMBER, (x - 2, y - 2, CARD_W + 4, CARD_H + 4), 2)
    target.blit(Portrait(suspect.face, suspect.colour), (x + 5, y + 5))
    pygame.draw.rect(target, INK, (x + 5, y + 5, 48, 56), 1)
    KeyCap(target, str(number), x + CARD_W - 17, y + 7)
    pf.Draw(target, suspect.habit, x + 57, y + 26, SEPIA)
    pf.Draw(target, suspect.hand, x + 57, y + 38, SEPIA)
    pf.Draw(target, "HANDED" if not suspect.height else suspect.height, x + 57, y + 49, SEPIA)
    pf.Draw(target, suspect.name, x + 5, y + 66, INK)
    pf.Draw(target, suspect.role, x + 5, y + 77, SEPIA)
    if not suspect.height:
        pygame.draw.rect(target, INK, (x + 5, y + 89, 9, 9))
        pygame.draw.rect(target, CAR_COLOURS[suspect.colour], (x + 6, y + 90, 7, 7))
        pf.Draw(target, f"{suspect.colour} {suspect.car}", x + 18, y + 90, INK)
    else:
        pf.Draw(target, "Has the car keys", x + 5, y + 90, INK)
    pf.Draw(target, PLACES[suspect.alibi][1], x + 5, y + 103, RED_DARK)
    pf.Draw(target, f"{suspect.window:.1f}s before", x + 5, y + 115, RED_DARK)
    if crossed:
        for off in (0, 1, 2):
            pygame.draw.line(target, RED, (x + 6 + off, y + 6), (x + CARD_W - 9 + off, y + CARD_H - 8), 1)
            pygame.draw.line(target, RED, (x + CARD_W - 9 + off, y + 6), (x + 6 + off, y + CARD_H - 8), 1)


def CardX(index, count):
    gap = 4
    total = count * CARD_W + (count - 1) * gap
    return (640 - total) // 2 + index * (CARD_W + gap)


class Menu:
    """A column of choices for keyboard and mouse. Items: (label, function), or (label, get, set) for a 0-10 slider."""
    def __init__(self, items, x, y, colour=CREAM, spacing=20, align="left", scale=1, active=AMBER):
        self.items, self.x, self.y, self.colour, self.spacing, self.align, self.scale, self.active = items, x, y, colour, spacing, align, scale, active
        self.index = 0
        self.nudge = [0.0] * len(items)
        self.lastMouse = None

    def _Text(self, item):
        if len(item) == 3:
            value = item[1]()
            return f"{item[0]}  < {'|' * value}{'.' * (10 - value)} >"
        return item[0]

    def _Rect(self, i):
        width = max(pf.Width(self._Text(self.items[i]), self.scale), 90) + 24
        x = self.x - 12 if self.align == "left" else self.x - width // 2
        return pygame.Rect(x, self.y + i * self.spacing - 5, width, 9 * self.scale + 8)

    def Update(self, mouse, dt):
        move = Controls.MoveY()
        if move:
            self.index = (self.index + move) % len(self.items)
            Audio.Play("tick", 0.5)
        hovering = False
        for i in range(len(self.items)):
            if self._Rect(i).collidepoint(mouse):
                hovering = True
                if self.lastMouse != mouse and i != self.index:
                    self.index = i
                    Audio.Play("tick", 0.4)
            self.nudge[i] += ((1.0 if i == self.index else 0.0) - self.nudge[i]) * min(1, dt * 16)
        self.lastMouse = mouse
        item = self.items[self.index]
        if len(item) == 3:
            change = Controls.MoveX()
            if Controls.clicked and hovering:
                change = 1 if mouse[0] > self._Rect(self.index).centerx + 20 else -1
            if change:
                item[2](max(0, min(10, item[1]() + change)))
                Audio.Play("select", 0.7)
        elif Controls.Confirm() or (Controls.clicked and hovering):
            Audio.Play("select", 0.8)
            item[1]()

    def Draw(self, target):
        for i, item in enumerate(self.items):
            y = self.y + i * self.spacing
            chosen = i == self.index
            x = self.x + int(self.nudge[i] * (8 if self.align == "left" else 0))
            if chosen:
                rect = self._Rect(i)
                pygame.draw.rect(target, INK, rect.move(int(self.nudge[i] * (8 if self.align == "left" else 0)), 0))
                pygame.draw.rect(target, self.active, (rect.x + int(self.nudge[i] * (8 if self.align == "left" else 0)), rect.y, 3, rect.h))
            pf.Draw(target, self._Text(item), x, y, self.active if chosen else self.colour, self.scale, self.align)


def DrawMap(target, x, y, art, case=None, solved=(), pins=(), crossed=(), selected=None, player=None, extra=()):
    """The paper map, 1/16 of the city, with whatever is known marked on it."""
    pygame.draw.rect(target, SEPIA, (x - 3, y - 3, 246, 186))
    target.blit(art.map, (x, y))

    def P(pos):
        return x + int(pos[0] / 16), y + int(pos[1] / 16)

    if case is None:
        return
    if case.bridgeUp:
        bx, by = P((880, 1410))
        pygame.draw.line(target, RED, (bx - 5, by - 5), (bx + 5, by + 5), 2)
        pygame.draw.line(target, RED, (bx + 5, by - 5), (bx - 5, by + 5), 2)
    for key in solved:
        points = [NODES[SHORTCUTS[key]["ends"][0]]] + SHORTCUTS[key]["path"] + [NODES[SHORTCUTS[key]["ends"][1]]]
        dots = [P(p) for p in points]
        for a, b in zip(dots, dots[1:]):
            n = max(1, int(math.dist(a, b) // 4))
            for i in range(n):
                target.fill(RED, (a[0] + (b[0] - a[0]) * i / n - 1, a[1] + (b[1] - a[1]) * i / n - 1, 2, 2))
    for clue in pins:
        px, py = P(clue)
        pygame.draw.circle(target, INK, (px, py), 4)
        pygame.draw.circle(target, AMBER, (px, py), 3)
    for i, suspect in enumerate(case.suspects):
        px, py = P(NODES[suspect.alibi])
        dead = i in crossed
        pygame.draw.circle(target, INK, (px, py), 7)
        pygame.draw.circle(target, FOG if dead else (AMBER if i == selected else CREAM), (px, py), 6)
        pf.Draw(target, str(i + 1), px + 1, py - 3, INK, 1, "center")
    if case.via:
        px, py = P(NODES[case.via])
        pygame.draw.rect(target, INK, (px - 8, py - 8, 16, 16))
        pygame.draw.rect(target, CYAN, (px - 7, py - 7, 14, 14))
        target.blit(Chip("gun", 12), (px - 6, py - 6))
    px, py = P(NODES[case.scene])
    pygame.draw.rect(target, INK, (px - 8, py - 8, 16, 16))
    pygame.draw.rect(target, RED, (px - 7, py - 7, 14, 14))
    target.blit(Chip("skull", 12), (px - 6, py - 6))
    if player:
        px, py = P(player)
        pygame.draw.polygon(target, INK, [(px, py - 5), (px + 5, py + 4), (px - 5, py + 4)])
        pygame.draw.polygon(target, (255, 220, 90), [(px, py - 3), (px + 3, py + 3), (px - 3, py + 3)])
