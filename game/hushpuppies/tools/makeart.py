"""Draws every sprite and packs them into game/hushpuppies/art/sprites.png, with the name map SpriteSheet reads.
Needs Pillow. Run from the repo root: python game/hushpuppies/tools/makeart.py"""
import random

from PIL import Image, ImageDraw

INK = (20, 18, 31)
NIGHT = (30, 31, 58)
NAVY = (42, 45, 84)
INDIGO = (66, 66, 120)
SLATE = (98, 114, 164)
MIST = (164, 186, 214)
CREAM = (250, 240, 214)
AMBER = (255, 200, 87)
ORANGE = (242, 129, 59)
RED = (216, 67, 78)
WINE = (122, 42, 75)
BROWN = (110, 66, 56)
DARKBROWN = (72, 44, 52)
TAN = (196, 138, 90)
SAND = (226, 184, 128)
PINK = (244, 154, 160)
GREEN = (79, 157, 105)
PINE = (44, 92, 86)
LIME = (186, 222, 96)
MINT = (165, 224, 160)
STEEL = (120, 132, 156)
WHITE = (255, 252, 244)

sprites = {}


def Shade(colour, amount):
    return tuple(max(0, min(255, int(c * amount))) for c in colour[:3])


class Pic:
    def __init__(self, w, h):
        self.image = Image.new("RGBA", (w, h))
        self.draw = ImageDraw.Draw(self.image)

    def Rect(self, x, y, w, h, colour):
        self.draw.rectangle((x, y, x + w - 1, y + h - 1), fill=colour)
        return self

    def Ell(self, x, y, w, h, colour):
        self.draw.ellipse((x, y, x + w - 1, y + h - 1), fill=colour)
        return self

    def Px(self, colour, *points):
        for point in points:
            if 0 <= point[0] < self.image.width and 0 <= point[1] < self.image.height:
                self.image.putpixel((int(point[0]), int(point[1])), tuple(colour) + ((255,) if len(colour) == 3 else ()))
        return self

    def Line(self, colour, *points, width=1):
        self.draw.line(points, fill=colour, width=width)
        return self

    def Poly(self, colour, *points):
        self.draw.polygon(points, fill=colour)
        return self

    def Paste(self, other, x, y):
        self.image.alpha_composite(other.image if isinstance(other, Pic) else other, (x, y))
        return self

    def Outline(self, colour=INK):
        source = self.image.copy()
        w, h = source.size
        for y in range(h):
            for x in range(w):
                if source.getpixel((x, y))[3] == 0:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        if 0 <= x + dx < w and 0 <= y + dy < h and source.getpixel((x + dx, y + dy))[3] > 200:
                            self.image.putpixel((x, y), tuple(colour) + (255,))
                            break
        return self

    def Save(self, name):
        sprites[name] = self.image
        return self


# ---- The cat ----

COATS = [   # body, dark, belly, eyes
    ((78, 76, 124), (54, 52, 92), (120, 122, 170), AMBER),
    ((238, 146, 66), (196, 98, 48), (255, 214, 150), (90, 150, 90)),
    ((158, 168, 190), (112, 122, 150), (222, 228, 238), (90, 170, 210)),
    ((240, 222, 190), (120, 82, 78), (255, 246, 226), (80, 150, 220)),
    ((255, 214, 84), (222, 158, 50), (255, 244, 170), (220, 70, 80)),
]


def Hat(p, x, y):
    p.Ell(x, y, 10, 5, WHITE).Rect(x + 1, y + 3, 8, 3, WHITE).Rect(x + 1, y + 5, 8, 1, MIST)
    p.Px(MIST, (x + 2, y + 4), (x + 5, y + 4), (x + 7, y + 4), (x + 5, y + 1))


def Cat(coat, side, pose, frame):
    body, dark, belly, eye = COATS[coat]
    points = coat == 3      # Siamese: dark ears, paws and tail
    paw = dark if points else belly
    p = Pic(20, 24)
    isWalking = frame in (1, 3)
    swing = {0: 0, 1: 1, 2: 0, 3: -1, 4: 0}[frame]
    carry = pose == "carry"
    if side == "side":
        # Tail
        p.Line(dark, (5, 18), (2, 16), (1 + (swing > 0), 11), width=2)
        p.Rect(8 + swing * 2, 20, 3, 2, paw).Rect(11 - swing * 2, 20, 3, 2, dark)
        p.Ell(5, 13, 10, 8, body).Rect(11, 15, 3, 4, belly)
        p.Rect(7, 13, 8, 2, RED).Px(AMBER, (13, 15))
        p.Poly(dark if points else body, (6, 7), (6, 3), (10, 6)).Poly(dark, (12, 6), (15, 3), (15, 7))
        p.Ell(5, 5, 12, 9, body)
        if points:
            p.Rect(13, 9, 4, 4, dark)
        else:
            p.Rect(13, 10, 3, 3, belly)
        p.Px(PINK, (16, 10)).Rect(12, 8, 2, 3, eye).Px(INK, (13, 9))
        if frame == 4:
            p.Rect(12, 8, 2, 3, body).Rect(12, 10, 2, 1, INK)
        Hat(p, 5, 0)
        if carry:
            p.Rect(7, 5, 2, 9, dark).Rect(7, 3, 2, 2, paw)
        else:
            p.Rect(11 + swing, 16, 2, 3, dark).Rect(11 + swing, 18, 2, 1, paw)
    else:
        isUp = side == "up"
        p.Rect(6, 20 - (swing > 0), 3, 2, paw).Rect(11, 20 - (swing < 0), 3, 2, paw)
        if not isUp:
            p.Line(dark, (15, 18), (17, 16), (17 + (swing > 0), 12), width=2)
        p.Ell(5, 13, 10, 8, body)
        if not isUp:
            p.Ell(7, 15, 6, 5, belly)
        p.Rect(6, 13, 8, 2, RED)
        if not isUp:
            p.Px(AMBER, (9, 15), (10, 15))
        for x, tip in ((3, 3), (12, 16)):
            p.Poly(dark if points or isUp else body, (x, 7), (tip, 3), (x + 4, 7))
        if not isUp:
            p.Px(PINK, (4, 6), (15, 6))
        p.Ell(3, 5, 14, 9, body)
        if isUp:
            p.Line(dark, (10, 9), (10, 12)).Line(dark, (7, 10), (7, 11)).Line(dark, (13, 10), (13, 11))
            p.Line(dark, (10, 19), (12 + swing, 17), (13 + swing, 21), width=2)
        else:
            if points:
                p.Ell(7, 9, 6, 5, dark)
            else:
                p.Ell(7, 10, 6, 4, belly)
            if frame == 4:
                p.Rect(5, 10, 3, 1, INK).Rect(12, 10, 3, 1, INK)
            else:
                p.Rect(5, 8, 3, 3, eye).Rect(12, 8, 3, 3, eye).Rect(6, 8, 1, 3, INK).Rect(13, 8, 1, 3, INK)
            p.Px(PINK, (9, 11), (10, 11)).Px(INK, (9, 12), (10, 12))
        Hat(p, 5, 0)
        if carry:
            p.Rect(2, 5, 2, 9, body).Rect(16, 5, 2, 9, body).Rect(2, 3, 2, 2, paw).Rect(16, 3, 2, 2, paw)
        else:
            p.Rect(4, 15 + swing, 2, 4, dark).Rect(14, 15 - swing, 2, 4, dark)
    p.Outline().Save(f"cat{coat}_{side}_{pose}{frame}")


# ---- Dogs, facing right ----

def DogNap(name, coat, dark, light, ear, frame, collar, w=24):
    p = Pic(w, 18)
    puff = frame
    p.Ell(2, 7 - puff, w - 6, 10 + puff, coat).Ell(4, 12, w - 10, 5, dark)
    p.Ell(w - 13, 8, 11, 8, coat).Rect(w - 6, 12, 5, 4, light).Px(INK, (w - 2, 12), (w - 2, 13))
    p.Rect(w - 8, 11, 3, 1, INK)
    p.Rect(w - 14, 10, 2, 5, collar)
    if ear == "droop":
        p.Ell(w - 13, 9, 4, 8, dark)
    elif ear == "big":
        p.Poly(coat, (w - 12, 9), (w - 14, 2), (w - 8, 7)).Px(PINK, (w - 12, 6), (w - 11, 7))
    else:
        p.Rect(w - 11, 8, 3, 3, dark)
    p.Line(dark, (3, 13), (1, 15), (4, 16))
    p.Outline().Save(f"dog_{name}_nap{frame}")


def Legs(p, points, y, length, step, near, far):
    """Four legs. step runs 0 to 3."""
    offsets = {0: (0, 0, 0, 0), 1: (2, -1, -1, 2), 2: (0, 0, 0, 0), 3: (-1, 2, 2, -1)}[step]
    lifts = {0: (0, 0, 0, 0), 1: (1, 0, 0, 1), 2: (0, 0, 0, 0), 3: (0, 1, 1, 0)}[step]
    for i in (1, 3, 0, 2):
        p.Rect(points[i] + offsets[i], y, 3 if i in (0, 2) else 2, length - lifts[i], near if i in (0, 2) else far)


def Guard(state, frame):
    grey, dark, light = (170, 142, 128), (120, 92, 92), (240, 222, 200)
    p = Pic(24, 18)
    step = frame if state == "walk" else 0
    low = 3 if state in ("sniff", "eat") else 0
    nod = frame if state in ("sniff", "eat", "idle") else 0
    Legs(p, (4, 7, 12, 15), 12, 5, step, grey, dark)
    p.Ell(2, 4, 16, 10, grey).Ell(8, 7, 9, 7, light).Ell(3, 4, 8, 6, dark)
    p.Px(dark, (1, 6), (1, 5), (2, 6))
    hy = 1 + low + nod
    p.Rect(13, hy + 4, 3, 7, RED).Px(AMBER, (13, hy + 5), (13, hy + 8))
    p.Ell(12, hy, 11, 10, grey).Rect(12, hy, 3, 3, dark).Rect(19, hy, 2, 2, dark)
    p.Rect(17, hy + 5, 6, 4, light).Px(INK, (22, hy + 4), (21, hy + 4), (22, hy + 5)).Px(WHITE, (18, hy + 3))
    p.Px(INK, (19, hy + 3), (18, hy + 7), (19, hy + 8), (20, hy + 8), (21, hy + 8)).Px(WHITE, (20, hy + 7))
    if state == "eat" and frame:
        p.Rect(18, hy + 8, 4, 2, WINE)
    p.Outline().Save(f"dog_guard_{state}{frame}")


def Yapper(state, frame):
    coat, dark, light = (238, 176, 104), (188, 116, 72), (255, 232, 190)
    p = Pic(20, 18)
    step = frame if state == "walk" else 0
    low = 3 if state in ("sniff", "eat") else 0
    nod = frame if state in ("sniff", "eat", "idle") else 0
    Legs(p, (5, 7, 11, 13), 13, 4, step, coat, dark)
    p.Ell(4, 8, 11, 7, coat).Ell(8, 10, 6, 5, light)
    p.Line(dark, (4, 10), (2, 7 - nod), (3, 5 - nod))
    hy = 3 + low + nod
    p.Rect(11, hy + 6, 3, 2, (90, 190, 210))
    p.Poly(coat, (9, hy + 3), (7, hy - 3), (13, hy + 1)).Px(PINK, (9, hy), (10, hy + 1), (9, hy - 1))
    p.Poly(dark, (14, hy + 1), (18, hy - 3), (17, hy + 3))
    p.Ell(9, hy, 9, 7, coat).Rect(15, hy + 4, 4, 2, light).Px(INK, (18, hy + 3))
    p.Rect(14, hy + 2, 2, 2, INK).Px(WHITE, (14, hy + 2))
    if state in ("eat",) and frame:
        p.Rect(15, hy + 6, 3, 1, WINE)
    p.Outline().Save(f"dog_yapper_{state}{frame}")


def Hound(state, frame):
    coat, dark, light = (150, 86, 62), (92, 52, 58), (222, 172, 124)
    p = Pic(28, 18)
    step = frame if state == "walk" else 0
    low = 5 if state in ("sniff", "eat") else 0
    nod = frame if state in ("sniff", "eat", "idle") else 0
    Legs(p, (4, 7, 14, 17), 11, 6, step, coat, dark)
    p.Ell(2, 4, 18, 9, coat).Ell(4, 3, 10, 6, dark).Rect(6, 11, 11, 2, light)
    p.Line(dark, (3, 6), (1, 3), (2, 0))
    hy = 1 + low + nod
    p.Rect(16, hy + 4, 3, 5, (90, 110, 200))
    p.Ell(16, hy, 9, 8, coat).Rect(21, hy + 3, 6, 4, light).Rect(25, hy + 2, 2, 2, INK)
    p.Px(INK, (22, hy + 2)).Px(WHITE, (21, hy + 2)).Line(INK, (22, hy + 6), (25, hy + 6))
    p.Ell(15, hy + 1, 5, 9, dark)
    if state == "eat" and frame:
        p.Rect(22, hy + 7, 4, 1, WINE)
    p.Outline().Save(f"dog_hound_{state}{frame}")


# ---- Food ----

def Food():
    def Icon(name, draw):
        p = Pic(14, 14)
        draw(p)
        p.Outline().Save("food_" + name)

    def Mini(name, draw):
        p = Pic(11, 11)
        draw(p)
        p.Outline(BROWN).Save("mini_" + name)

    Icon("fish", lambda p: p.Ell(1, 4, 9, 6, (110, 170, 206)).Poly((78, 130, 176), (9, 7), (12, 3), (12, 10))
         .Rect(3, 7, 5, 2, MIST).Px(INK, (3, 6)).Px((78, 130, 176), (5, 4), (6, 4), (6, 5)))
    Mini("fish", lambda p: p.Ell(1, 3, 7, 5, (110, 170, 206)).Poly((78, 130, 176), (7, 5), (9, 3), (9, 7)).Px(INK, (3, 4)))
    Icon("corn", lambda p: p.Poly((206, 160, 104), (3, 4), (10, 4), (12, 12), (1, 12)).Rect(4, 1, 5, 3, (170, 122, 82))
         .Rect(4, 7, 5, 4, AMBER).Px(CREAM, (5, 8), (7, 9)))
    Mini("corn", lambda p: p.Poly((206, 160, 104), (3, 3), (7, 3), (9, 9), (1, 9)).Rect(3, 1, 5, 2, (170, 122, 82)).Rect(4, 5, 3, 3, AMBER))
    Icon("tomato", lambda p: p.Ell(1, 3, 12, 10, RED).Rect(5, 2, 4, 2, GREEN).Px(GREEN, (4, 4), (9, 4), (7, 1)).Rect(3, 6, 2, 2, PINK))
    Mini("tomato", lambda p: p.Ell(1, 2, 9, 8, RED).Rect(4, 1, 3, 2, GREEN).Px(PINK, (3, 5)))
    Icon("tomato_cut", lambda p: p.Ell(0, 5, 8, 7, RED).Ell(2, 7, 4, 3, PINK).Ell(6, 3, 8, 7, RED).Ell(8, 5, 4, 3, PINK)
         .Px(AMBER, (3, 8), (9, 6), (10, 6)))
    Mini("tomato_cut", lambda p: p.Ell(1, 2, 9, 8, RED).Ell(3, 4, 5, 4, PINK).Px(AMBER, (4, 5), (6, 6)))
    garlic = (238, 226, 236)
    Icon("garlic", lambda p: p.Ell(2, 5, 10, 8, garlic).Rect(6, 1, 2, 5, (200, 190, 160)).Line((196, 170, 200), (5, 6), (4, 11))
         .Line((196, 170, 200), (8, 6), (9, 11)))
    Mini("garlic", lambda p: p.Ell(1, 3, 9, 7, garlic).Rect(5, 1, 1, 3, (200, 190, 160)).Line((196, 170, 200), (4, 4), (3, 8)))
    Icon("garlic_cut", lambda p: p.Ell(1, 7, 6, 5, garlic).Ell(6, 3, 6, 5, garlic).Ell(7, 8, 6, 5, garlic)
         .Px((196, 170, 200), (3, 9), (8, 5), (10, 10)))
    Mini("garlic_cut", lambda p: p.Ell(1, 5, 5, 4, garlic).Ell(4, 1, 5, 4, garlic).Ell(6, 6, 4, 4, garlic))
    Icon("cheese", lambda p: p.Poly(AMBER, (1, 7), (10, 2), (12, 6), (12, 12), (1, 12)).Poly((255, 226, 140), (1, 7), (10, 2), (12, 6))
         .Rect(4, 9, 2, 2, ORANGE).Rect(8, 8, 2, 2, ORANGE))
    Mini("cheese", lambda p: p.Poly(AMBER, (1, 5), (7, 1), (9, 4), (9, 9), (1, 9)).Px(ORANGE, (4, 6), (7, 7), (7, 5)))
    Icon("steak", lambda p: p.Ell(1, 1, 12, 11, CREAM).Ell(2, 2, 10, 9, RED).Rect(5, 2, 2, 6, CREAM).Rect(5, 5, 5, 2, CREAM).Px(PINK, (3, 5), (3, 6), (8, 8), (9, 8))
         .Line(TAN, (3, 12), (10, 12)))
    Mini("steak", lambda p: p.Ell(1, 1, 9, 8, CREAM).Ell(2, 2, 7, 6, RED).Rect(4, 2, 1, 4, CREAM).Rect(4, 4, 3, 1, CREAM).Px(CREAM, (9, 8), (9, 9), (8, 9)))
    Icon("shroom", lambda p: p.Rect(5, 7, 4, 6, CREAM).Ell(1, 1, 12, 8, TAN).Rect(1, 6, 12, 1, BROWN).Rect(4, 3, 2, 2, SAND).Px(SAND, (9, 4)))
    Mini("shroom", lambda p: p.Rect(4, 5, 3, 5, CREAM).Ell(1, 1, 9, 6, TAN).Px(SAND, (3, 3), (6, 2)))
    Icon("shroom_cut", lambda p: p.Rect(3, 9, 3, 3, CREAM).Ell(0, 5, 8, 5, TAN).Ell(2, 6, 4, 3, CREAM)
         .Rect(9, 6, 3, 3, CREAM).Ell(6, 2, 8, 5, TAN).Ell(8, 3, 4, 3, CREAM))
    Mini("shroom_cut", lambda p: p.Rect(4, 5, 3, 5, CREAM).Ell(1, 1, 9, 6, TAN).Ell(3, 3, 5, 3, CREAM))

    def Dish(name, draw, plate=True):
        p = Pic(16, 16)
        if plate:
            p.Ell(0, 8, 16, 7, WHITE).Ell(2, 9, 12, 4, MIST)
        else:
            p.Ell(1, 6, 14, 9, SLATE).Rect(5, 13, 6, 2, SLATE).Ell(1, 5, 14, 5, MIST)
        draw(p)
        p.Outline().Save("dish_" + name)

    Dish("sardine", lambda p: p.Ell(2, 6, 9, 5, (206, 150, 84)).Poly((168, 104, 66), (10, 8), (14, 5), (14, 11))
         .Line(BROWN, (5, 6), (4, 10)).Line(BROWN, (8, 6), (7, 10)).Px(INK, (3, 8)))
    Dish("hushpuppy", lambda p: p.Ell(1, 6, 6, 6, TAN).Ell(9, 6, 6, 6, TAN).Ell(5, 3, 6, 6, ORANGE).Ell(5, 7, 6, 6, (222, 148, 74))
         .Px(CREAM, (3, 7), (7, 4), (11, 7), (7, 8)))
    Dish("soup", lambda p: p.Ell(3, 6, 10, 3, RED).Px(CREAM, (6, 7), (7, 7), (9, 7)).Px(GREEN, (8, 6), (10, 7)), plate=False)
    Dish("melt", lambda p: p.Rect(2, 4, 12, 3, SAND).Rect(2, 7, 12, 2, AMBER).Rect(2, 9, 12, 2, TAN).Px(AMBER, (4, 9), (9, 9), (9, 10), (12, 9))
         .Rect(3, 3, 10, 1, TAN))
    Dish("fondue", lambda p: p.Rect(2, 6, 12, 7, RED).Ell(2, 4, 12, 5, AMBER).Px((255, 236, 160), (5, 5), (6, 6), (10, 6)).Rect(4, 8, 2, 3, AMBER)
         .Line(MIST, (11, 5), (14, 0)).Rect(10, 4, 2, 2, SAND).Rect(0, 8, 2, 2, WINE).Rect(14, 8, 2, 2, WINE), plate=False)
    Dish("steak", lambda p: p.Ell(2, 5, 11, 7, BROWN).Ell(3, 5, 9, 5, (156, 84, 66)).Line(DARKBROWN, (5, 6), (4, 9)).Line(DARKBROWN, (9, 5), (8, 9))
         .Rect(11, 6, 2, 4, CREAM).Ell(9, 3, 6, 4, TAN))
    Dish("stew", lambda p: p.Ell(3, 6, 10, 3, ORANGE).Poly((110, 170, 206), (6, 7), (8, 2), (10, 7)).Px(MINT, (4, 7), (11, 7)).Px(RED, (5, 7), (11, 6)), plate=False)
    Dish("feast", lambda p: p.Ell(1, 6, 10, 6, (156, 84, 66)).Poly(AMBER, (4, 6), (9, 4), (10, 9), (5, 9)).Ell(9, 3, 6, 5, TAN).Rect(11, 7, 2, 3, CREAM)
         .Px(GREEN, (3, 10), (13, 10), (12, 11)).Px(AMBER, (7, 1), (6, 2), (8, 2), (7, 3)))


# ---- Furniture and stations. All stand on the bottom of a 16 pixel tile ----

COUNTER_TOP, COUNTER_LIP, COUNTER_FACE = (206, 176, 140), (168, 128, 104), (92, 62, 84)


def CounterBase(p, h=20):
    p.Rect(0, 0, 16, 11, COUNTER_TOP).Rect(0, 11, 16, 2, COUNTER_LIP).Rect(0, 13, 16, h - 13, COUNTER_FACE)
    p.Rect(2, 15, 12, h - 16, Shade(COUNTER_FACE, 1.2)).Rect(7, 15, 2, 1, AMBER)
    p.Rect(0, 0, 16, 1, Shade(COUNTER_TOP, 1.12)).Rect(0, h - 1, 16, 1, INK)


def Stove(name, pan, flame=None, lid=False, burnt=False, frame=0):
    p = Pic(16, 24)
    p.Rect(0, 4, 16, 11, (74, 80, 108)).Rect(0, 4, 16, 1, STEEL).Rect(0, 15, 16, 9, (58, 60, 88)).Rect(2, 17, 12, 5, INK)
    p.Rect(0, 23, 16, 1, INK).Px(RED, (3, 15)).Px(AMBER, (6, 15)).Px(MIST, (12, 15))
    if flame is not None:
        p.Rect(3, 18, 10, 3, (150, 52, 40)).Rect(4 + frame, 19, 8, 2, ORANGE).Px(AMBER, (6 + frame, 20), (9 - frame, 20))
        for x in range(2, 14, 3):
            p.Rect(x + frame, 11, 2, 2, ORANGE).Px(AMBER, (x + frame, 10 + frame))
    else:
        p.Ell(3, 6, 10, 6, INK).Ell(5, 7, 6, 4, (74, 80, 108))
    if pan:
        p.Ell(1, 5, 14, 8, INK).Ell(2, 5, 12, 6, STEEL)
        if burnt:
            p.Ell(3, 6, 10, 4, (40, 30, 44)).Px(ORANGE, (6, 7), (10, 8))
        elif lid:
            p.Ell(2, 2 + frame, 12, 8, MIST).Ell(3, 2 + frame, 9, 4, WHITE).Rect(7, 0 + frame, 2, 2, RED).Rect(2, 8 + frame, 12, 1, STEEL)
        else:
            p.Ell(3, 6, 10, 4, (176, 96, 60)).Px(AMBER, (5 + frame * 2, 7), (9, 8 - frame)).Px(CREAM, (7 - frame, 8), (11 - frame, 7))
    p.Save(name)


def Stations():
    Stove("stove", False)
    for f in (0, 1):
        Stove(f"stove_on{f}", True, flame=1, frame=f)
        Stove(f"stove_lid{f}", True, flame=1, lid=True, frame=f)
    Stove("stove_burnt", True, burnt=True)

    p = Pic(16, 20)
    CounterBase(p)
    p.Save("counter")

    p = Pic(16, 20)
    CounterBase(p)
    p.Rect(1, 2, 14, 8, BROWN).Rect(1, 2, 14, 7, SAND).Line(TAN, (3, 4), (8, 4)).Line(TAN, (5, 6), (11, 6))
    p.Rect(11, 1, 2, 6, MIST).Px(WHITE, (11, 1), (11, 2)).Rect(11, 7, 2, 3, WINE)
    p.Save("board")

    def Box(name, lid, eyes):
        p = Pic(18, 20)
        card, dark = (204, 156, 104), (158, 110, 80)
        p.Rect(1, 7, 16, 12, card).Rect(1, 15, 16, 4, Shade(card, 0.88))
        if lid:
            p.Rect(1, 5, 16, 5, Shade(card, 1.12)).Rect(8, 5, 2, 5, dark)
        else:
            p.Rect(2, 4, 14, 5, (62, 44, 62)).Poly(Shade(card, 1.12), (1, 7), (0, 2), (4, 4)).Poly(Shade(card, 1.12), (16, 7), (17, 2), (13, 4))
        if eyes:
            p.Rect(3, 10, 12, 5, (40, 32, 52)).Rect(5, 11, 3, 3, AMBER).Rect(11, 11, 3, 3, AMBER).Rect(6, 11, 1, 3, INK).Rect(12, 11, 1, 3, INK)
        else:
            p.Px(dark, (4, 13), (5, 12), (6, 13), (5, 14), (11, 16), (12, 16), (13, 16))
        p.Outline().Save(name)
    Box("box", False, False)
    Box("box_shut", True, False)
    Box("box_peek", True, True)

    p = Pic(18, 18)
    p.Rect(1, 3, 16, 14, (150, 98, 72)).Rect(1, 3, 16, 9, (92, 58, 60)).Rect(1, 12, 16, 2, TAN).Rect(1, 15, 16, 1, DARKBROWN)
    p.Rect(1, 3, 2, 14, TAN).Rect(15, 3, 2, 14, TAN)
    p.Outline().Save("crate")

    for name, colour, y in (("fan_off", RED, 9), ("fan_on", LIME, 5)):
        p = Pic(16, 20)
        p.Rect(1, 1, 14, 18, STEEL).Rect(1, 1, 14, 1, WHITE).Rect(3, 3, 10, 11, NIGHT).Rect(7, 5, 2, 7, SLATE)
        p.Rect(5, y, 6, 3, colour).Rect(4, 16, 8, 1, NIGHT)
        p.Outline().Save(name)

    p = Pic(24, 16)
    p.Rect(2, 1, 20, 12, (150, 98, 72)).Rect(4, 3, 16, 8, (34, 42, 92)).Px(CREAM, (7, 5), (16, 6), (12, 4)).Ell(14, 3, 4, 4, CREAM).Ell(13, 2, 4, 4, (34, 42, 92))
    p.Rect(1, 11, 22, 4, SAND).Rect(1, 14, 22, 2, TAN)
    for x in range(2, 22, 4):
        p.Rect(x, 0, 2, 3, RED).Rect(x + 2, 0, 2, 3, CREAM)
    # A waiting alley cat's ears
    p.Rect(6, 8, 6, 3, INK).Px(INK, (6, 7), (11, 7)).Px(LIME, (7, 9), (10, 9))
    p.Save("hatch")

    p = Pic(16, 28)
    p.Rect(0, 0, 16, 27, BROWN).Rect(1, 1, 14, 24, DARKBROWN).Rect(0, 27, 16, 1, INK).Rect(0, 0, 16, 1, TAN)
    pick = random.Random(4)
    for row in range(3):
        x = 1
        while x < 13:
            w, h = pick.choice((2, 2, 3)), pick.randint(4, 6)
            p.Rect(x, 8 + row * 8 - h, w, h, pick.choice((RED, GREEN, SLATE, AMBER, WINE, MIST, PINE)))
            x += w + pick.choice((0, 0, 1))
        p.Rect(1, 8 + row * 8, 14, 1, TAN)
    p.Save("shelf")

    p = Pic(16, 26)
    p.Poly((176, 96, 72), (4, 18), (11, 18), (10, 25), (5, 25)).Rect(3, 17, 10, 2, TAN)
    for a, b, colour in (((8, 17), (1, 8), GREEN), ((8, 17), (14, 7), GREEN), ((8, 17), (8, 2), MINT), ((8, 17), (3, 14), PINE), ((8, 17), (13, 14), PINE), ((8, 16), (4, 4), GREEN), ((8, 16), (12, 3), PINE)):
        p.Line(colour, a, b, width=2).Ell(b[0] - 2, b[1] - 1, 4, 4, colour)
    p.Outline().Save("plant")

    p = Pic(16, 20)
    p.Rect(0, 1, 16, 12, (166, 104, 76)).Rect(0, 1, 16, 1, SAND).Rect(0, 13, 16, 2, BROWN).Rect(1, 15, 3, 5, DARKBROWN).Rect(12, 15, 3, 5, DARKBROWN)
    p.Rect(2, 4, 12, 7, (222, 206, 190)).Px(RED, (4, 5), (8, 5), (12, 5), (6, 7), (10, 7), (4, 9), (8, 9), (12, 9))
    p.Save("table")

    for part in "lmr":
        p = Pic(16, 22)
        c, d = (94, 122, 176), (64, 82, 138)
        p.Rect(0, 1, 16, 9, c).Rect(0, 1, 16, 1, MIST).Rect(0, 10, 16, 6, Shade(c, 1.15)).Rect(0, 16, 16, 4, d).Rect(0, 20, 16, 2, INK)
        p.Rect(15, 2, 1, 14, d)
        if part == "l":
            p.Rect(0, 5, 4, 15, c).Rect(0, 5, 4, 2, MIST)
        if part == "r":
            p.Rect(12, 5, 4, 15, c).Rect(12, 5, 4, 2, MIST)
        p.Save("sofa_" + part)

    p = Pic(16, 30)
    p.Rect(7, 9, 2, 18, STEEL).Ell(3, 25, 10, 4, NAVY).Poly((255, 224, 150), (5, 1), (10, 1), (14, 11), (1, 11)).Rect(1, 10, 14, 2, AMBER)
    p.Outline().Save("lamp")

    # Doors. "h" is in a wall running left to right, "v" up and down.
    wood, woodDark = (178, 114, 76), (128, 78, 64)
    p = Pic(16, 22)
    p.Rect(0, 0, 16, 22, INK).Rect(1, 1, 14, 20, wood).Rect(3, 3, 10, 7, woodDark).Rect(3, 12, 10, 7, woodDark).Rect(11, 10, 2, 2, AMBER)
    p.Save("door_h_shut")
    p = Pic(16, 22)
    p.Rect(0, 0, 3, 22, INK).Rect(0, 1, 2, 20, wood).Rect(13, 0, 3, 22, INK).Rect(14, 1, 2, 20, woodDark)
    p.Save("door_h_open")
    p = Pic(16, 26)
    p.Rect(4, 0, 8, 26, INK).Rect(5, 1, 6, 10, Shade(wood, 1.15)).Rect(5, 11, 6, 14, wood).Rect(6, 13, 4, 10, woodDark).Px(AMBER, (9, 18), (9, 17))
    p.Save("door_v_shut")
    p = Pic(16, 26)
    p.Rect(0, 1, 16, 9, INK).Rect(1, 2, 14, 7, wood).Rect(3, 3, 10, 5, woodDark).Px(AMBER, (12, 5))
    p.Save("door_v_open")


# ---- Floors ----

def Floors():
    pick = random.Random(11)
    for f in (0, 1):
        a = (150, 162, 190) if f else (124, 138, 172)
        p = Pic(16, 16).Rect(0, 0, 16, 16, a).Rect(0, 0, 16, 1, Shade(a, 1.07)).Rect(0, 15, 16, 1, Shade(a, 0.93))
        p.Save(f"floor_tile{f}")

        a = (144, 102, 84)
        p = Pic(16, 16).Rect(0, 0, 16, 16, a)
        for row in range(4):
            p.Rect(0, row * 4, 16, 3, Shade(a, 1 + 0.05 * ((row + f) % 2)))
            p.Rect(0, row * 4 + 3, 16, 1, Shade(a, 0.84))
            p.Px(Shade(a, 0.8), ((row * 5 + f * 8) % 16, row * 4), ((row * 5 + f * 8) % 16, row * 4 + 1), ((row * 5 + f * 8) % 16, row * 4 + 2))
        p.Save(f"floor_wood{f}")

        a = (128, 62, 84) if f else (120, 56, 80)
        p = Pic(16, 16).Rect(0, 0, 16, 16, a)
        for x, y in ((8, 4), (7, 5), (9, 5), (8, 6)) if f else ((0, 12), (15, 12), (0, 11)):
            p.Px((160, 92, 100), (x, y))
        p.Save(f"floor_rug{f}")

        a = (104, 110, 134)
        p = Pic(16, 16).Rect(0, 0, 16, 16, a).Rect(0, 0, 16, 1, Shade(a, 0.85)).Rect(0, 8, 16, 1, Shade(a, 0.85))
        p.Rect(4 + f * 6, 0, 1, 8, Shade(a, 0.85)).Rect(11 - f * 6, 8, 1, 8, Shade(a, 0.85))
        for _ in range(5):
            p.Px(Shade(a, 1.1), (pick.randint(1, 14), pick.randint(1, 14)))
        p.Save(f"floor_stone{f}")

        a = (66, 118, 104) if f else (62, 112, 100)
        p = Pic(16, 16).Rect(0, 0, 16, 16, a)
        for _ in range(5):
            x, y = pick.randint(1, 14), pick.randint(2, 14)
            p.Px((92, 150, 116), (x, y), (x, y - 1))
        p.Save(f"floor_grass{f}")

    for i in range(3):
        a = (24, 34, 58)
        p = Pic(16, 16).Rect(0, 0, 16, 16, a)
        for _ in range(3):
            x, y = pick.randint(1, 14), pick.randint(2, 14)
            p.Px((38, 56, 78), (x, y), (x, y - 1), (x + 1, y))
        if i == 1:
            p.Ell(2, 4, 12, 10, (32, 54, 72)).Ell(4, 5, 7, 5, (44, 74, 86))
        if i == 2:
            p.Px(PINK, (5, 6), (6, 5), (7, 6), (6, 7)).Px(AMBER, (6, 6)).Px(MIST, (11, 11))
        p.Save(f"garden{i}")

    p = Pic(24, 16)
    p.Ell(0, 2, 24, 13, WINE).Ell(2, 4, 20, 9, (196, 110, 116)).Ell(4, 5, 16, 6, (222, 146, 140))
    p.Save("bed")
    for name, glow in (("vent_in", SLATE), ("vent_out", GREEN)):
        p = Pic(16, 16)
        p.Rect(1, 1, 14, 14, INK).Rect(2, 2, 12, 12, STEEL)
        for y in (4, 7, 10):
            p.Rect(3, y, 10, 2, NIGHT)
        p.Px(glow, (2, 2), (13, 2), (2, 13), (13, 13))
        if name == "vent_out":
            p.Px(LIME, (8, 4), (7, 5), (9, 5), (8, 10), (7, 11), (9, 11))
        p.Save(name)


# ---- Interface ----

def Interface():
    Pic(16, 12).Ell(1, 3, 14, 9, MIST).Ell(3, 3, 9, 5, WHITE).Rect(1, 9, 14, 2, STEEL).Rect(7, 1, 2, 3, RED).Outline().Save("ui_lid")
    Pic(16, 14).Rect(1, 3, 14, 9, SAND).Rect(1, 11, 14, 2, BROWN).Rect(10, 1, 3, 7, MIST).Rect(10, 8, 3, 4, WINE).Outline().Save("ui_board")
    p = Pic(16, 16).Ell(1, 1, 14, 14, STEEL).Ell(3, 3, 10, 10, NIGHT)
    p.Poly(LIME, (8, 7), (6, 3), (10, 3)).Poly(LIME, (7, 8), (3, 10), (5, 12)).Poly(LIME, (8, 8), (12, 9), (11, 12)).Rect(7, 7, 2, 2, WHITE).Save("ui_fan")
    Pic(14, 14).Ell(1, 1, 12, 12, CREAM).Line(INK, (7, 3), (7, 7), (9, 8)).Outline().Save("ui_clock")
    for name, colour, eye in (("ui_life", (120, 116, 176), AMBER), ("ui_life_gone", (44, 42, 66), INK)):
        p = Pic(14, 14).Poly(colour, (1, 5), (2, 1), (6, 4)).Poly(colour, (12, 5), (11, 1), (7, 4)).Ell(1, 3, 12, 10, colour)
        if name == "ui_life":
            p.Rect(3, 6, 3, 3, eye).Rect(8, 6, 3, 3, eye).Rect(4, 6, 1, 3, INK).Rect(9, 6, 1, 3, INK).Px(PINK, (6, 10), (7, 10))
        else:
            p.Px(SLATE, (3, 6), (5, 8), (5, 6), (3, 8), (4, 7), (8, 6), (10, 8), (10, 6), (8, 8), (9, 7))
        p.Outline().Save(name)
    Pic(14, 12).Ell(2, 2, 10, 8, (62, 50, 70)).Rect(4, 6, 2, 2, INK).Rect(8, 6, 2, 2, INK).Px(MIST, (4, 3), (5, 3)).Outline().Save("ui_nose")
    Pic(10, 7).Rect(1, 2, 6, 3, STEEL).Px(WHITE, (2, 2), (3, 2), (4, 2)).Rect(7, 2, 2, 2, WINE).Save("ui_knife")
    Pic(12, 12).Poly(ORANGE, (6, 0), (11, 7), (9, 11), (3, 11), (1, 7)).Poly(AMBER, (6, 5), (8, 9), (6, 10), (4, 9)).Outline(WINE).Save("ui_burnt")
    Pic(12, 11).Rect(4, 1, 4, 5, LIME).Poly(LIME, (1, 5), (10, 5), (6, 9), (5, 9)).Outline().Save("ui_arrow")
    p = Pic(13, 13).Ell(3, 3, 7, 7, AMBER)
    p.Px(ORANGE, (6, 0), (6, 1), (6, 11), (6, 12), (0, 6), (1, 6), (11, 6), (12, 6), (2, 2), (10, 2), (2, 10), (10, 10)).Save("ui_sun")
    for name, colour in (("ui_moon", CREAM), ("ui_moon_dark", INDIGO)):
        Pic(11, 11).Ell(0, 0, 11, 11, colour).Ell(4, -1, 9, 9, (0, 0, 0, 0)).Save(name)
    for name, colour, pad in (("ui_paw_big", AMBER, (255, 232, 170)), ("ui_paw_empty", NAVY, INDIGO)):
        p = Pic(22, 21).Ell(5, 10, 12, 10, colour).Ell(1, 6, 5, 7, colour).Ell(6, 1, 5, 7, colour).Ell(11, 1, 5, 7, colour).Ell(16, 6, 5, 7, colour)
        p.Ell(8, 12, 6, 5, pad).Outline().Save(name)

    def Bubble(name, draw, fill=WHITE):
        p = Pic(15, 17).Ell(1, 1, 13, 12, fill).Rect(3, 1, 9, 12, fill).Poly(fill, (5, 12), (9, 12), (7, 15))
        draw(p)
        p.Outline().Save("bubble_" + name)
    Bubble("alert", lambda p: p.Rect(6, 3, 3, 5, WHITE).Rect(6, 9, 3, 2, WHITE), RED)
    Bubble("what", lambda p: p.Rect(5, 3, 4, 2, ORANGE).Rect(8, 4, 2, 3, ORANGE).Rect(6, 6, 3, 2, ORANGE).Rect(6, 9, 2, 2, ORANGE))
    Bubble("nose", lambda p: p.Ell(3, 4, 6, 5, INK).Px(WHITE, (4, 5)).Px(GREEN, (10, 4), (11, 5), (10, 6), (11, 7), (10, 8), (12, 3)))
    Bubble("heart", lambda p: p.Ell(3, 3, 5, 5, RED).Ell(7, 3, 5, 5, RED).Poly(RED, (3, 6), (11, 6), (7, 10)))
    Bubble("eye", lambda p: p.Ell(2, 4, 11, 6, INK).Ell(3, 5, 9, 4, WHITE).Rect(6, 5, 3, 4, INK))


# ---- Title ----

def Title():
    w, h = 480, 270
    p = Pic(w, h)
    # Kitchen wall and floor
    p.Rect(0, 0, w, h, (40, 38, 76))
    for x in range(0, w, 24):
        p.Rect(x, 0, 12, 190, (44, 42, 82))
    # Window with a big moon
    p.Rect(142, 0, 196, 136, (70, 50, 82)).Rect(148, 0, 184, 130, (26, 32, 74))
    p.Ell(198, 14, 84, 84, (52, 58, 110)).Ell(206, 22, 68, 68, (250, 236, 196)).Ell(222, 34, 14, 12, (232, 212, 170)).Ell(246, 58, 18, 14, (232, 212, 170)).Ell(226, 68, 8, 7, (232, 212, 170))
    for x, top in ((148, 104), (172, 92), (202, 110), (236, 98), (268, 108), (300, 94)):
        p.Rect(x, top, 32, 130 - top, (20, 22, 52)).Poly((20, 22, 52), (x - 3, top), (x + 16, top - 11), (x + 35, top))
        p.Rect(x + 8, top + 8, 4, 5, (255, 200, 87) if x % 3 == 0 else (38, 40, 84))
    p.Rect(237, 0, 5, 130, (70, 50, 82)).Rect(136, 130, 208, 7, (104, 76, 104)).Rect(136, 136, 208, 2, (50, 36, 64))
    # Hanging pans
    p.Rect(18, 26, 100, 3, STEEL).Rect(362, 26, 100, 3, STEEL)
    for x, r in ((30, 18), (62, 24), (98, 15), (376, 24), (412, 16), (444, 21)):
        p.Rect(x, 29, 2, 14, STEEL).Ell(x - r // 2, 42, r + 2, r + 2, (28, 26, 54)).Ell(x - r // 2 + 2, 44, r - 3, r - 3, (92, 84, 128))
    # Worktop
    p.Rect(0, 186, w, 5, (232, 196, 150)).Rect(0, 191, w, 5, (168, 122, 100)).Rect(0, 196, w, h - 196, (78, 50, 78))
    for x in range(6, w, 80):
        p.Rect(x, 203, 68, 60, (92, 60, 88)).Rect(x + 3, 206, 62, 54, (84, 54, 82)).Rect(x + 30, 209, 10, 3, (232, 176, 90))
    # Stove and pan
    p.Rect(92, 178, 66, 9, (52, 54, 86)).Rect(92, 178, 66, 2, STEEL)
    for x in range(100, 152, 7):
        p.Poly(ORANGE, (x, 178), (x + 3, 171), (x + 6, 178)).Poly(AMBER, (x + 1, 178), (x + 3, 174), (x + 5, 178))
    p.Poly((34, 32, 56), (92, 156), (158, 156), (150, 173), (100, 173)).Rect(90, 154, 70, 4, (128, 136, 168)).Rect(158, 156, 32, 5, (34, 32, 56)).Rect(182, 156, 10, 5, (170, 70, 74))
    for x, colour in ((98, TAN), (112, ORANGE), (127, TAN), (141, ORANGE)):
        p.Ell(x, 145, 14, 12, colour).Ell(x + 3, 147, 5, 3, SAND)
    # Glow
    glow = Image.new("RGBA", (w, h))
    g = ImageDraw.Draw(glow)
    for i in range(9):
        r = 110 - i * 11
        g.ellipse((125 - r, 150 - r * 0.8, 125 + r, 150 + r * 0.8), fill=(255, 170, 80, 7 + i * 3))
    p.image.alpha_composite(glow)
    p.Save("title_back")

    for c, (body, dark, light, eye) in enumerate(COATS):
        for f in range(3):
            p = Pic(110, 96)
            # Tail, body, then head
            tip = (6 + f * 4, 34 - f * 3)
            p.Line(dark, (28, 84), (10, 78), (6, 58), tip, width=6).Ell(tip[0] - 3, tip[1] - 3, 7, 7, dark)
            p.Ell(18, 46, 46, 50, body).Rect(18, 74, 46, 16, body).Ell(34, 56, 26, 32, light)
            p.Rect(24, 86, 14, 5, light).Rect(46, 86, 14, 5, light)
            ears = dark if c == 3 else body
            p.Poly(ears, (20, 24), (19, 6), (36, 18)).Poly(PINK, (23, 20), (22, 11), (31, 18)).Poly(ears, (50, 18), (66, 6), (66, 26)).Poly(PINK, (55, 18), (63, 11), (63, 21))
            p.Ell(17, 14, 52, 38, body).Ell(32, 32, 26, 17, light)
            p.Rect(24, 50, 38, 7, RED).Rect(24, 55, 38, 2, WINE).Ell(41, 54, 7, 7, AMBER)
            if f == 1:
                p.Ell(26, 26, 11, 12, eye).Ell(48, 26, 11, 12, eye).Rect(32, 26, 4, 12, INK).Rect(54, 26, 4, 12, INK).Px(WHITE, (31, 28), (53, 28), (30, 28), (52, 28))
            else:
                p.Ell(26, 26, 11, 12, eye).Ell(48, 26, 11, 12, eye).Rect(33, 26, 3, 12, INK).Rect(55, 26, 3, 12, INK)
                p.Rect(26, 25, 11, 4, body).Rect(48, 25, 11, 4, body)
            p.Poly(PINK, (42, 36), (48, 36), (45, 39)).Line(INK, (45, 39), (45, 41)).Line(INK, (40, 42), (45, 41), (50, 42))
            # Chef's hat
            p.Ell(18, 0, 22, 15, WHITE).Ell(30, -5, 26, 19, WHITE).Ell(46, 0, 20, 15, WHITE).Rect(24, 8, 38, 11, WHITE).Rect(24, 16, 38, 3, MIST)
            # A paw with a spatula, reaching for the pan
            lift = f
            p.Line(body, (60, 66), (74, 62 - lift), width=8).Ell(70, 57 - lift, 10, 9, light)
            p.Line((190, 150, 110), (76, 62 - lift), (92, 48 - lift), width=3).Poly(MIST, (90, 50 - lift), (98, 38 - lift), (106, 44 - lift), (97, 54 - lift))
            p.Outline().Save(f"title_cat{c}_{f}")

    for f in range(2):
        coat, dark, light = (170, 142, 128), (120, 92, 92), (240, 222, 200)
        p = Pic(130, 34)
        p.Ell(30, 2 - f, 84, 44 + f, coat).Ell(60, 0 - f, 50, 26, dark)
        p.Ell(4, 6, 54, 30, coat).Ell(38, 6, 16, 20, dark).Ell(2, 16, 34, 18, light)
        p.Ell(1, 13, 12, 8, INK).Px(WHITE, (4, 15), (5, 15)).Line(INK, (24, 14), (29, 16), (34, 14), width=2)
        p.Line(INK, (12, 26), (20, 29), (30, 25)).Rect(16, 26, 3, 3, WHITE)
        p.Rect(56, 12, 7, 20, RED).Ell(56, 24, 7, 7, AMBER)
        p.Rect(30, 28, 26, 6, light).Rect(100, 28, 20, 6, coat)
        p.Outline().Save(f"title_dog{f}")
        sprites[f"title_dog{f}"] = p.image.crop((0, 0, 130, 29))

    Logo()


LETTERS = {
    "H": ["##..##", "##..##", "##..##", "######", "######", "##..##", "##..##", "##..##"],
    "U": ["##..##", "##..##", "##..##", "##..##", "##..##", "##..##", "######", ".####."],
    "S": [".#####", "######", "##....", "#####.", ".#####", "....##", "######", "#####."],
    "P": ["#####.", "######", "##..##", "##..##", "######", "#####.", "##....", "##...."],
    "I": ["##", "##", "##", "##", "##", "##", "##", "##"],
    "E": ["######", "######", "##....", "#####.", "#####.", "##....", "######", "######"],
}


def Logo():
    """Fat letters with a crispy top and a drop shadow."""
    scale = 5
    words = "HUSH PUPPIES"
    width = sum((len(LETTERS[c][0]) + 1 if c != " " else 4) * scale for c in words)
    p = Pic(width + 8, 62)
    x = 2
    for index, char in enumerate(words):
        if char == " ":
            x += 4 * scale
            continue
        rows = LETTERS[char]
        y0 = 6 + (2 if index % 2 else -2)
        for y, row in enumerate(rows):
            for cx, cell in enumerate(row):
                if cell == "#":
                    colour = [(255, 226, 140), AMBER, AMBER, (252, 178, 74), (252, 178, 74), ORANGE, ORANGE, (214, 96, 54)][y]
                    p.Rect(x + cx * scale, y0 + y * scale, scale, scale, colour)
        x += (len(rows[0]) + 1) * scale
    pick = random.Random(5)
    source = p.image.copy()
    for _ in range(170):    # Crumbs
        a, b = pick.randint(0, p.image.width - 3), pick.randint(0, 50)
        if source.getpixel((a, b))[3] and source.getpixel((a + 1, b))[3]:
            p.Px(pick.choice((CREAM, (214, 96, 54), (255, 236, 170))), (a, b))
    p.Outline().Outline()
    out = Pic(p.image.width, p.image.height + 4)
    shadow = Image.new("RGBA", p.image.size, INK + (0,))
    shadow.paste(INK + (255,), mask=p.image.getchannel("A"))
    out.Paste(shadow, 0, 3).Paste(p, 0, 0).Save("title_logo")


def Pack():
    """Shelf packing, tallest first."""
    width = 512
    x = y = shelf = 0
    places = {}
    for name, image in sorted(sprites.items(), key=lambda kv: (-kv[1].height, kv[0])):
        if x + image.width + 1 > width:
            x, y, shelf = 0, y + shelf + 1, 0
        places[name] = (x, y)
        x += image.width + 1
        shelf = max(shelf, image.height)
    sheet = Image.new("RGBA", (width, y + shelf))
    with open("game/hushpuppies/art/sprites.txt", "w", newline="\n") as file:
        for name, (x, y) in places.items():
            sheet.paste(sprites[name], (x, y))
            file.write(f"{name} {x} {y} {sprites[name].width} {sprites[name].height}\n")
    sheet.save("game/hushpuppies/art/sprites.png", optimize=True)
    print(f"{len(sprites)} sprites, sheet {sheet.size}")


if __name__ == "__main__":
    for coat in range(len(COATS)):
        for side in ("down", "up", "side"):
            for frame in range(5):
                for pose in ("walk", "carry"):
                    Cat(coat, side, pose, frame)
    for draw in (Guard, Yapper, Hound):
        for state, count in (("idle", 2), ("walk", 4), ("sniff", 2), ("eat", 2)):
            for frame in range(count):
                draw(state, frame)
    for frame in (0, 1):
        DogNap("guard", (170, 142, 128), (120, 92, 92), (240, 222, 200), "fold", frame, RED)
        DogNap("yapper", (238, 176, 104), (188, 116, 72), (255, 232, 190), "big", frame, (90, 190, 210), 20)
        DogNap("hound", (150, 86, 62), (92, 52, 58), (222, 172, 124), "droop", frame, (90, 110, 200), 27)
    Food()
    Stations()
    Floors()
    Interface()
    Title()
    Pack()
