"""Draws all of the game's art. Run from the repo root: python -m game.keeptime.tools.makeart

Everything that stands up is a stack of slices, drawn on top of each other to look 3D (see game/keeptime/datatypes/inkstack.py).
The models are built here out of voxels, and saved as a strip of slices from the bottom to the top.
"""
import math
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

from game.keeptime.constants import CELL, COLUMNS, GRID_LEFT, GRID_TOP, INK, PAPER, PAPER_DARK, ROWS
from game.keeptime.movements import MOVEMENTS

STACKS = "game/keeptime/art/stacks/"
CREAM = (250, 240, 216)
WHITE = (255, 255, 255)
WOOD = (150, 94, 58)
WOOD_DARK = (108, 64, 44)
BRASS = (236, 180, 70)
SILVER = (188, 196, 210)
BLACK = (44, 36, 52)
FACE = (84, 70, 98)       # The front of a rest, so that its shape shows up


class Model:
    """Voxels. x is right, y is towards the viewer and z is up. x and y are measured from the middle."""
    def __init__(self, size=28):
        self.size = size
        self.voxels = {}

    def Set(self, x, y, z, color):
        half = self.size / 2
        cell = (math.floor(x + half), math.floor(y + half), int(z))
        if 0 <= cell[0] < self.size and 0 <= cell[1] < self.size and cell[2] >= 0:
            if color is None:
                self.voxels.pop(cell, None)
            else:
                self.voxels[cell] = color

    def Fill(self, zRange, inside, color):
        """inside(x, y, z) says if a voxel is there. color is a colour, or a function giving one."""
        half = self.size // 2
        for z in range(*zRange):
            for i in range(-half, half):
                for j in range(-half, half):
                    x, y = i + 0.5, j + 0.5
                    if inside(x, y, z):
                        self.Set(x, y, z, color(x, y, z) if callable(color) else color)

    def Disc(self, zRange, radius, color, centre=(0, 0)):
        self.Fill(zRange, lambda x, y, z: math.hypot(x - centre[0], y - centre[1]) <= radius, color)

    def Box(self, zRange, xRange, yRange, color):
        self.Fill(zRange, lambda x, y, z: xRange[0] <= x <= xRange[1] and yRange[0] <= y <= yRange[1], color)

    def Ball(self, centre, radius, color):
        self.Fill((max(0, int(centre[2] - radius)), int(centre[2] + radius) + 1),
                  lambda x, y, z: math.dist((x, y, z + 0.5), centre) <= radius, color)

    def Glyph(self, rows, depth, color, bottom=0, back=None):
        """Stands a flat picture up. rows go from the top to the bottom, and # is solid."""
        back = -depth / 2 if back is None else back
        for i, row in enumerate(rows):
            for j, char in enumerate(row):
                if char != " ":
                    for d in range(depth):
                        self.Set(j - len(row) / 2 + 0.5, back + d + 0.5, bottom + len(rows) - 1 - i, color)

    def Eyes(self, z, spread, front, size=2, pupils=True, angry=True):
        """Two eyes on the side that faces the viewer."""
        for side in (-1, 1):
            for i in range(size + 1):
                for j in range(size + 1):
                    if angry and j == size and i == (0 if side == 1 else size):
                        continue
                    x = side * spread + (i - size / 2)
                    dark = pupils and j == 0 and i == (0 if side == 1 else size)
                    self.Set(x, front, z + j, BLACK if dark else WHITE)
                    self.Set(x, front - 1, z + j, BLACK if dark else WHITE)

    def Raise(self, amount):
        self.voxels = {(x, y, z + amount): color for (x, y, z), color in self.voxels.items()}

    def Save(self, name):
        height = max(z for x, y, z in self.voxels) + 1
        strip = pygame.Surface((self.size * height, self.size), pygame.SRCALPHA)
        for (x, y, z), color in self.voxels.items():
            sides = [(x - 1, y, z), (x + 1, y, z), (x, y - 1, z), (x, y + 1, z)]
            light = 1.0
            if (x, y, z + 1) not in self.voxels:
                light = 1.1
            elif any(side not in self.voxels for side in sides):
                light = 0.72 + 0.14 * z / height
            strip.set_at((z * self.size + x, y), tuple(min(255, int(c * light)) for c in color[:3]) + (255,))
        pygame.image.save(strip, f"{STACKS}{name}.png")


# ---------------------------------------- Instruments

def Plinth(model, level):
    """Better instruments stand on taller plinths."""
    if level == 1:
        model.Raise(1)
        model.Disc((0, 1), 12, WOOD)
    elif level == 2:
        model.Raise(5)
        model.Disc((0, 4), 11.5, (150, 158, 176))
        model.Disc((4, 5), 13, (222, 228, 238))
    else:
        model.Raise(9)
        model.Disc((0, 2), 13.5, (206, 140, 44))
        model.Disc((2, 7), 11.5, BRASS)
        model.Disc((7, 9), 13.5, (255, 214, 108))


def Harp(level):
    model = Model()
    blue, dark = (72, 138, 232), (44, 92, 176)
    model.Box((0, 3), (-9, 9), (-4, 4), dark)
    for z in range(3, 24):
        t = (z - 3) / 20
        left = -8 + 1.5 * math.sin(t * math.pi)
        model.Box((z, z + 1), (left - 1.5, left + 1.5), (-2.5, 2.5), blue)      # Pillar
        right = 8 - 12 * t * t * 0.9
        model.Box((z, z + 1), (right - 2, right + 1.5), (-2.5, 2.5), blue)      # Soundboard
        for i, x in enumerate((-4, -1, 2, 5)):
            if left + 2 < x < right - 1:
                model.Box((z, z + 1), (x, x + 1), (-0.5, 0.5), CREAM)
    model.Box((22, 25), (-10, 0), (-3, 3), blue)
    model.Ball((-9, 0, 25), 3.2, BRASS)
    Plinth(model, level)
    return model


def Drum(level):
    model = Model()
    red, rim = (226, 72, 66), CREAM
    def Shell(x, y, z):
        angle = (math.atan2(y, x) / math.tau * 8) % 1
        return BRASS if abs(abs(angle - 0.5) * 2 - (z - 2) / 9) < 0.17 else red
    model.Disc((0, 13), 10, Shell)
    model.Disc((0, 2), 11, rim)
    model.Disc((11, 13), 11, rim)
    model.Disc((13, 14), 9.5, WHITE)
    model.Disc((13, 14), 3.5, (236, 214, 180))
    for side in (-1, 1):                                                        # Sticks
        for i in range(14):
            model.Box((14 + i // 3, 15 + i // 3), (side * 3 + side * i * 0.55 - 1, side * 3 + side * i * 0.55 + 0.6),
                      (-5 + i * 0.7, -3.4 + i * 0.7), WOOD)
        model.Ball((side * 3, -4, 15), 1.8, CREAM)
    Plinth(model, level)
    return model


def Bell(level):
    model = Model()
    gold, light = (242, 184, 52), (255, 222, 120)
    for z in range(0, 18):
        t = z / 17
        radius = 11 if z < 2 else 5.4 + 4.8 * (1 - t) ** 2.2 if z < 15 else 5.4 - (z - 14) * 1.2
        model.Disc((z, z + 1), radius, light if z in (3, 4, 12) else gold)
    model.Fill((18, 24), lambda x, y, z: abs(y) < 1.6 and 1.6 <= math.hypot(x, z - 20.5) <= 3.6, WOOD_DARK)
    model.Box((17, 19), (-1.5, 1.5), (-1.5, 1.5), WOOD_DARK)
    Plinth(model, level)
    return model


def Horn(level):
    model = Model()
    green, dark, inner = (66, 176, 108), (38, 110, 74), (24, 66, 50)
    model.Box((0, 6), (-9, 9), (-8, 8), WOOD)
    model.Box((5, 7), (-10, 10), (-9, 9), WOOD_DARK)
    model.Disc((7, 8), 7, BLACK)
    model.Disc((7, 8), 2, BRASS)
    for i in range(12):                                                         # The neck, curving up
        t = i / 11
        model.Ball((-7 + 3 * t, -3 + 2 * t, 8 + 9 * t), 1.6, BRASS)
    for i in range(30):                                                         # The horn, opening to the front
        t = i / 29
        centre = (-4 + 5 * t, -1 + 9 * t, 16 + 5 * t)
        radius = 1.6 + 8.2 * t ** 1.8
        for a in range(90):
            angle = a / 90 * math.tau
            petal = 1 + 0.09 * math.cos(angle * 6) * t
            for inset, color in ((0, green if int(a / 7.5) % 2 else (92, 206, 134)), (1, dark if t < .8 else inner)):
                r = max(0, radius * petal - inset)
                model.Set(centre[0] + r * math.cos(angle), centre[1] - inset, centre[2] + r * math.sin(angle), color)
    Plinth(model, level)
    return model


def Fork(level):
    model = Model()
    purple, light = (156, 92, 214), (202, 150, 248)
    model.Box((0, 7), (-9, 9), (-6, 6), (104, 62, 150))
    model.Box((6, 8), (-10, 10), (-7, 7), purple)
    model.Box((2, 5), (-3, 3), (5, 6), BLACK)                                    # Sound hole
    model.Disc((8, 12), 2, SILVER)
    model.Fill((12, 18), lambda x, y, z: abs(y) < 2.2 and 4 <= math.hypot(x, z - 17.5) <= 7.4 and z < 18, light)
    for side in (-1, 1):
        model.Box((17, 30), (side * 5.7 - 1.9, side * 5.7 + 1.9), (-2, 2), light)
        model.Box((29, 30), (side * 5.7 - 1.9, side * 5.7 + 1.9), (-2, 2), WHITE)
    Plinth(model, level)
    return model


# ---------------------------------------- Rests

QUARTER = ["  ##      ",
           "  ####    ",
           "   ####   ",
           "    ####  ",
           "    ##### ",
           "   ###### ",
           "  ######  ",
           " ######   ",
           " #####    ",
           "  #####   ",
           "   #####  ",
           "    ##### ",
           "  ####### ",
           " ######## ",
           "####  ### ",
           "###    #  ",
           "###       ",
           " ###      ",
           "  ###     "]

EIGHTH = [" ####      ##",
          "######    ###",
          "######   ### ",
          "############ ",
          " ##########  ",
          "       ####  ",
          "       ###   ",
          "      ####   ",
          "      ###    ",
          "     ####    ",
          "     ###     ",
          "    ####     ",
          "    ###      "]


def Stretch(rows, width, height):
    """Resizes a flat picture."""
    return ["".join(rows[int(j / height * len(rows))][int(i / width * len(rows[0]))] for i in range(width))
            for j in range(height)]


def Eighth():
    model = Model(32)
    model.Glyph(Stretch(EIGHTH, 19, 19), 5, BLACK, back=-3)
    model.Glyph(Stretch(EIGHTH, 19, 19), 1, FACE, back=2)
    model.Ball((-5, 0, 14), 6, BLACK)
    model.Eyes(12, 2.6, 5.5, 2, angry=False)
    model.Eyes(12, 2.6, 4.5, 2, angry=False)
    return model


def Quarter():
    model = Model(34)
    glyph = Stretch(QUARTER, 18, 27)
    model.Glyph(glyph, 5, BLACK, back=-3)
    model.Glyph(glyph, 1, FACE, back=2)
    model.Eyes(16, 3.5, 2.5, 3)
    return model


def Half():
    model = Model()
    model.Disc((0, 6), 7, BLACK)
    model.Disc((6, 8), 12, BLACK)                                                # The brim is the staff line
    model.Disc((8, 19), 7.6, BLACK)
    model.Disc((9, 11), 8, (120, 104, 128))
    for side in (-1, 1):
        model.Box((2, 5), (side * 3 - 1, side * 3 + 1.4), (4.5, 7), WHITE)
        model.Box((2, 3), (side * 3 - .4, side * 3 + .6), (4.5, 7), BLACK)
    return model


def Whole():
    model = Model(36)
    model.Box((0, 17), (-13, 13), (-9, 9), BLACK)
    model.Box((17, 20), (-17, 17), (-11, 11), BLACK)                              # Hangs from the line
    model.Box((18, 20), (-17, 17), (-11, 11), (72, 60, 82))
    model.Eyes(8, 5.5, 8.5, 4)
    for x in range(-7, 8):
        model.Set(x + .5, 8.5, 3 + (1 if x % 3 == 0 else 0), WHITE)
    return model


def Shield():
    """Circles a syncopated rest while the beat protects it."""
    model = Model(38)
    for z in (8, 9):
        model.Fill((z, z + 1), lambda x, y, z: 15 <= math.hypot(x, y) <= 18.4 and
                   (math.atan2(y, x) / math.tau * 8) % 1 < 0.62, (250, 250, 255))
    return model


def Syncopated():
    model = Quarter()
    for cell, color in list(model.voxels.items()):
        if color in (BLACK, FACE) and (cell[0] + cell[2]) % 6 < 2:
            model.voxels[cell] = (112, 88, 160)
    model.Ball((12, 0, 9), 3.2, (112, 88, 160))                                    # A dotted rest
    return model


def Tacet():
    """A brass player's mute."""
    model = Model()
    for z in range(0, 17):
        model.Disc((z, z + 1), 11 - z * 0.42, BLACK if z % 6 else (120, 104, 128))
    model.Disc((17, 22), 3.4, (164, 122, 92))
    for side in (-1, 1):                                                         # Crosses for eyes
        for i in range(-2, 3):
            for x in (side * 4 + i, side * 4 - i):
                model.Box((10 + i, 11 + i), (x - .6, x + .6), (4.5, 8), WHITE)
    return model


def Fermata():
    model = Model(48)
    model.Fill((4, 34), lambda x, y, z: abs(y) < 5 and 15.5 <= math.hypot(x, (z - 6) * 0.95) <= 22 - abs(x) * 0.08 and z >= 6
               or abs(y) < 5 and z < 6 and 16 <= abs(x) <= 20, BLACK)
    model.Ball((0, 0, 11), 10, WHITE)
    for z in range(0, 24):                                                       # The iris is the dot
        for i in range(-10, 11):
            distance = math.hypot(i, z - 11)
            if distance < 6:
                for j in range(0, 12):
                    if math.dist((i, j, z), (0, 0, 11)) >= 8:
                        color = BLACK if distance < 3.2 else (200, 60, 70)
                        model.Set(i, j, z, color)
    return model


def Pause():
    """The two slashes of a caesura, and nothing behind the eyes."""
    model = Model(60)
    model.Disc((0, 4), 27, (26, 20, 32))
    model.Disc((4, 6), 23, (36, 28, 44))
    for offset in (-10, 9):
        for z in range(6, 52):
            x = offset + (z - 28) * 0.34
            model.Box((z, z + 1), (x - 5.5, x + 5.5), (-6, 6), (26, 20, 32) if (z // 4) % 5 else (58, 46, 70))
    for side in (-1, 1):
        model.Box((30, 37), (side * 9 - 3, side * 9 + 3), (4, 6), WHITE)
        model.Box((30, 33), (side * 9 - side * 2 - 1.5, side * 9 - side * 2 + 1.5), (4, 6), (220, 60, 70))
    return model


# ---------------------------------------- The keep and the things on the desk

def Keep():
    model = Model(52)
    stone, light, dark = (214, 196, 168), (240, 226, 200), (168, 146, 128)
    def Bricks(x, y, z):
        angle = math.atan2(y, x) / math.tau * 18 + (0.5 if (z // 5) % 2 else 0)
        return dark if z % 5 == 0 or angle % 1 < 0.1 else stone
    model.Disc((0, 3), 22, dark)
    model.Disc((3, 34), 17, Bricks)
    model.Disc((34, 40), 20, light)
    model.Fill((40, 45), lambda x, y, z: 15.5 <= math.hypot(x, y) <= 20 and (math.atan2(y, x) / math.tau * 8) % 1 < .55,
               light)
    for i in range(4):                                                           # Windows and a door
        a = i * math.pi / 2
        for z in range(20, 29):
            for w in range(-2 if z < 27 else -1, 3 if z < 27 else 2):
                for d in (16, 17):
                    model.Set(d * math.cos(a) - w * math.sin(a), d * math.sin(a) + w * math.cos(a), z, (255, 206, 96))
    model.Fill((3, 16), lambda x, y, z: y > 13 and abs(x) < 5 - max(0, z - 12) and 15 < math.hypot(x, y) < 18, WOOD_DARK)
    for z in range(40, 64):                                                      # A cone roof in the middle
        model.Disc((z, z + 1), max(0.8, 12 - (z - 40) * 0.5), (206, 64, 66) if (z // 4) % 2 else (232, 92, 82))
    model.Disc((64, 78), 1, WOOD_DARK)
    for x in range(0, 15):                                                       # The flag
        for z in range(68, 78):
            if z - 68 >= x * 0.25 and 78 - z > x * 0.25:
                model.Set(x + 1, 1.6 * math.sin(x * 0.55), z, BRASS)
    return model


def Metronome(lean):
    model = Model(34)
    for z in range(0, 34):
        half = 12 - z * 0.23
        model.Box((z, z + 1), (-half, half), (-half * 0.8, half * 0.8), WOOD if z > 3 else WOOD_DARK)
        if 5 < z < 31:
            model.Box((z, z + 1), (-half + 3, half - 3), (half * 0.8 - 2, half), (246, 226, 180))
    for z in range(6, 36):
        x = lean * (z - 6) * 0.30
        model.Box((z, z + 1), (x - 1, x + 1), (8, 10), BLACK)
        if 21 <= z <= 25:
            model.Box((z, z + 1), (x - 3, x + 3), (7.5, 11), BRASS)
    return model


def Inkwell():
    model = Model(32)
    glass = (64, 74, 128)
    model.Box((0, 11), (-10, 10), (-10, 10), lambda x, y, z: (96, 110, 178) if abs(x) > 8.4 and abs(y) > 8.4 else glass)
    model.Disc((11, 14), 6, (96, 110, 178))
    model.Disc((14, 16), 7.4, BRASS)
    model.Disc((15, 16), 5, BLACK)
    for z in range(15, 50):                                                       # The quill
        t = (z - 15) / 35
        x = 2 + t * 9
        width = 0 if t < 0.3 else 4.5 * math.sin((t - 0.3) / 0.7 * math.pi) ** 0.7
        model.Box((z, z + 1), (x - width, x + width), (-1, 0.5), CREAM if (z % 5) else (222, 206, 190))
        model.Box((z, z + 1), (x - .6, x + .6), (-1, 1), (190, 150, 110))
    return model


def Candle():
    model = Model(32)
    model.Disc((0, 2), 14, BRASS)
    model.Disc((2, 3), 14, lambda x, y, z: (200, 140, 50) if math.hypot(x, y) < 12 else BRASS)
    model.Disc((2, 24), 5.5, lambda x, y, z: CREAM if (x * 3 + z) % 9 > 1 else (230, 210, 180))
    model.Box((24, 26), (-.6, .6), (-.6, .6), BLACK)
    for z in range(26, 35):
        t = (z - 26) / 9
        model.Disc((z, z + 1), 2.8 * math.sin((t * 0.85 + 0.12) * math.pi), (255, 236, 150) if t < 0.5 else (255, 168, 60))
    return model


def Books():
    model = Model(48)
    z = 0
    for color, w, d, h, shift in (((168, 58, 62), 21, 15, 7, 0), ((52, 96, 122), 18, 13, 6, 2), ((92, 122, 74), 16, 12, 8, -1)):
        model.Box((z, z + h), (-w + shift, w + shift), (-d, d), CREAM)
        model.Box((z, z + 1), (-w + shift, w + shift), (-d, d + 1), color)
        model.Box((z + h - 1, z + h), (-w + shift, w + shift), (-d, d + 1), color)
        model.Box((z, z + h), (-w + shift, -w + shift + 2), (-d, d + 1), color)
        z += h
    return model


# ---------------------------------------- Flat art, drawn at half size and doubled to match the stacks

def Desk(chance):
    page = pygame.Surface((640, 360))
    for y in range(360):
        plank = y // 45
        base = (104 + plank * 7 % 11, 66 + plank * 5 % 9, 50)
        for x in range(640):
            grain = math.sin(y * 0.9 + math.sin(x * 0.012 + plank * 2) * 5 + plank * 7) * 5
            shade = grain + (-20 if y % 45 == 0 else 0) + chance.randint(-2, 2)
            shade -= 34 * (math.hypot((x - 320) / 360, (y - 180) / 210) ** 2)
            page.set_at((x, y), tuple(max(0, min(255, int(c + shade))) for c in base))
    return page


def Noise(chance, width, height, cell):
    """Smooth blotches, from -1 to 1."""
    grid = [[chance.uniform(-1, 1) for _ in range(width // cell + 2)] for _ in range(height // cell + 2)]
    def At(x, y):
        i, j = x // cell, y // cell
        u, v = (x % cell) / cell, (y % cell) / cell
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        top = grid[j][i] * (1 - u) + grid[j][i + 1] * u
        bottom = grid[j + 1][i] * (1 - u) + grid[j + 1][i + 1] * u
        return top * (1 - v) + bottom * v
    return At


def Page(movement, seed):
    """The desk with a sheet of music on it. Music has been rubbed out where the rests walk."""
    chance = random.Random(seed)
    page = Desk(chance)
    left, top, width, height = GRID_LEFT // 2, GRID_TOP // 2, COLUMNS * CELL // 2, ROWS * CELL // 2
    sheet = pygame.Rect(left - 60, top - 38, width + 120, height + 56)
    shadow = pygame.Surface(sheet.size, pygame.SRCALPHA)
    shadow.fill((20, 8, 10, 90))
    page.blit(shadow, (sheet.x + 5, sheet.y + 5))
    blotches, fine = Noise(chance, 640, 360, 46), Noise(chance, 640, 360, 7)

    def Paper(x, y, extra=0.0):
        edge = min(x - sheet.left, sheet.right - 1 - x, y - sheet.top, sheet.bottom - 1 - y)
        shade = blotches(x, y) * 5 + fine(x, y) * 2.5 + extra - max(0, 9 - edge) * 3
        return tuple(max(0, min(255, int(c + shade * k))) for c, k in zip(PAPER, (0.8, 1, 1.4)))

    for y in range(sheet.top, sheet.bottom):
        for x in range(sheet.left, sheet.right):
            page.set_at((x, y), Paper(x, y))

    cell = CELL // 2
    for column in range(1, COLUMNS, 2):                                          # The off beats are shaded
        shade = pygame.Surface((cell, height + 8), pygame.SRCALPHA)
        shade.fill((176, 140, 150, 34))
        page.blit(shade, (left + column * cell, top - 4))

    ink = (112, 92, 100)
    for row in range(0, ROWS, 2):
        y = top + row * cell + cell // 2
        for x in range(left - 48, left + width + 48):
            if chance.random() > 0.015:
                page.set_at((x, y), ink)
    for column in range(0, COLUMNS + 1, 4):
        x = left + column * cell
        for y in range(top + cell // 2, top + height - cell // 2 + 1):
            if chance.random() > 0.02:
                page.set_at((x, y), ink if column % 16 == 0 else (164, 142, 142))

    if movement:                                                                 # Rub out the path
        wobble = Noise(chance, 640, 360, 9)
        cells = movement.pathCells
        for y in range(max(0, top - 10), min(359, top + height + 10)):
            for x in range(sheet.left, sheet.right):
                distance = 99
                column, row = (x - left) // cell, (y - top) // cell
                for i in range(column - 1, column + 2):
                    for j in range(row - 1, row + 2):
                        if (i, j) in cells or i < -1 and (-1, j) in cells or i > COLUMNS and (COLUMNS, j) in cells:
                            dx = max(left + i * cell - x, 0, x - left - (i + 1) * cell + 1)
                            dy = max(top + j * cell - y, 0, y - top - (j + 1) * cell + 1)
                            distance = min(distance, math.hypot(dx, dy))
                rough = distance + wobble(x, y) * 3
                if distance == 0 or rough < 0.5:
                    smear = 8 * math.sin((x + y) * 0.35 + wobble(x, y) * 5)
                    page.set_at((x, y), Paper(x, y, 15 + smear * 0.5))
                    if chance.random() < 0.012:
                        page.set_at((x, y), (190, 170, 160))
                elif distance > 0 and rough < 2:
                    page.set_at((x, y), (196, 172, 156))
        for path in movement.paths:                                              # Little arrows along it
            for (x1, y1), (x2, y2) in zip(path[2:-2:3], path[3:-1:3]):
                x, y = left + x1 * cell + cell // 2, top + y1 * cell + cell // 2
                dx, dy = x2 - x1, y2 - y1
                for i in range(-3, 4):
                    page.set_at((x + dx * (3 - abs(i)) - dy * i, y + dy * (3 - abs(i)) + dx * i), (188, 160, 148))
    return pygame.transform.scale(page, (1280, 720))


def Splat(seed):
    """A white blot, tinted in the game."""
    chance = random.Random(seed)
    image = pygame.Surface((48, 48), pygame.SRCALPHA)
    pygame.draw.circle(image, WHITE, (24, 24), 8)
    for _ in range(11):
        angle, reach = chance.uniform(0, math.tau), chance.uniform(6, 21)
        size = max(1, 7 - reach * 0.28 + chance.uniform(-1, 1))
        x, y = 24 + math.cos(angle) * reach, 24 + math.sin(angle) * reach
        pygame.draw.circle(image, WHITE, (x, y), size)
        if reach < 14:
            pygame.draw.line(image, WHITE, (24, 24), (x, y), 3)
    return pygame.transform.scale(image, (96, 96))


def Icon():
    image = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.rect(image, PAPER, (1, 1, 30, 30), border_radius=6)
    for y in (8, 13, 18, 23):
        pygame.draw.line(image, PAPER_DARK, (3, y), (28, y))
    pygame.draw.ellipse(image, (62, 124, 214), (7, 19, 10, 8))
    pygame.draw.rect(image, INK, (15, 5, 2, 18))
    pygame.draw.polygon(image, (220, 70, 66), [(17, 5), (25, 9), (17, 13)])
    return image


def Main():
    pygame.init()
    os.makedirs(STACKS, exist_ok=True)
    for name, build in (("harp", Harp), ("drum", Drum), ("bell", Bell), ("horn", Horn), ("fork", Fork)):
        for level in (1, 2, 3):
            build(level).Save(f"{name}{level}")
    for name, build in (("eighth", Eighth), ("quarter", Quarter), ("half", Half), ("whole", Whole), ("shield", Shield),
                        ("syncopated", Syncopated), ("tacet", Tacet), ("fermata", Fermata), ("pause", Pause),
                        ("keep", Keep), ("inkwell", Inkwell), ("candle", Candle), ("books", Books)):
        build().Save(name)
    for i, lean in enumerate((-1, -0.5, 0, 0.5, 1)):
        Metronome(lean).Save(f"metronome{i}")
    for i, movement in enumerate([None] + MOVEMENTS):
        pygame.image.save(Page(movement, 40 + i), f"game/keeptime/art/page{i}.png")
    for i in range(4):
        pygame.image.save(Splat(i + 3), f"game/keeptime/art/splat{i}.png")
    pygame.image.save(Icon(), "game/keeptime/art/icon.png")


if __name__ == "__main__":
    Main()
