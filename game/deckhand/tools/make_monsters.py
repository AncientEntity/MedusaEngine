"""Draws the monsters: 4 idle frames and 1 attack frame each, facing left. They sit in the water, with the
waterline WATERLINE pixels from the top, so everything below it is seen through the surface."""
import math

from pixelkit import Canvas, INK, Sheet

W, H, WATERLINE = 128, 112, 84


def Teeth(c, x0, x1, y, size, up=False, step=5, color="cream", slope=0):
    x = x0
    while x < x1:
        yy = y + (x - x0) * slope
        c.Flat(c.Poly((x, yy), (x + step - 1, yy), (x + step / 2, yy + (-size if up else size))), color)
        x += step


def Gull(c, s, o):
    c.Paint(c.Curve([(88, 74), (104, 72 - s), (114, 64 - s * 2)], 6, 2), "white", 1)
    c.Paint(c.Ellipse(74, 72, 26, 17), "white", 3)
    lift = 26 if o else 0
    c.Paint(c.Poly((66, 66), (96, 60 - s * 2 - lift), (112, 70 - s * 2 - lift * 1.5), (92, 80 - lift * .4), (72, 80)), "grey", 2)
    c.Paint(c.Poly((96, 62 - s * 2 - lift), (114, 71 - s * 2 - lift * 1.5), (96, 76 - lift)), "slate", 1)
    c.Paint(c.Curve([(58, 66), (50, 50), (46 - o * 8, 38)], 13, 10), "white", 2)
    c.Paint(c.Ellipse(44 - o * 8, 32, 14, 12.5), "white", 2)
    x = -o * 8
    c.Paint(c.Poly((33 + x, 29), (12 + x, 33 - o * 5), (13 + x, 38 - o * 5), (34 + x, 37)), "gold", 1)
    if o:
        c.Paint(c.Poly((33 + x, 37), (15 + x, 46), (18 + x, 49), (36 + x, 41)), "gold", 1)
    c.Dot(15 + x, 35 - o * 5, "red", 1.4)
    c.Eye(41 + x, 29, 3, -1, "yellow", True)
    # captain's hat, stolen
    c.Paint(c.Poly((32 + x, 21), (58 + x, 21), (60 + x, 12), (44 + x, 7), (30 + x, 13)), "navy", 1)
    c.Paint(c.Rect(30 + x, 20, 30, 4), "ink", 0)
    c.Paint(c.Ellipse(43 + x, 15, 3, 3), "yellow", 1)


def Crab(c, s, o):
    for i in range(3):
        c.Paint(c.Curve([(86, 78 + i * 3), (106 + i * 3, 70 + i * 6 + s), (110 + i * 2, 92 + i * 4)], 3.2, 1.6), "red", 1)
        c.Paint(c.Curve([(42, 78 + i * 3), (24 - i * 3, 74 + i * 6 - s), (18 - i * 2, 94 + i * 4)], 3.2, 1.6), "red", 1)
    c.Paint(c.Ellipse(64, 74, 34, 20), "red", 3)
    c.Paint(c.Ellipse(64, 82, 26, 9), "peach", 1)
    for x, y in ((50, 62), (64, 58), (78, 63), (88, 70)):
        c.Paint(c.Ellipse(x, y, 3, 2.4), "coral", 1)
    # barnacles
    c.Paint(c.Ellipse(80, 58, 4, 3.4), "sand", 1); c.Dot(80, 57, INK); c.Paint(c.Ellipse(87, 61, 3, 2.6), "sand", 1); c.Dot(87, 60, INK)
    for x in (52, 66):
        c.Paint(c.Curve([(x + 2, 58), (x, 44 + s)], 2.2, 2), "red", 0)
        c.Eye(x, 41 + s, 4, -1.4, "cream", True)
    c.Flat(c.Curve([(48, 74), (58, 71), (68, 75)], 1, 1), INK)
    # claws
    for cx, cy, r, flip in ((22 - o * 6, 48 + s * 2 - o * 8, 15, 1), (108, 54 - s * 2, 11, -1)):
        c.Paint(c.Curve([(64 - flip * 26, 72), (64 - flip * 40, 72), (cx, cy + r * .6)], 4, 4), "red", 1)
        c.Paint(c.Ellipse(cx, cy, r, r * .82), "red", 3)
        gape = 7 if (o and flip > 0) else 3
        cut = c.Poly((cx - flip * r * .1, cy), (cx - flip * r * 1.3, cy - gape), (cx - flip * r * 1.3, cy + gape))
        c.Erase(cut)
        for i in range(2):
            c.Dot(cx - flip * (r * .45 + i * 4), cy - 4 - i, "cream")


def Jelly(c, s, o):
    for i in range(6):
        x = 38 + i * 10
        c.Paint(c.Curve([(x, 58), (x - 6 + s * 3, 76), (x + 8 - s * 3 * (1 if i % 2 else -1), 92), (x + s * 4 - o * 10, 108)], 2.4, 1), "violet" if i % 2 else "pink", 0)
    for i in range(3):
        c.Paint(c.Curve([(52 + i * 11, 58), (46 + i * 12 + s * 2, 72), (54 + i * 11, 88)], 4.5, 2), "pink", 1)
    sq = 2 * s + o * 4
    c.Paint(c.Ellipse(64, 48 + sq * .4, 36 + sq * .6, 32 - sq) & (c.Y < 62), "violet", 4)
    for i in range(7):
        c.Paint(c.Ellipse(33 + i * 10.4, 61, 5.4, 4.5), "pink", 1)
    for x, y, r in ((50, 30, 4), (66, 24, 5), (82, 32, 4), (90, 44, 3), (40, 42, 3)):
        c.Paint(c.Ellipse(x, y, r, r * .8), "pink", 1)
    c.Eye(48, 48, 4, -1.4, "cream", True); c.Eye(66, 48, 4, -1.4, "cream", True)
    if o:
        c.Flat(c.Ellipse(57, 57, 5, 3), INK)
    else:
        c.Flat(c.Curve([(51, 57), (57, 55), (63, 57)], .8, .8), INK)
    # little crown
    c.Paint(c.Poly((55, 17), (53, 6), (59, 11), (64, 4), (69, 11), (75, 6), (73, 17)), "yellow", 1)
    c.Dot(64, 13, "red", 1.2)


def Squid(c, s, o):
    c.Paint(c.Poly((52, 30), (36, 12), (56, 10)), "plum", 2)
    c.Paint(c.Poly((84, 30), (100, 12), (80, 10)), "plum", 2)
    c.Paint(c.Poly((68, 2), (90, 40), (92, 72), (44, 72), (46, 40)), "violet", 4)
    for x, y in ((58, 28), (76, 24), (80, 40), (56, 42), (69, 16)):
        c.Paint(c.Ellipse(x, y, 2.6, 2.2), "pink", 0)
    for i in range(7):
        x = 40 + i * 9
        up = -34 if (o and i < 2) else 0
        c.Paint(c.Curve([(48 + i * 7, 68), (x - 16 + s * 3 + i * 2, 80), (x - 26 + i * 8, 92 + up + s * 3 * (1 if i % 2 else -1)), (x - 34 + i * 11, 88 + up * 1.4 + (i % 3) * 6)], 5, 1.8), "violet" if i % 2 else "plum", 1)
    c.Eye(56, 56, 6, -2, "yellow", True); c.Eye(76, 56, 6, -2, "yellow", True)
    c.Flat(c.Poly((60, 68), (72, 68), (66, 75 + o * 3)), INK)
    # monocle
    c.Flat(c.Ellipse(76, 56, 9, 9) & ~c.Ellipse(76, 56, 7.4, 7.4), "gold")
    c.Flat(c.Curve([(84, 60), (92, 66), (88, 74)], .6, .6), "gold")


def Barge(c, s, o):
    # a heap of flotsam that decided to be somebody
    c.Paint(c.Poly((14, 76), (114, 76), (104, 98), (28, 98)), "brown", 3)
    for x in (30, 50, 72, 92):
        c.Flat(c.Rect(x, 78, 1, 18), "umber")
    c.Flat(c.Rect(16, 84, 96, 1), "umber")
    c.Paint(c.Ellipse(64, 60, 40, 24) & (c.Y < 77), "slate", 3)
    c.Paint(c.Poly((78, 30 + s), (102, 34 + s), (98, 62), (76, 58)), "ochre", 2)       # crate
    c.Flat(c.Curve([(80, 33 + s), (97, 59)], .8, .8), "brown"); c.Flat(c.Curve([(100, 36 + s), (78, 56)], .8, .8), "brown")
    c.Paint(c.Ellipse(92, 66, 13, 12), "ink", 2); c.Paint(c.Ellipse(92, 66, 6, 5.5), "slate", 1)   # tyre
    c.Paint(c.Poly((34, 26 - s), (44, 24 - s), (46, 46), (36, 48)), "green", 1)        # bottle
    c.Paint(c.Rect(37, 17 - s, 5, 9), "lime", 0)
    c.Paint(c.Poly((52, 20 + s), (74, 16 + s), (78, 42), (56, 46)), "red", 2)          # barrel
    c.Paint(c.Poly((53, 28 + s), (76, 24 + s), (77, 29 + s), (54, 33 + s)), "white", 0)
    for x, y in ((60, 64), (74, 72), (50, 72)):
        c.Paint(c.Ellipse(x, y, 5, 4), "green", 1)
    c.Flat(c.Poly((26, 58 - o * 3), (62, 56 - o * 3), (60, 68 + o * 8), (28, 68 + o * 8)), INK)
    Teeth(c, 28, 58, 58 - o * 3, 5, step=7, color="sand"); Teeth(c, 30, 58, 68 + o * 8, 5, True, step=7, color="sand")
    c.Eye(34, 48, 4.5, -1.4, "yellow", True); c.Eye(54, 47, 5.5, -1.4, "yellow", True)
    c.Paint(c.Curve([(106, 70), (118, 56 + s * 2), (110, 40 + s * 3)], 3, 1.6), "green", 1)


def Gnash(c, s, o):
    c.Paint(c.Poly((74, 42), (90, 6), (98, 10), (98, 46)), "slate", 3)
    c.Paint(c.Poly((100, 74), (122, 48 - s * 2), (126, 52 - s * 2), (118, 84)), "slate", 2)
    c.Paint(c.Ellipse(74, 70, 48, 36), "slate", 4)
    c.Paint(c.Ellipse(56, 92, 44, 22) & c.Ellipse(74, 70, 48, 36), "white", 0)
    top = 66 - o * 12
    c.Paint(c.Poly((10, top - 6), (30, 44 - o * 8), (62, 38), (70, 66), (30, top + 4)), "slate", 3)
    bottom = 88 + o * 6
    c.Flat(c.Poly((14, top), (64, 64), (72, 74), (58, bottom), (24, bottom - 2)), "umber")
    c.Flat(c.Poly((26, 80 + o * 5), (56, 78), (60, bottom), (28, bottom)), "red")
    Teeth(c, 14, 62, top, 9, step=7, slope=(64 - top) / 50)
    Teeth(c, 22, 58, bottom, 8, True, step=7)
    c.Paint(c.Poly((20, bottom - 2), (62, bottom - 1), (72, 78), (78, 90), (60, 104), (30, 100)), "white", 1)
    c.Eye(44, 50 - o * 5, 4, -1.4, "yellow", True)
    c.Flat(c.Curve([(52, 40 - o * 4), (40, 56 - o * 4)], .9, .7), "red")
    for i in range(4):
        c.Flat(c.Curve([(84 + i * 6, 60), (81 + i * 6, 76)], .8, .8), "navy")
    c.Paint(c.Curve([(88, 28), (96, 24)], 1.5, 1.5), "red", 0)      # hook scar
    c.Paint(c.Ellipse(20, 58 - o * 9, 2.2, 1.8), "ink", 0)


def Angler(c, s, o):
    c.Paint(c.Poly((104, 66), (124, 46 + s * 2), (118, 68), (124, 90 + s * 2)), "umber", 2)
    c.Paint(c.Poly((70, 34), (84, 18 + s), (92, 24 + s), (98, 20 + s), (102, 46)), "umber", 2)
    c.Paint(c.Ellipse(72, 68, 42, 36), "umber", 4)
    top, bottom = 62 - o * 8, 92 + o * 4
    c.Flat(c.Poly((20, top), (62, top - 6), (82, 72), (62, bottom), (24, bottom)), INK)
    c.Paint(c.Poly((18, bottom - 4), (60, bottom - 1), (84, 74), (92, 90), (64, 108), (30, 104)), "umber", 2)
    Teeth(c, 21, 68, top - 1, 15, step=8, slope=-.07)
    Teeth(c, 24, 64, bottom - 1, 13, True, step=8)
    c.Eye(50, 42 - o * 4, 6, -2, "aqua", True)
    c.Paint(c.Poly((90, 68), (106, 62 + s * 2), (104, 82 + s * 2)), "brown", 1)
    for x, y in ((76, 46), (88, 54), (66, 40), (94, 62)):
        c.Paint(c.Ellipse(x, y, 2.4, 2), "brown", 0)
    c.Flat(c.Curve([(66, 34), (58, 4), (30, 2), (20, 20 + s * 2)], 1.5, 1), "brown")
    c.Paint(c.Ellipse(19, 26 + s * 2, 8, 8), "yellow", 2)
    c.Paint(c.Ellipse(18, 25 + s * 2, 4.5, 4.5), "glow", 0)


def Churn(c, s, o):
    # a whirlpool wearing a face
    for i in range(8):
        y = 98 - i * 11
        rx = 24 + i * 4.2 + (3 if i % 2 else 0)
        x = 64 + math.sin(s * 1.6 + i * .9) * 4
        c.Paint(c.Ellipse(x, y, rx, 9), ("blue", "teal")[i % 2], 2)
        c.Flat(c.Curve([(x - rx * .8, y + 3), (x - rx * .1, y + 8), (x + rx * .7, y + 4)], .9, .5), "foam")
    c.Paint(c.Ellipse(64, 18, 50, 11), "aqua", 2)
    c.Paint(c.Ellipse(64, 18, 38, 7), "navy", 1)
    c.Paint(c.Ellipse(64, 19, 20, 3.5), "ink", 0)
    for i in range(6):
        a = i / 6 * 6.28 + s
        c.Paint(c.Ellipse(64 + math.cos(a) * 52, 14 + math.sin(a) * 9, 4.5, 4), "foam", 1)
    c.Eye(48, 44, 6.5, -2, "cream", True); c.Eye(76, 44, 6.5, -2, "cream", True)
    c.Flat(c.Ellipse(61, 66 + o * 2, 14 + o * 2, 7 + o * 7), INK)
    c.Flat(c.Ellipse(61, 69 + o * 5, 8, 3 + o * 3), "red")
    Teeth(c, 51, 72, 61 - o * 4, 4, step=5)
    c.Paint(c.Poly((88, 52), (112, 40 + s * 3), (108, 48 + s * 3), (92, 62)), "brown", 1)   # a snapped mast it swallowed


def Leviathan(c, s, o):
    c.Paint(c.Curve([(84, 110), (128, 92), (122, 40), (94, 30)], 23, 17), "teal", 5)
    for i in range(7):   # ridge
        t = i / 6
        x, y = 124 - t * 34 + 4, 82 - t * 62
        c.Paint(c.Poly((x - 6, y + 9), (x + 9, y - 5 + s), (x - 4, y - 5)), "coral", 1)
    belly = c.Curve([(76, 112), (112, 92), (106, 46), (86, 38)], 11, 8)
    c.Paint(belly, "foam", 1)
    for i in range(9):
        c.On(belly & (abs(c.Y - (46 + i * 7.5)) < .6), "aqua")
    top = 46 - o * 8
    c.Paint(c.Ellipse(78, 34, 26, 22), "teal", 4)
    c.Paint(c.Poly((6, top - 4), (22, 26 - o * 7), (70, 16), (92, 44), (60, top + 6), (12, top + 5)), "teal", 4)
    jaw = 58 + o * 12
    c.Flat(c.Poly((14, top + 3), (70, top + 2), (80, 50), (64, jaw), (20, jaw)), "umber")
    c.Flat(c.Poly((26, jaw - 5), (62, jaw - 8), (62, jaw), (26, jaw)), "red")
    c.Paint(c.Poly((12, jaw - 1), (62, jaw - 2), (84, 48), (92, 58), (70, jaw + 14), (22, jaw + 9)), "teal", 2)
    Teeth(c, 12, 66, top + 3, 9, step=7)
    Teeth(c, 17, 60, jaw, 8, True, step=7)
    c.Eye(54, 30 - o * 4, 6, -2, "yellow", True)
    c.Paint(c.Ellipse(14, top - 6, 2.4, 1.8), "ink", 0)
    c.Paint(c.Poly((74, 22), (92, 0 + s), (90, 14), (104, 8 + s), (92, 30)), "coral", 2)
    c.Paint(c.Poly((66, 18), (72, 2), (78, 17)), "cream", 1); c.Paint(c.Poly((50, 20), (54, 8), (61, 19)), "cream", 1)
    c.Paint(c.Curve([(30, jaw + 9), (28 + s * 3, jaw + 20), (36 + s * 4, jaw + 26)], 1.6, .8), "coral", 0)


MONSTERS = {"gull": Gull, "crab": Crab, "jelly": Jelly, "squid": Squid, "barge": Barge,
            "gnash": Gnash, "angler": Angler, "churn": Churn, "leviathan": Leviathan}


def Make(outDir):
    for name, draw in MONSTERS.items():
        frames = []
        for k in range(5):
            c = Canvas(W, H)
            draw(c, math.sin(k / 4 * 2 * math.pi) if k < 4 else 0, 1 if k == 4 else 0)
            frames.append(c.Image())
        Sheet(frames, f"{outDir}/{name}.png")
