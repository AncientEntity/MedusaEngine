"""Draws every sprite in game/art/savesnine. Run from the repo root: python -m game.tools.makeart"""
import math
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

from game.datatypes.pixelfont import PixelFont

OUT = "game/art/savesnine/"
INK = (38, 26, 58)
CREAM = (255, 243, 214)
CORAL = (255, 112, 104)
MUSTARD = (255, 200, 87)
MINT = (120, 214, 160)
SKY = (110, 180, 255)
LAVENDER = (178, 152, 255)
PINK = (255, 158, 203)
ORANGE = (244, 152, 72)
WHITE = (255, 255, 255)

D = pygame.draw


def New(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def Mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def Border(surf, color):
    """Grows the shape by a pixel in every direction, using the given color."""
    mask = pygame.mask.from_surface(surf, 100)
    stamp = mask.to_surface(setcolor=color + (255,), unsetcolor=(0, 0, 0, 0))
    out = New(*surf.get_size())
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.blit(stamp, (dx, dy))
    out.blit(surf, (0, 0))
    return out


def Shade(surf, amount=0.22):
    """Darkens the bottom right rim and lightens the top left one, so that flat shapes look like stuffed felt."""
    out = surf.copy()
    w, h = surf.get_size()
    def Solid(x, y):
        return 0 <= x < w and 0 <= y < h and surf.get_at((x, y)).a > 100
    for y in range(h):
        for x in range(w):
            if Solid(x, y):
                color = surf.get_at((x, y))[:3]
                if color in (INK, WHITE):
                    continue
                if not Solid(x + 1, y + 1) or not Solid(x, y + 1):
                    out.set_at((x, y), Mix(color, (60, 20, 90), amount * 1.6) + (255,))
                elif not Solid(x - 1, y - 1) or not Solid(x, y - 1):
                    out.set_at((x, y), Mix(color, WHITE, amount * 1.5) + (255,))
    return out


def Applique(surf):
    """Ink outline, then a cream one: everything alive looks like felt cut out and sewn on."""
    return Border(Border(Shade(surf), INK), CREAM)


def Save(name, surf):
    pygame.image.save(surf, OUT + name + ".png")


def Strip(name, frames):
    w, h = frames[0].get_size()
    sheet = New(w * len(frames), h)
    for i, frame in enumerate(frames):
        sheet.blit(frame, (i * w, 0))
    Save(name, sheet)


def Eyes(s, x, y, gap=4, angry=True):
    for i, ex in enumerate((x, x + gap)):
        D.rect(s, WHITE, (ex, y, 2, 3))
        s.set_at((ex + (1 if i == 0 else 0), y + 1), INK)
        s.set_at((ex + (1 if i == 0 else 0), y + 2), INK)
        if angry:
            s.set_at((ex + (1 if i == 0 else 0), y), INK)


# ---------------------------------------------------------------- the cat
def Cat(breath, mood):
    s = New(56, 42)
    dark, light = (214, 112, 48), (255, 222, 172)
    top = 9 - breath
    D.ellipse(s, ORANGE, (9, top, 40, 29 + breath))
    for i, x in enumerate((24, 31, 38)):                       # stripes over the back
        D.line(s, dark, (x, top + 1 + i // 2), (x + 3, top + 8), 2)
    D.arc(s, dark, (8, 13, 41, 26), math.radians(200), math.radians(350), 1)
    D.arc(s, ORANGE, (12, 14, 38, 25), math.radians(215), math.radians(385), 6)   # tail, wrapped round the front
    D.circle(s, light, (24, 37), 3)
    hx, hy = 15, 23 - (3 if mood == "awake" else 0)
    for side in (-1, 1):
        D.polygon(s, ORANGE, [(hx + side * 9, hy - 2), (hx + side * 8, hy - 13), (hx + side * 1, hy - 7)])
        D.polygon(s, PINK, [(hx + side * 7, hy - 5), (hx + side * 7, hy - 10), (hx + side * 4, hy - 7)])
    D.ellipse(s, ORANGE, (hx - 10, hy - 8, 21, 17))
    D.ellipse(s, light, (hx - 5, hy + 1, 11, 7))
    for x in (-3, 0, 3):
        D.line(s, dark, (hx + x, hy - 7), (hx + x, hy - 5))
    if mood == "sleep":
        for side in (-1, 1):
            D.lines(s, INK, False, [(hx + side * 7, hy), (hx + side * 5, hy + 1), (hx + side * 3, hy)])
    else:
        for side in (-1, 1):
            D.circle(s, (190, 240, 120), (hx + side * 5, hy - 1), 3)
            D.line(s, INK, (hx + side * 5, hy - 3), (hx + side * 5, hy + 1))
        D.rect(s, (150, 40, 60), (hx - 2, hy + 4, 5, 3))
        s.set_at((hx - 2, hy + 4), WHITE), s.set_at((hx + 2, hy + 4), WHITE)
    D.line(s, (232, 90, 110), (hx - 1, hy + 2), (hx + 1, hy + 2))
    s = Applique(s)
    for side in (-1, 1):
        for dy in (2, 4):
            D.line(s, CREAM, (hx + side * 7, hy + dy), (hx + side * 11, hy + dy - 1 + (dy == 4)))
    return s


# ---------------------------------------------------------------- nightmares
def Cucumber(f):
    s = New(22, 26)
    green, dark = (96, 186, 88), (58, 132, 72)
    for i, x in enumerate((8, 13)):
        D.line(s, dark, (x, 19), (x + (f if i else -f), 22), 2)
    D.ellipse(s, green, (5, 3, 12, 18))
    for p in ((8, 6), (13, 5), (14, 14), (7, 16), (11, 18), (10, 4)):
        s.set_at(p, dark)
    D.line(s, (150, 226, 120), (7, 8), (7, 13))
    Eyes(s, 8, 9, 5)
    D.line(s, INK, (9, 15), (13, 15))
    s.set_at((10, 16), WHITE), s.set_at((12, 16), WHITE)
    return Applique(s)


def Flea(f):
    s = New(14, 13)
    body = (150, 92, 200)
    for x in (3, 6, 9):
        D.line(s, body, (x, 8), (x + (1 if f else -1), 10))
    D.ellipse(s, body, (2, 3 - f, 9, 7))
    Eyes(s, 3, 4 - f, 4)
    return Applique(s)


def Sock(f, mirrored):
    s = New(22, 24)
    base, stripe = ((255, 112, 104), CREAM) if not mirrored else ((255, 112, 104), CREAM)
    D.rect(s, base, (6, 3, 8, 13))
    D.ellipse(s, base, (6, 11 + f, 13, 9 - f))
    D.rect(s, stripe, (6, 3, 8, 2))
    D.rect(s, stripe, (6, 14, 4, 2))
    D.circle(s, MUSTARD, (16, 16), 2)
    Eyes(s, 7, 7, 4)
    if mirrored:
        s = pygame.transform.flip(s, True, False)
    return Applique(s)


def Scissors(f):
    s = New(26, 26)
    steel, handle = (206, 214, 236), (240, 84, 120)
    spread = (6, 2)[f]
    D.line(s, steel, (12, 15), (12 - spread, 3), 3)
    D.line(s, steel, (13, 15), (13 + spread, 3), 3)
    D.circle(s, handle, (8, 19), 4, 2)
    D.circle(s, handle, (17, 19), 4, 2)
    D.circle(s, handle, (12, 14), 2)
    Eyes(s, 10, 12, 4)
    return Applique(s)


def Spray(f):
    s = New(22, 28)
    blue = (86, 156, 244)
    D.polygon(s, blue, [(6, 24), (16, 24), (17, 16), (13, 11), (9, 11), (5, 16)])
    D.rect(s, CREAM, (6, 18, 10, 4))
    D.rect(s, (240, 84, 120), (8, 6, 7, 5))
    D.rect(s, (240, 84, 120), (3 - f, 6, 6, 3))
    D.line(s, (240, 84, 120), (6, 9), (5 + f, 13), 1)
    Eyes(s, 8, 13, 5)
    return Applique(s)


def Drop():
    s = New(11, 12)
    D.circle(s, (120, 206, 255), (5, 7), 3)
    D.polygon(s, (120, 206, 255), [(5, 1), (2, 6), (8, 6)])
    s.set_at((4, 6), WHITE)
    return Border(Border(s, INK), WHITE)


def Dog(f):
    s = New(34, 32)
    fur, dark = (196, 148, 108), (122, 80, 66)
    D.ellipse(s, fur, (6, 5, 22, 20))
    D.ellipse(s, dark, (3, 6, 7, 15)), D.ellipse(s, dark, (24, 6, 7, 15))
    D.ellipse(s, dark, (18, 8, 8, 8))
    Eyes(s, 11, 10, 9)
    D.ellipse(s, CREAM, (10, 15, 14, 9))
    D.ellipse(s, INK, (14, 14, 6, 4))
    if f == 0:
        D.line(s, INK, (13, 21), (20, 21))
    else:
        D.rect(s, (120, 30, 60), (12, 20, 10, 7))
        D.rect(s, PINK, (14, 23, 6, 5))
        for x in (12, 21):
            D.rect(s, WHITE, (x, 20, 1, 2))
    return Applique(s)


def Duck(f):
    s = New(20, 18)
    D.ellipse(s, MUSTARD, (3, 8, 13, 7))
    D.circle(s, MUSTARD, (11, 6 + f), 4)
    D.rect(s, (255, 130, 60), (14, 6 + f, 4, 2))
    D.line(s, (226, 150, 50), (5, 11), (9, 12))
    D.rect(s, INK, (11, 5 + f, 2, 2))
    s.set_at((11, 5 + f), WHITE)
    return Applique(s)


def Vacuum(f):
    s = New(56, 48)
    red, dark, grey = (222, 70, 92), (150, 38, 76), (96, 92, 124)
    D.arc(s, grey, (4, 2, 34, 30), math.radians(60), math.radians(190), 4)         # hose
    D.rect(s, grey, (5, 17, 4, 18))
    D.polygon(s, grey, [(2, 41), (13, 41), (10, 34), (4, 34)])
    D.ellipse(s, red, (16, 8 + f, 34, 30 - f))
    D.rect(s, dark, (17, 26, 32, 5))
    D.circle(s, INK, (24, 39), 4), D.circle(s, INK, (43, 39), 4)
    D.circle(s, grey, (24, 39), 2), D.circle(s, grey, (43, 39), 2)
    for ex in (26, 36):
        D.rect(s, MUSTARD, (ex, 15 + f, 5, 6))
        D.rect(s, INK, (ex + 1, 17 + f, 2, 3))
    D.line(s, INK, (25, 13 + f), (31, 16 + f), 2)
    D.line(s, INK, (41, 13 + f), (35, 16 + f), 2)
    for x in range(26, 42, 3):
        D.line(s, WHITE, (x, 27), (x + 1, 29))
    return Applique(s)


def Bath(f):
    s = New(68, 56)
    white, shade, gold = (240, 242, 255), (188, 194, 230), (240, 180, 70)
    for x in (13, 51):
        D.line(s, gold, (x, 42), (x + (2 if f else -1), 50), 4)
    D.polygon(s, white, [(6, 22), (62, 22), (55, 45), (13, 45)])
    D.ellipse(s, white, (10, 32, 48, 16))
    D.rect(s, shade, (4, 20, 60, 4))
    for i, x in enumerate(range(10, 60, 7)):                                      # foam
        D.circle(s, (200, 236, 255) if i % 2 else WHITE, (x, 17 + (i + f) % 2), 5)
    D.rect(s, gold, (49, 5, 3, 13)), D.rect(s, gold, (43, 5, 8, 3))
    for ex in (23, 38):
        D.rect(s, INK, (ex, 28, 7, 8))
        D.rect(s, CORAL, (ex + 2, 31, 3, 4))
    D.line(s, INK, (21, 25), (30, 29), 2), D.line(s, INK, (46, 25), (37, 29), 2)
    D.arc(s, INK, (24, 37, 20, 10), math.radians(20), math.radians(160), 2)
    return Applique(s)


# ---------------------------------------------------------------- pickups and icons
def Fish(f):
    s = New(22, 16)
    D.polygon(s, SKY, [(13, 7), (18, 3 + f), (18, 12 - f)])
    D.ellipse(s, SKY, (3, 3, 13, 9))
    D.line(s, (200, 232, 255), (6, 9), (11, 9))
    s.set_at((6, 6), INK), s.set_at((6, 5), INK)
    D.arc(s, (60, 120, 210), (8, 4, 4, 7), -1.4, 1.4, 1)
    return Applique(s)


def Yarn(f):
    s = New(20, 20)
    D.circle(s, PINK, (9, 9), 7)
    for i in range(3):
        D.arc(s, (214, 90, 150), (2 + i * 2, 2 + f, 14 - i * 2, 14), 0.4 + i, 2.6 + i, 1)
    D.arc(s, CREAM, (4, 4, 10, 11), 3.4, 5.2, 1)
    D.line(s, PINK, (13, 15), (17, 17))
    return Applique(s)


def Blanket():
    """The cover that goes over the cat when it is tucked in."""
    s = New(56, 42)
    D.ellipse(s, SKY, (18, 8, 32, 31))
    for x in range(20, 50, 6):
        for y in range(8, 40):
            if s.get_at((x, y)).a:
                s.set_at((x, y), CREAM + (255,))
    for y in range(12, 40, 6):
        for x in range(56):
            if s.get_at((x, y)).a:
                s.set_at((x, y), CREAM + (255,))
    D.arc(s, CREAM, (18, 8, 32, 31), math.radians(110), math.radians(250), 3)
    return Applique(s)


def Icon(name):
    s = New(24, 24)
    if name == "thread":
        D.rect(s, (190, 120, 70), (6, 3, 12, 3)), D.rect(s, (190, 120, 70), (6, 18, 12, 3))
        D.rect(s, CORAL, (7, 6, 10, 12))
        for y in range(7, 18, 2):
            D.line(s, (208, 66, 80), (7, y), (16, y - 1))
    elif name == "wax":
        D.polygon(s, MUSTARD, [(6, 5), (18, 5), (21, 12), (18, 19), (6, 19), (3, 12)])
        for x, y in ((9, 9), (15, 9), (12, 14)):
            D.circle(s, (226, 150, 50), (x, y), 2)
    elif name == "steel":
        D.polygon(s, (190, 200, 226), [(7, 5), (17, 5), (19, 19), (5, 19)])
        for y in range(8, 17, 3):
            for x in range(8, 17, 3):
                s.set_at((x, y), (110, 116, 150))
        D.rect(s, (226, 232, 250), (5, 17, 14, 3))
    elif name == "tight":
        for a in range(0, 360, 45):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            D.line(s, PINK, (12 + c * 9, 12 + d * 9), (12 + c * 4, 12 + d * 4), 2)
        D.circle(s, CORAL, (12, 12), 3)
    elif name == "wadding":
        for x, y in ((8, 13), (13, 9), (16, 14), (11, 16)):
            D.circle(s, CREAM, (x, y), 5)
    elif name == "blanket":
        D.rect(s, SKY, (4, 5, 16, 14))
        for i in range(4, 20, 4):
            D.line(s, CREAM, (i, 5), (i, 18)), D.line(s, CREAM, (4, i + 1), (19, i + 1))
    elif name == "dash":
        for i in range(3):
            x = 4 + i * 5
            D.lines(s, MINT, False, [(x, 6), (x + 5, 12), (x, 18)], 3)
    elif name == "fish":
        return pygame.transform.scale(Fish(0), (22, 16))
    elif name == "slow":
        D.circle(s, LAVENDER, (12, 12), 9)
        D.circle(s, CREAM, (12, 12), 6)
        D.line(s, INK, (12, 12), (12, 8)), D.line(s, INK, (12, 12), (15, 13))
    elif name == "sticky":
        D.ellipse(s, MUSTARD, (5, 9, 14, 11))
        D.rect(s, (190, 120, 70), (7, 6, 10, 4))
        D.line(s, (255, 236, 150), (8, 12), (8, 16), 2)
    return Applique(s)


def Paw(full):
    s = New(11, 11)
    color = PINK if full else (92, 80, 136)
    D.polygon(s, color, [(5, 5), (8, 8), (7, 9), (3, 9), (2, 8)])
    for p in ((1, 4), (3, 1), (6, 1), (8, 4)):
        D.rect(s, color, (p[0], p[1], 2, 2))
    if full:
        s.set_at((3, 1), WHITE), s.set_at((6, 1), WHITE)
    back = New(11, 11)
    D.circle(back, INK, (5, 5), 5)
    back.blit(s, (0, 0))
    return back


# ---------------------------------------------------------------- cloth
def Fabric(base, detail, kind):
    s = pygame.Surface((16, 16))
    s.fill(base)
    if kind == "dots":
        for x, y in ((3, 3), (11, 11)):
            D.circle(s, detail, (x, y), 2)
    elif kind == "gingham":
        half = Mix(base, detail, 0.5)
        D.rect(s, half, (0, 0, 8, 16)), D.rect(s, half, (0, 0, 16, 8)), D.rect(s, detail, (0, 0, 8, 8))
        s = pygame.transform.scale(s, (8, 8))
        t = pygame.Surface((16, 16))
        for x in (0, 8):
            for y in (0, 8):
                t.blit(s, (x, y))
        s = t
    elif kind == "stripes":
        for y in range(16):
            for x in range(16):
                if (x + y) % 8 < 3:
                    s.set_at((x, y), detail)
    elif kind == "stars":
        for cx, cy in ((4, 4), (12, 12)):
            D.line(s, detail, (cx - 2, cy), (cx + 2, cy)), D.line(s, detail, (cx, cy - 2), (cx, cy + 2))
    elif kind == "hearts":
        for cx, cy in ((4, 4), (12, 12)):
            for p in ((-1, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                s.set_at((cx + p[0], cy + p[1]), detail)
    elif kind == "zigzag":
        for x in range(16):
            for k in (0, 8):
                for w in (0, 1):
                    s.set_at((x, (k + abs(x % 8 - 4) + w) % 16), detail)
    elif kind == "plaid":
        D.rect(s, Mix(base, detail, 0.5), (4, 0, 4, 16)), D.rect(s, Mix(base, detail, 0.5), (0, 4, 16, 4))
        D.rect(s, detail, (4, 4, 4, 4)), D.line(s, CREAM, (13, 0), (13, 15)), D.line(s, CREAM, (0, 13), (15, 13))
    elif kind == "flowers":
        for cx, cy in ((4, 4), (12, 12)):
            for p in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                D.rect(s, detail, (cx + p[0] - 1, cy + p[1] - 1, 2, 2))
            D.rect(s, MUSTARD, (cx - 1, cy - 1, 2, 2))
    return s


FABRICS = [
    Fabric((236, 104, 100), (255, 214, 190), "dots"), Fabric((255, 226, 160), (240, 168, 70), "gingham"),
    Fabric((104, 190, 150), (170, 232, 190), "stripes"), Fabric((84, 128, 214), (255, 226, 150), "stars"),
    Fabric((255, 186, 206), (232, 96, 130), "hearts"), Fabric((150, 122, 220), (206, 188, 255), "zigzag"),
    Fabric((86, 170, 196), (52, 116, 160), "plaid"), Fabric((250, 236, 214), (236, 130, 140), "flowers"),
]


def Cloth():
    """The bare quilt: worn squares waiting for something to be sewn over them."""
    rng = random.Random(9)
    s = pygame.Surface((352, 212))
    size = 32
    for gy in range(-1, 8):
        for gx in range(-1, 12):
            base = Mix((104, 98, 168), (128, 116, 186), rng.random())
            r = pygame.Rect(gx * size + 0, gy * size - 6, size, size)
            s.fill(base, r)
            for _ in range(26):
                x, y = r.x + rng.randrange(size), r.y + rng.randrange(size)
                if s.get_rect().collidepoint(x, y):
                    s.set_at((x, y), Mix(base, WHITE if rng.random() < .5 else INK, 0.12))
            D.line(s, Mix(base, INK, 0.35), r.topleft, r.topright)
            D.line(s, Mix(base, INK, 0.35), r.topleft, r.bottomleft)
            for i in range(3, size - 2, 5):
                D.line(s, Mix(base, WHITE, 0.3), (r.x + i, r.y + 3), (r.x + i + 1, r.y + 3))
                D.line(s, Mix(base, WHITE, 0.3), (r.x + 3, r.y + i), (r.x + 3, r.y + i + 1))
    return s


def Title():
    """The logo: each letter is its own patch."""
    s = New(236, 84)
    rng = random.Random(4)
    rows = (("SAVES", 23, 0, 38), ("NINE", 42, 40, 38))
    order = [0, 3, 1, 4, 6, 2, 5, 0, 3]
    index = 0
    face = PixelFont(INK).GetPygameFont(24)
    for word, x, y, step in rows:
        for letter in word:
            patch = New(38, 38)
            fabric = FABRICS[order[index]]
            for tx in range(3):
                for ty in range(3):
                    patch.blit(fabric, (tx * 16, ty * 16))
            D.rect(patch, INK, (0, 0, 38, 38), 1)
            for i in range(3, 35, 5):
                for a, b in (((i, 2), (i + 2, 2)), ((i, 35), (i + 2, 35)), ((2, i), (2, i + 2)), ((35, i), (35, i + 2))):
                    D.line(patch, CREAM, a, b)
            glyph = face.render(letter, False, CREAM)
            fat = New(glyph.get_width() + 2, glyph.get_height() + 2)
            fat.blit(face.render(letter, False, INK), (2, 2)), fat.blit(glyph, (0, 0))
            patch.blit(fat, (19 - glyph.get_width() // 2, 19 - glyph.get_height() // 2))
            patch = pygame.transform.rotate(patch, rng.choice((-5, -3, 3, 5)))
            s.blit(patch, (x + 19 - patch.get_width() // 2, y + 22 - patch.get_height() // 2))
            x += step
            index += 1
    return s


def Vignette():
    s = New(320, 180)
    for y in range(180):
        for x in range(320):
            d = math.hypot((x - 160) / 205, (y - 90) / 128)
            level = int(max(0, min(1, (d - 0.55) / 0.6)) * 6 + ((x + y) % 2) * 0.5) / 6
            s.set_at((x, y), (18, 10, 44, int(150 * min(1, level))))
    return s


def WindowLight():
    """Moonlight through a window, lying across the bed. Tinted in code as the night goes on."""
    s = New(170, 220)
    for px, py in ((0, 0), (1, 0), (0, 1), (1, 1)):
        ox, oy = px * 62 + py * 18, py * 100
        D.polygon(s, (255, 255, 255, 255), [(ox + 4, oy + 4), (ox + 58, oy + 4), (ox + 76, oy + 98), (ox + 22, oy + 98)])
    return s


def Button():
    s = New(110, 18)
    D.rect(s, (92, 80, 150), (1, 1, 108, 16), border_radius=4)
    D.rect(s, INK, (0, 0, 110, 18), 1, border_radius=5)
    for x in range(6, 104, 5):
        D.line(s, LAVENDER, (x, 3), (x + 2, 3)), D.line(s, LAVENDER, (x, 14), (x + 2, 14))
    return s


def Main():
    pygame.init()
    pygame.display.set_mode((64, 64))
    os.makedirs(OUT, exist_ok=True)
    Strip("cat", [Cat(0, "sleep"), Cat(1, "sleep"), Cat(0, "awake")])
    Save("blanket", Blanket())
    for name, func in (("cucumber", Cucumber), ("flea", Flea), ("scissors", Scissors), ("spray", Spray), ("dog", Dog),
                       ("duck", Duck), ("vacuum", Vacuum), ("bath", Bath), ("fish", Fish), ("yarn", Yarn)):
        Strip(name, [func(0), func(1)])
    Strip("sockleft", [Sock(0, False), Sock(1, False)])
    Strip("sockright", [Sock(0, True), Sock(1, True)])
    Strip("drop", [Drop(), Drop()])
    for name in ("thread", "wax", "steel", "tight", "wadding", "blanket", "dash", "fish", "slow", "sticky"):
        Save("icon_" + name, Icon(name))
    Strip("paw", [Paw(True), Paw(False)])
    Strip("fabrics", FABRICS)
    Save("cloth", Cloth())
    Save("title", Title())
    Save("vignette", Vignette())
    Save("window", WindowLight())
    Save("button", Button())
    icon = New(64, 64)
    icon.blit(pygame.transform.scale(Cat(0, "sleep"), (112, 84)), (2, -14))
    Save("appicon", icon)


if __name__ == "__main__":
    Main()
