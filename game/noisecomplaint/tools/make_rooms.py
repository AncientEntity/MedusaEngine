"""Draws the flats, the corridor and the tower block. Run from the repo root: python game/noisecomplaint/tools/make_rooms.py"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "art" / "rooms"
W, H = 500, 280         # A little bigger than the view, for screen shake
WALL = 186              # Where the wall meets the floor
INK = (27, 18, 38)


def Mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


class Room:
    def __init__(self, wall, floor, seed=1, size=(W, H)):
        self.random = random.Random(seed)
        self.im = Image.new("RGB", size, wall)
        self.d = ImageDraw.Draw(self.im)
        self.wall, self.floor = wall, floor

    def Rect(self, x, y, w, h, color, outline=INK, light=True):
        d = self.d
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=color)
        if light and w > 4 and h > 4:
            d.line((x + 1, y + 1, x + w - 2, y + 1), fill=Mix(color, (255, 255, 255), 0.22))
            d.line((x + 1, y + h - 2, x + w - 2, y + h - 2), fill=Mix(color, (20, 10, 40), 0.3))
        if outline:
            d.rectangle((x, y, x + w - 1, y + h - 1), outline=outline)

    def Oval(self, x, y, w, h, color, outline=INK):
        self.d.ellipse((x, y, x + w - 1, y + h - 1), fill=color, outline=outline)

    def Poly(self, pts, color, outline=INK):
        self.d.polygon(pts, fill=color, outline=outline)

    def Line(self, pts, color, width=1):
        self.d.line(pts, fill=color, width=width)

    def Wallpaper(self, kind, a, b):
        d = self.d
        if kind == "stripe":
            for x in range(0, W, 16):
                d.rectangle((x, 0, x + 7, WALL), fill=a)
        elif kind == "diamond":
            for y in range(-10, WALL, 14):
                for x in range(-10, W, 20):
                    ox = 10 if (y // 14) % 2 else 0
                    d.polygon([(x + ox, y + 5), (x + ox + 4, y + 10), (x + ox, y + 15), (x + ox - 4, y + 10)], fill=a)
                    d.point((x + ox, y + 10), fill=b)
        elif kind == "damask":
            for y in range(0, WALL, 24):
                for x in range(0, W, 24):
                    ox = 12 if (y // 24) % 2 else 0
                    d.ellipse((x + ox + 4, y + 2, x + ox + 12, y + 16), fill=a)
                    d.ellipse((x + ox + 6, y + 5, x + ox + 10, y + 13), fill=self.wall)
                    d.line((x + ox + 8, y + 16, x + ox + 8, y + 21), fill=a)
        elif kind == "plaster":
            for _ in range(60):
                x, y = self.random.randrange(W), self.random.randrange(WALL)
                w = self.random.randrange(8, 46)
                d.rectangle((x, y, x + w, y + self.random.randrange(2, 9)), fill=a if self.random.random() < 0.7 else b)
        elif kind == "brick":
            for y in range(0, WALL, 10):
                for x in range(-10 if (y // 10) % 2 else 0, W, 22):
                    d.rectangle((x, y, x + 20, y + 8), fill=Mix(a, b, self.random.random()))

    def Boards(self, a, b, line):
        """Floorboards in perspective, so the arena reads as a floor and not another wall."""
        d = self.d
        d.rectangle((0, WALL, W, H), fill=a)
        cx = W / 2
        for i in range(-24, 25):
            x0, x1 = cx + i * 22, cx + i * 40
            if i % 2:
                d.polygon([(x0, WALL), (x0 + 22, WALL), (x1 + 40, H), (x1, H)], fill=b)
            d.line((x0, WALL, x1, H), fill=line)
        d.rectangle((0, WALL - 6, W, WALL), fill=Mix(a, (255, 255, 255), 0.12), outline=INK)

    def Rug(self, x, y, w, h, color, trim):
        s = 26
        self.Poly([(x + s, y), (x + w - s, y), (x + w, y + h), (x, y + h)], color)
        self.Line([(x + s + 6, y + 3), (x + w - s - 6, y + 3), (x + w - 9, y + h - 4), (x + 9, y + h - 4), (x + s + 6, y + 3)], trim)

    def Window(self, x, y, w, h, sky, moon=True, frame=(196, 186, 200), sun=False):
        self.Rect(x - 4, y - 4, w + 8, h + 8, frame)
        for i in range(h):
            self.Line([(x, y + i), (x + w - 1, y + i)], Mix(sky[0], sky[1], i / h))
        if moon:
            self.Oval(x + w - 24, y + 7, 15, 15, (248, 244, 214), None)
            self.Oval(x + w - 28, y + 5, 14, 14, Mix(sky[0], sky[1], 0.2), None)
            for _ in range(14):
                self.d.point((x + self.random.randrange(w), y + self.random.randrange(h // 2)), fill=(236, 236, 255))
        if sun:
            self.Oval(x + w // 2 - 13, y + h - 34, 26, 26, (255, 240, 176), None)
        px = x
        while px < x + w:       # Neighbouring rooftops
            bw, bh = self.random.randrange(9, 18), self.random.randrange(8, h // 3)
            bw = min(bw, x + w - px)
            self.d.rectangle((px, y + h - bh, px + bw - 1, y + h - 1), fill=Mix(sky[0], INK, 0.55))
            if moon:
                for wy in range(y + h - bh + 3, y + h - 3, 5):
                    if self.random.random() < 0.4:
                        self.d.rectangle((px + 3, wy, px + 4, wy + 1), fill=(250, 214, 120))
            px += bw
        self.Rect(x + w // 2 - 1, y, 3, h, frame, None, False)
        self.Rect(x, y + h // 2 - 1, w, 3, frame, None, False)
        self.Rect(x - 7, y + h + 3, w + 14, 5, frame)

    def Curtain(self, x, y, w, h, color):
        for i in range(0, w, 6):
            self.d.rectangle((x + i, y, x + i + 5, y + h + (3 if (i // 6) % 2 else 0)), fill=Mix(color, INK, 0.25 if (i // 6) % 2 else 0))
        self.d.line((x, y, x, y + h), fill=INK)
        self.d.line((x + w, y, x + w, y + h), fill=INK)

    def Picture(self, x, y, w, h, frame, paint):
        self.Rect(x, y, w, h, frame)
        self.d.rectangle((x + 3, y + 3, x + w - 4, y + h - 4), fill=paint)

    def Lamp(self, x, y, shade, glow):
        self.Glow(x, y + 8, 62, glow, 0.42)
        self.Line([(x, y + 14), (x, WALL - 2)], INK, 3)
        self.Rect(x - 8, WALL - 4, 17, 5, (72, 56, 74))
        self.Poly([(x - 8, y), (x + 8, y), (x + 14, y + 16), (x - 14, y + 16)], shade)

    def Glow(self, cx, cy, radius, color, strength):
        """Dithered light: three hard-edged rings, blended with a checker so it stays pixel art."""
        a = np.asarray(self.im).astype(np.float32)
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        dist = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2) / radius
        level = np.clip(1 - dist, 0, 1) * 5 + ((xx + yy) % 2) * 0.5
        level = np.floor(level) / 5 * strength
        a = a + (np.array(color) - a) * np.clip(level, 0, 1)[..., None] * 0.6
        self.im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        self.d = ImageDraw.Draw(self.im)

    def Beam(self, pts, color, strength):
        mask = Image.new("L", self.im.size)
        ImageDraw.Draw(mask).polygon(pts, fill=int(255 * strength))
        self.im.paste(Image.new("RGB", self.im.size, color), (0, 0), mask)
        self.d = ImageDraw.Draw(self.im)

    def Save(self, name, dim=0.0, tint=INK):
        """Pushes the scenery back: darker towards the edges, so fighters pop."""
        a = np.asarray(self.im).astype(np.float32)
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        edge = np.clip(np.abs(xx - a.shape[1] / 2) / (a.shape[1] / 2), 0, 1) ** 2 * 0.32 + np.clip(1 - yy / 70, 0, 1) * 0.22
        edge = np.floor(edge * 12 + ((xx + yy) % 2) * 0.5) / 12 + dim
        a += (np.array(tint) - a) * np.clip(edge, 0, 0.8)[..., None]
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).quantize(96, dither=0).save(OUT / f"{name}.png", optimize=True)
        print(name)


NIGHT = ((22, 26, 66), (66, 62, 122))


def Bedroom(name, dawn=False):
    r = Room((70, 88, 140) if not dawn else (214, 156, 132), None, 4)
    r.Wallpaper("diamond", (82, 101, 154) if not dawn else (226, 172, 142), (150, 166, 206) if not dawn else (250, 214, 170))
    r.Boards((92, 74, 98), (84, 66, 92), (66, 50, 78)) if not dawn else r.Boards((176, 116, 96), (166, 106, 90), (134, 82, 80))
    r.Window(204, 32, 92, 84, NIGHT if not dawn else ((250, 150, 104), (255, 220, 140)), not dawn, sun=dawn)
    c = (112, 84, 142) if not dawn else (206, 96, 108)
    r.Curtain(180, 24, 24, 104, c)
    r.Curtain(296, 24, 24, 104, c)
    r.Rect(172, 20, 156, 5, (120, 84, 72))
    # Bed
    r.Rect(20, 112, 12, 76, (124, 82, 66))
    r.Rect(124, 138, 9, 50, (124, 82, 66))
    r.Rect(30, 150, 96, 24, (222, 222, 238))
    r.Poly([(58, 146), (126, 148), (126, 176), (62, 178)], (92, 118, 190))
    for x in range(66, 122, 14):
        r.Line([(x, 148), (x + 2, 176)], (126, 152, 214))
    r.Oval(32, 140, 32, 15, (244, 244, 250))
    # Bedside table with an empty space where the clock goes
    r.Rect(146, 148, 28, 40, (140, 94, 72))
    r.Rect(150, 156, 20, 12, (120, 78, 62))
    r.Oval(158, 160, 4, 4, (232, 190, 96))
    # Wardrobe
    r.Rect(364, 64, 74, 126, (128, 86, 74))
    r.Rect(370, 72, 30, 110, (146, 100, 82))
    r.Rect(402, 72, 30, 110, (146, 100, 82))
    r.Oval(394, 124, 5, 5, (236, 196, 100))
    r.Oval(404, 124, 5, 5, (236, 196, 100))
    r.Picture(58, 60, 34, 28, (190, 150, 90), (126, 176, 156) if not dawn else (250, 226, 170))
    r.Line([(62, 82), (74, 70), (80, 76), (88, 68)], (72, 116, 120))
    r.Picture(98, 72, 20, 24, (92, 72, 92), (226, 200, 180))
    r.Rug(130, 196, 240, 30, (140, 92, 140) if not dawn else (206, 104, 96), (206, 168, 196))
    r.Lamp(462, 70, (238, 196, 130), (255, 206, 130))
    if dawn:
        r.Beam([(204, 32), (296, 32), (420, 280), (150, 280)], (255, 226, 160), 0.22)
    else:
        r.Beam([(204, 32), (296, 32), (380, 280), (190, 280)], (150, 170, 236), 0.12)
    r.Save(name, 0.05)


def GertrudeRoom():
    r = Room((178, 116, 104), None, 2)
    r.Wallpaper("damask", (194, 136, 116), (220, 180, 140))
    r.d.rectangle((0, 132, W, WALL), fill=(116, 72, 66))
    for x in range(0, W, 22):
        r.Rect(x, 138, 20, 44, (128, 82, 72))
    r.Rect(0, 128, W, 6, (146, 94, 78))
    r.Boards((130, 86, 66), (120, 78, 62), (94, 58, 54))
    r.Window(38, 34, 66, 70, NIGHT)
    r.Curtain(20, 26, 20, 92, (222, 204, 178))
    r.Curtain(102, 26, 20, 92, (222, 204, 178))
    r.Rect(14, 22, 114, 5, (142, 92, 66))
    # A wall of cats
    for x, y, c in ((144, 34, (232, 176, 96)), (178, 26, (120, 116, 132)), (212, 38, (240, 232, 220)), (158, 72, (86, 72, 84)), (196, 76, (206, 134, 90))):
        r.Picture(x, y, 28, 30, (204, 162, 82), (150, 186, 176))
        r.Oval(x + 8, y + 13, 12, 11, c)
        r.Poly([(x + 8, y + 16), (x + 9, y + 9), (x + 13, y + 13)], c)
        r.Poly([(x + 19, y + 16), (x + 18, y + 9), (x + 14, y + 13)], c)
        r.d.point((x + 12, y + 17), fill=INK)
        r.d.point((x + 16, y + 17), fill=INK)
    # China cabinet
    r.Rect(256, 48, 78, 140, (120, 70, 56))
    r.Rect(262, 56, 66, 70, (78, 52, 62))
    for y in (78, 100, 122):
        r.Rect(262, y, 66, 3, (146, 92, 68), None, False)
        for x in range(268, 322, 14):
            r.Oval(x, y - 13, 11, 13, (222, 230, 244) if (x + y) % 4 else (150, 186, 226))
    r.Rect(262, 134, 31, 46, (136, 82, 62))
    r.Rect(297, 134, 31, 46, (136, 82, 62))
    # Armchair, crocheted blanket
    r.Rect(352, 116, 56, 66, (92, 128, 120))
    r.Rect(344, 144, 14, 42, (106, 146, 134))
    r.Rect(402, 144, 14, 42, (106, 146, 134))
    r.Rect(358, 156, 44, 18, (120, 162, 146))
    for i, c in enumerate(((236, 118, 108), (250, 210, 120), (244, 240, 228))):
        r.d.rectangle((362, 114 + i * 8, 398, 121 + i * 8), fill=c)
    r.Rug(120, 196, 260, 30, (150, 60, 72), (236, 188, 116))
    r.Lamp(446, 74, (250, 206, 140), (255, 214, 130))
    r.Save("gertrude", 0.08)


def KevinRoom():
    r = Room((46, 38, 74), None, 5)
    r.Wallpaper("brick", (52, 43, 82), (62, 50, 94))
    r.Boards((50, 44, 72), (45, 39, 66), (34, 29, 54))
    for y, c in ((8, (80, 236, 176)), (12, (62, 160, 150))):
        r.d.rectangle((0, y, W, y + 1), fill=c)
    r.Window(212, 40, 76, 62, NIGHT, frame=(76, 68, 104))
    # Posters
    r.Rect(64, 34, 48, 64, (240, 96, 88))
    r.Oval(74, 46, 28, 28, (40, 30, 56))
    r.Oval(84, 56, 8, 8, (250, 220, 110))
    r.d.rectangle((72, 82, 103, 84), fill=(250, 220, 210))
    r.d.rectangle((78, 88, 97, 89), fill=(250, 220, 210))
    r.Rect(126, 48, 44, 56, (70, 200, 190))
    for i in range(6):
        h = (12, 26, 34, 20, 30, 14)[i]
        r.d.rectangle((132 + i * 6, 92 - h, 135 + i * 6, 92), fill=(34, 28, 56))
    r.Rect(330, 34, 58, 46, (160, 92, 210))
    r.Poly([(359, 40), (380, 72), (338, 72)], (250, 200, 90))
    # Speaker stacks at both ends (the cones are drawn by the game, so they can thump)
    for x in (8, 432):
        r.Rect(x, 62, 60, 62, (34, 30, 50))
        r.Rect(x, 124, 60, 64, (34, 30, 50))
    # Decks
    r.Rect(150, 134, 200, 10, (92, 82, 128))
    r.Rect(158, 144, 184, 44, (58, 50, 88))
    for x in (166, 292):
        r.Rect(x, 124, 42, 11, (104, 98, 132))
        r.Oval(x + 6, 122, 30, 8, (30, 26, 42))
    r.Rect(214, 118, 72, 17, (44, 38, 64))
    for i in range(8):
        r.d.rectangle((219 + i * 8, 122, 222 + i * 8, 125), fill=((80, 236, 176), (240, 96, 88), (250, 200, 90))[i % 3])
        r.d.line((220 + i * 8, 127, 220 + i * 8, 132), fill=(150, 146, 180))
    for i in range(5):
        r.d.rectangle((172 + i * 34, 152, 196 + i * 34, 178), fill=Mix((58, 50, 88), INK, 0.35))
    # Energy drinks
    for x in (92, 100, 372, 384, 391):
        r.Rect(x, 176, 7, 12, ((80, 236, 176), (250, 200, 90), (240, 96, 88))[x % 3])
    r.Glow(60, 60, 130, (240, 80, 150), 0.34)
    r.Glow(440, 60, 130, (70, 220, 200), 0.34)
    r.Save("kevin", 0.0)


def BillRoom():
    r = Room((160, 152, 142), None, 9)
    r.Wallpaper("plaster", (150, 141, 132), (172, 164, 152))
    r.Boards((134, 112, 88), (126, 104, 82), (100, 80, 68))
    # Half painted
    r.Poly([(0, 0), (130, 0), (118, 40), (124, 96), (104, 130), (0, 128)], (116, 154, 152), None)
    r.Rect(20, 40, 62, 66, (92, 78, 74))     # A hole through to next door
    r.Poly([(20, 40), (34, 34), (52, 42), (70, 33), (84, 44), (88, 66), (80, 86), (86, 106), (60, 112), (40, 104), (22, 110), (14, 84), (22, 62)], (62, 48, 62))
    for y in range(46, 104, 10):
        r.Line([(24, y), (78, y)], (104, 74, 66), 3)
    r.Window(150, 40, 60, 66, NIGHT, frame=(226, 220, 206))
    # THE shelf. Not straight.
    r.Poly([(250, 82), (352, 66), (353, 72), (251, 88)], (190, 136, 84))
    r.Poly([(266, 86), (274, 85), (268, 100)], (120, 120, 134))
    r.Poly([(326, 76), (334, 75), (334, 90)], (120, 120, 134))
    r.Rect(330, 54, 9, 14, (206, 86, 72))
    r.Line([(236, 60), (362, 40)], (232, 86, 76))         # Pencil line, also not straight
    for x, y in ((240, 100), (262, 112), (300, 104), (344, 100), (356, 116), (284, 58)):
        r.Oval(x, y, 5, 5, (70, 58, 66))                  # Earlier attempts
        r.Line([(x + 3, y + 5), (x + 6, y + 10)], (112, 100, 98))
    # Ladder
    for dx in (0, 26):
        r.Line([(404 + dx // 2, 40), (392 + dx * 1.4, 188)], (226, 184, 96), 4)
    for i in range(7):
        y = 58 + i * 19
        r.Line([(402 - i * 1.4, y), (420 + i * 2.6, y)], (206, 160, 80), 3)
    # Paint, planks and a workbench
    for x, c in ((96, (116, 154, 152)), (114, (232, 220, 190))):
        r.Rect(x, 170, 16, 18, (170, 176, 190))
        r.d.rectangle((x + 1, 171, x + 14, 175), fill=c)
    r.Rect(216, 144, 132, 8, (194, 144, 92))
    for x in (226, 328):
        r.Rect(x, 152, 9, 36, (164, 116, 74))
    r.Rect(232, 132, 26, 12, (206, 70, 62))
    r.Rect(290, 138, 40, 6, (222, 180, 120))
    for i in range(4):
        r.Poly([(448 + i * 9, 80), (454 + i * 9, 80), (448 + i * 8, 188), (440 + i * 8, 188)], (Mix((206, 156, 100), (150, 104, 70), i / 4)))
    r.Line([(280, 0), (280, 14)], INK, 2)
    r.Oval(274, 13, 13, 14, (255, 244, 190))
    r.Glow(280, 20, 170, (255, 236, 180), 0.4)
    r.Save("bill", 0.12)


def VibratoRoom():
    r = Room((104, 40, 68), None, 7)
    r.Wallpaper("damask", (122, 50, 78), (150, 70, 90))
    r.Boards((108, 62, 72), (98, 54, 66), (74, 38, 54))
    r.d.rectangle((0, 0, W, 10), fill=(214, 166, 78))
    r.d.line((0, 11, W, 11), fill=INK)
    # Swagged stage curtains
    for x, w in ((0, 74), (426, 74)):
        r.Curtain(x, 11, w, 176, (170, 34, 56))
        r.Rect(x, 118, w, 6, (232, 188, 92))
    for i in range(4):
        x = 74 + i * 88
        r.d.pieslice((x, -22, x + 88, 44), 0, 180, fill=(188, 42, 64), outline=INK)
        r.d.arc((x, -24, x + 88, 40), 0, 180, fill=(236, 192, 96), width=3)
    # Portraits of herself
    for x, w in ((96, 52), (352, 52)):
        r.Picture(x, 56, w, 62, (222, 176, 84), (70, 92, 110))
        cx = x + w // 2
        r.Oval(cx - 9, 68, 18, 20, (250, 212, 188))
        r.Poly([(cx - 18, 112), (cx - 8, 90), (cx + 8, 90), (cx + 18, 112)], (206, 50, 80))
        r.Line([(cx - 9, 70), (cx - 15, 60)], (250, 244, 224), 3)
        r.Line([(cx + 9, 70), (cx + 15, 60)], (250, 244, 224), 3)
        r.Oval(cx - 3, 80, 6, 6, (110, 30, 46))
    r.Window(214, 46, 72, 74, NIGHT, frame=(214, 166, 78))
    # Grand piano
    r.Poly([(196, 128), (320, 122), (332, 140), (332, 158), (190, 158)], (44, 30, 46))
    r.Poly([(206, 126), (312, 96), (322, 121)], (58, 40, 60))
    r.Rect(186, 146, 52, 6, (248, 244, 232))
    for x in range(190, 236, 5):
        r.d.rectangle((x, 146, x + 1, 149), fill=INK)
    for x in (202, 318):
        r.Rect(x, 158, 6, 30, (44, 30, 46))
    # Candelabra and roses from herself
    r.Rect(300, 104, 3, 18, (232, 188, 92))
    r.Oval(299, 97, 5, 8, (255, 232, 150), None)
    r.Rect(120, 160, 18, 28, (120, 150, 190))
    for x, y in ((114, 144), (124, 138), (134, 143), (120, 152), (132, 153)):
        r.Oval(x, y, 11, 11, (236, 82, 100))
    r.Rug(110, 196, 280, 32, (196, 150, 82), (120, 40, 60))
    r.Glow(250, 40, 190, (255, 200, 130), 0.34)
    r.Save("vibrato", 0.06)


def Corridor():
    r = Room((112, 126, 118), None, 3)
    r.d.rectangle((0, 104, W, WALL), fill=(78, 92, 94))
    r.d.rectangle((0, 100, W, 104), fill=(60, 70, 78))
    r.Boards((104, 92, 96), (96, 84, 90), (76, 66, 78))
    for x in (40, 390):
        r.Rect(x, 52, 64, 136, (96, 66, 66))
        r.Rect(x + 6, 60, 52, 50, (110, 78, 74))
        r.Rect(x + 6, 118, 52, 62, (110, 78, 74))
    r.Rect(196, 36, 108, 152, (62, 46, 60))
    r.Rect(204, 44, 92, 144, (164, 74, 70))
    r.Rect(212, 54, 76, 50, (180, 88, 80))
    r.Rect(212, 114, 76, 66, (180, 88, 80))
    r.Oval(282, 108, 8, 8, (240, 200, 96))
    r.Rect(150, 88, 14, 22, (206, 206, 214))
    r.Oval(154, 95, 6, 6, (232, 92, 80))
    r.Rect(336, 60, 34, 40, (230, 214, 160))
    for y in (68, 74, 80, 86):
        r.Line([(341, y), (364, y)], (140, 116, 100))
    r.Rect(226, 0, 48, 8, (250, 244, 214))
    r.Glow(250, 6, 190, (255, 240, 190), 0.36)
    r.Rug(176, 190, 148, 14, (96, 82, 70), (140, 122, 98))
    r.Save("corridor", 0.05)


def Tower(name, dawn=False):
    """The whole building, cut away. Also used as the title screen."""
    top, bottom = ((18, 20, 54), (70, 58, 120)) if not dawn else ((246, 138, 110), (255, 226, 158))
    r = Room(top, None, 12)
    for y in range(H):
        t = math.floor(y / H * 14) / 14
        r.Line([(0, y), (W, y)], Mix(top, bottom, t))
    if not dawn:
        for _ in range(120):
            r.d.point((r.random.randrange(W), r.random.randrange(190)), fill=r.random.choice(((236, 236, 255), (150, 150, 206), (200, 196, 236))))
        r.Oval(38, 24, 42, 42, (250, 244, 212), None)
        r.Oval(28, 18, 40, 40, Mix(top, bottom, 1 / 14), None)
    else:
        r.Oval(56, 120, 72, 72, (255, 246, 196), None)
    for layer, tone in ((0, 0.35), (1, 0.62)):
        x = -10
        while x < W:
            bw = r.random.randrange(20, 46)
            bh = r.random.randrange(40, 110) - layer * 24
            c = Mix(bottom if not dawn else (230, 130, 120), INK, tone)
            r.d.rectangle((x, H - bh - 20, x + bw, H), fill=c)
            for wy in range(H - bh - 14, H - 22, 8):
                for wx in range(x + 4, x + bw - 4, 7):
                    if not dawn and r.random.random() < 0.22:
                        r.d.rectangle((wx, wy, wx + 2, wy + 3), fill=(236, 190, 110) if layer else (150, 120, 140))
            x += bw + r.random.randrange(0, 5)
    bx, bw = 270, 190
    brick = (132, 82, 88) if not dawn else (196, 116, 96)
    r.Rect(bx, 18, bw, H - 18, brick)
    for y in range(22, H, 6):
        for x in range(bx + 2 + (y // 6 % 2) * 7, bx + bw - 10, 14):
            if r.random.random() < 0.3:
                r.d.rectangle((x, y, x + 11, y + 3), fill=Mix(brick, INK, 0.12))
    r.Rect(bx - 6, 12, bw + 12, 9, Mix(brick, INK, 0.3))
    r.Rect(bx + 120, -4, 26, 17, Mix(brick, INK, 0.2))
    r.Line([(bx + 40, 12), (bx + 40, -4)], INK, 2)
    r.Line([(bx + 30, 2), (bx + 50, 2)], INK, 1)
    # Five storeys. Windows on the left column are drawn by the game (each neighbour's light).
    for floor in range(5):
        y = 34 + floor * 47
        r.d.rectangle((bx + 1, y + 37, bx + bw - 2, y + 40), fill=Mix(brick, INK, 0.28))
        for x in (bx + 112, bx + 150):
            r.Rect(x, y, 28, 28, (56, 52, 86) if not dawn else (250, 206, 140))
            r.Line([(x + 14, y), (x + 14, y + 27)], INK)
            r.Line([(x, y + 14), (x + 27, y + 14)], INK)
            r.Rect(x - 2, y + 28, 32, 4, Mix(brick, (255, 255, 255), 0.25))
    r.d.rectangle((0, H - 18, W, H), fill=Mix(bottom, INK, 0.8 if not dawn else 0.5))
    r.im.quantize(96, dither=0).save(OUT / f"{name}.png", optimize=True)
    print(name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    Bedroom("bedroom")
    Bedroom("bedroom_dawn", True)
    GertrudeRoom()
    KevinRoom()
    BillRoom()
    VibratoRoom()
    Corridor()
    Tower("tower")
    Tower("tower_dawn", True)
