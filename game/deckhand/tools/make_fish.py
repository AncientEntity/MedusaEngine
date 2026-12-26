"""Draws every fish sheet: 4 swim frames, facing right."""
import math

from pixelkit import Canvas, INK, RAMPS, Sheet

FRAMES = 4


def Body(c, x0, x1, cy, h, back, belly, nose=.45, stripe=None, power=1.0):
    """A torpedo with its widest point `nose` of the way back from the head (right side)."""
    import numpy as np
    L = x1 - x0
    t = np.clip((c.X - x0) / L, 0, 1)
    peak = 1 - nose
    prof = np.where(t < peak, np.sin(t / peak * math.pi / 2) ** (1.2 * power),
                    np.sqrt(np.clip(1 - ((t - peak) / (1 - peak)) ** 2, 0, 1)))
    prof = np.where(t < peak, .18 + .82 * prof, prof)
    half = h / 2 * prof
    inside = (c.X >= x0) & (c.X < x1) & (abs(c.Y - cy) <= half)
    c.Paint(inside, back, 1)
    low = inside & (c.Y > cy + half * .18)
    c.Paint(low, belly, 0)
    c.Flat(inside & (c.Y > cy + half - 1.0), RAMPS[belly][0])
    return inside


def Tail(c, x, cy, size, ramp, deep=.45):
    c.Paint(c.Poly((x + 2, cy), (x - size * .8, cy - size), (x - size * .8 + size * deep, cy), (x - size * .8, cy + size)), ramp, 1)


def Generic(L, H, back, belly, tail=None, fin=None, dorsal=True, nose=.45, extra=None, eye=1, wig=1.4, tailSize=None, power=1.0, stripes=None):
    def Draw(k):
        ts = tailSize or H * .55
        w, h = int(L + ts + 5), int(max(H, ts * 2) + 9)
        c = Canvas(w, h)
        cy = h / 2 + .5
        x0, x1 = ts + 1, w - 3
        Tail(c, x0, cy, ts, tail or back)
        if dorsal:
            mid = x0 + L * .5
            c.Paint(c.Poly((mid - L * .18, cy - H * .3), (mid - L * .1, cy - H * .5 - max(2, H * .22)), (mid + L * .18, cy - H * .4)), fin or back, 0)
            c.Paint(c.Poly((mid - L * .12, cy + H * .3), (mid - L * .12, cy + H * .5 + max(1, H * .15)), (mid + L * .1, cy + H * .4)), fin or back, 0)
        body = Body(c, x0, x1, cy, H, back, belly, nose, power=power)
        if stripes:
            step, width, color = stripes
            x = x0 + 3
            while x < x1 - H * .45:
                c.Flat(body & (c.X >= x) & (c.X < x + width) & (c.Y < cy + H * .15), color)
                x += step
        if L >= 18:   # gill and side fin
            gx = x1 - H * .62
            c.Flat(body & (abs(c.X - gx - .5) < .6) & (abs(c.Y - cy) < H * .22), RAMPS[back][0])
            c.Paint(c.Poly((gx - 1, cy + H * .05), (gx - 1 - H * .35, cy + H * .32), (gx - 1, cy + H * .22)), fin or back, 0)
        if extra:
            extra(c, x0, x1, cy, k)
        ex, ey = x1 - max(2.5, H * .32), cy - H * .13
        if eye == 1 and H < 11:
            c.Dot(ex, ey, "cream")
            c.Dot(ex + 1, ey, INK)
        elif eye:
            c.Eye(ex, ey, 1.3 if H < 18 else 1.7, .5)
        c.Wiggle(wig, k / FRAMES * 2 * math.pi)
        return c.Image()
    return Draw


# ---- specials
def Shrimp(k):
    c = Canvas(18, 14)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Paint(c.Curve([(13, 6), (6, 3), (3, 8), (6 + s, 11)], 2.8, 1.2), "coral", 1)
    c.Paint(c.Poly((6 + s, 10), (10 + s, 9), (9 + s, 13)), "red", 0)
    for x, y in ((11, 9), (9, 9), (7, 8)):
        c.Dot(x + (k % 2), y, "red")
    c.Flat(c.Curve([(14, 5), (16, 3), (17, 4 + s)], .5, .5), "peach")
    c.Dot(13, 5, INK)
    return c.Image()


def Urchin(k):
    c = Canvas(19, 19)
    for i in range(12):
        a = i / 12 * 2 * math.pi + math.sin(k / 4 * 2 * math.pi) * .07
        r = 8 if i % 2 else 7
        c.Flat(c.Curve([(9.5, 9.5), (9.5 + math.cos(a) * r, 9.5 + math.sin(a) * r)], 1.1, .5), "plum" if i % 2 else "violet")
    c.Paint(c.Ellipse(9.5, 9.5, 4.6, 4.6), "plum", 1)
    c.Dot(8, 9, "cream"); c.Dot(11, 9, "cream")
    return c.Image()


def Seahorse(k):
    c = Canvas(15, 23)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Paint(c.Curve([(7, 6), (4, 11), (10, 14), (7, 20)], 3, 1.3), "yellow", 1)
    c.Paint(c.Curve([(7, 20), (4, 22), (4, 18)], 1.2, .7), "gold", 0)
    c.Paint(c.Ellipse(8, 5, 3, 2.8), "yellow", 1)
    c.Paint(c.Rect(10, 5, 4, 2), "yellow", 0)
    c.Paint(c.Poly((4, 9), (1, 8 + s), (1, 12 + s), (4, 12)), "coral", 0)
    c.Dot(6, 1, "gold"); c.Dot(8, 1, "gold")
    c.Dot(9, 4, INK)
    return c.Image()


def Puffer(k):
    c = Canvas(29, 25)
    s = math.sin(k / 4 * 2 * math.pi)
    for i in range(14):
        a = i / 14 * 2 * math.pi
        c.Flat(c.Curve([(15, 12.5), (15 + math.cos(a) * 11.5, 12.5 + math.sin(a) * 11)], 1.4, .5), "gold")
    c.Paint(c.Poly((6, 12), (1, 8 + s), (1, 17 + s)), "gold", 0)
    c.Paint(c.Ellipse(15, 12.5, 9, 8.6), "yellow", 2)
    c.Paint(c.Ellipse(16, 16, 7, 4.4), "cream", 0)
    c.Paint(c.Poly((12, 12), (8, 11 + s), (8, 16 + s)), "gold", 0)
    for x, y in ((9, 8), (13, 6), (12, 9), (17, 6)):
        c.Dot(x, y, "ochre")
    c.Eye(19, 10, 1.6, .5)
    c.Flat(c.Rect(22, 14, 2, 1), INK)
    return c.Image()


def Squid(k):
    c = Canvas(30, 19)
    s = math.sin(k / 4 * 2 * math.pi)
    for i in range(4):
        c.Paint(c.Curve([(12, 7 + i * 1.6), (7, 5 + i * 2.6 + s), (1.5, 4 + i * 3.4 - s)], 1.4, .8), "violet", 0)
    c.Paint(c.Poly((22, 3 - s * .5), (28, 9), (22, 16 + s * .5), (21, 9)), "violet", 0)
    c.Paint(c.Ellipse(18.5, 9.5, 8.5, 4.6), "pink", 1)
    c.Paint(c.Poly((23, 5.5), (29, 9.5), (23, 13.5)), "pink", 0)
    c.Dot(20, 7, "violet"); c.Dot(23, 9, "violet"); c.Dot(19, 11, "violet")
    c.Eye(13, 9, 1.4, -.4)
    return c.Image()


def Flying(k):
    c = Canvas(32, 21)
    s = math.sin(k / 4 * 2 * math.pi)
    Tail(c, 7, 12, 5.5, "blue")
    Body(c, 6, 30, 12, 8, "blue", "white", .3)
    c.Paint(c.Poly((21, 11), (9, 3 - s * 2), (6, 5 - s * 2), (13, 11)), "foam", 1)
    c.Flat(c.Curve([(19, 10), (9, 4 - s * 2)], .5, .5), "aqua")
    c.Eye(26, 11, 1.2, .4)
    c.Wiggle(1, k / 4 * 2 * math.pi)
    return c.Image()


def Eel(k):
    c = Canvas(42, 17)
    p = k / 4 * 2 * math.pi
    pts = [(3 + i * 7, 8.5 + math.sin(p + i * 1.4) * (6.5 - i)) for i in range(6)]
    c.Paint(c.Curve(pts, 1, 3.1), "green", 1)
    c.Paint(c.Ellipse(34, pts[-1][1], 3.6, 3), "green", 1)
    for i in range(7):
        x = 6 + i * 4
        ys = [y for y in range(17) if c.a[y, x]]
        if ys:
            c.Dot(x, ys[len(ys) // 2], "yellow")
            c.Dot(x + 1, ys[len(ys) // 2] - 1, "yellow")
    c.Dot(35, pts[-1][1] - 1, "cream"); c.Dot(36, pts[-1][1] - 1, INK)
    return c.Image()


def Turtle(k):
    c = Canvas(44, 29)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Paint(c.Curve([(28, 17), (24, 23 + s * 2), (18, 26 + s * 2)], 3, 1.6), "lime", 1)
    c.Paint(c.Curve([(11, 17), (7, 21 - s), (3, 22 - s)], 2.4, 1.3), "lime", 1)
    c.Paint(c.Ellipse(36, 13, 5.5, 4.4), "lime", 1)
    c.Paint(c.Ellipse(19, 13, 14.5, 8.6) & (c.Y < 18), "green", 2)
    c.Paint(c.Rect(5, 17, 28, 2.2) & c.Ellipse(19, 13, 15, 8.8), "sand", 0)
    for x in (11, 19, 27):
        c.Paint(c.Ellipse(x, 11.5, 3, 3.2), "teal", 1)
    c.Eye(38, 12, 1.3, .4)
    return c.Image()


def Octopus(k):
    c = Canvas(39, 33)
    p = k / 4 * 2 * math.pi
    for i in range(5):
        x = 9 + i * 5
        c.Paint(c.Curve([(13 + i * 3, 18), (x - 2 + i, 24), (x + math.sin(p + i) * 3, 27), (x - 3 + i * 1.6 + math.sin(p + i * 1.3) * 3, 30)], 2.6, 1), "red", 1)
    c.Paint(c.Ellipse(19, 12, 10, 9.6), "coral", 2)
    c.Paint(c.Ellipse(19, 18, 8.6, 4.5), "coral", 0)
    for x, y in ((13, 6), (17, 4), (12, 10)):
        c.Paint(c.Ellipse(x, y, 1.4, 1.2), "peach", 0)
    c.Eye(17, 14, 1.8, .5); c.Eye(24, 14, 1.8, .5)
    return c.Image()


def Ray(k):
    c = Canvas(45, 27)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Flat(c.Curve([(16, 14), (8, 15 + s), (1.5, 11 - s * 2)], 1.1, .6), "umber")
    c.Paint(c.Poly((40, 14), (28, 5 - s * 2), (21, 1 - s * 3), (14, 14), (21, 25 + s * 2), (28, 21 + s)), "brown", 2)
    c.Paint(c.Ellipse(29, 13.5, 11, 5), "ochre", 1)
    for x, y in ((22, 8), (25, 18), (20, 14), (28, 9), (30, 18)):
        c.Dot(x, y, "yellow"); c.Dot(x + 1, y, "yellow")
    c.Eye(35, 11, 1.1, .3); c.Eye(35, 16, 1.1, .3)
    return c.Image()


def Angler(k):
    c = Canvas(47, 37)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Paint(c.Poly((9, 21), (2, 13 + s), (4, 21), (2, 30 + s)), "plum", 1)
    c.Paint(c.Ellipse(22, 21.5, 14.5, 12), "plum", 2)
    c.Flat(c.Poly((24, 22), (38, 19), (40, 25), (30, 31), (24, 27)), INK)
    c.Paint(c.Poly((23, 26), (30, 32), (40, 27), (38, 32), (29, 35), (22, 31)), "plum", 0)
    for x in (27, 30, 33, 36):
        c.Flat(c.Poly((x - 1.5, 21), (x + 1.5, 21), (x, 25)), "cream")
        c.Flat(c.Poly((x - 1.5, 31 - (x - 27) * .3), (x + 1.5, 31 - (x - 27) * .3), (x, 27)), "cream")
    c.Eye(28, 15.5, 2.2, .8)
    c.Paint(c.Poly((17, 22), (10, 20 + s), (11, 27 + s)), "violet", 0)
    c.Flat(c.Curve([(22, 10), (26, 1), (36, 1), (38, 7 + s)], .8, .6), "violet")
    c.Paint(c.Ellipse(38.5, 9 + s, 3, 3), "glow", 1)
    return c.Image()


def Sunfish(k):
    c = Canvas(56, 54)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Paint(c.Poly((22, 14), (15 + s * 2, 2), (24 + s, 4), (31, 13)), "slate", 1)
    c.Paint(c.Poly((22, 40), (15 - s * 2, 51), (24 - s, 50), (31, 41)), "slate", 1)
    c.Paint(c.Ellipse(14, 27, 5, 13), "slate", 1)
    c.Paint(c.Ellipse(31, 27, 20, 16), "grey", 3)
    c.Paint(c.Ellipse(33, 34, 13, 7), "white", 0)
    for x, y, r in ((21, 20, 2), (27, 16, 1.5), (18, 28, 1.6), (25, 24, 1.2), (33, 14, 1.6)):
        c.Flat(c.Ellipse(x, y, r, r), "white")
    c.Paint(c.Ellipse(29, 30, 4, 2.6, 20 * s), "slate", 0)
    c.Eye(41, 23, 2.2, .7)
    c.Flat(c.Ellipse(50, 28, 1.4, 1.8), INK)
    return c.Image()


def Boot(k):
    c = Canvas(20, 21)
    c.Paint(c.Poly((5, 2), (13, 2), (13, 11), (18, 13), (18, 18), (4, 18), (5, 10)), "brown", 1)
    c.Paint(c.Rect(4, 2, 10, 3), "ochre", 0)
    c.Paint(c.Rect(4, 17, 15, 2), "umber", 0)
    c.Dot(11, 8, "sand"); c.Dot(12, 10, "sand"); c.Dot(9, 8, "umber")
    return c.Image()


def Whale(k):
    c = Canvas(82, 47)
    s = math.sin(k / 4 * 2 * math.pi)
    c.Paint(c.Poly((14, 24), (1, 14 + s * 3), (6, 25 + s * 2), (2, 34 + s * 3), (16, 29)), "blue", 1)
    c.Paint(c.Ellipse(50, 25, 28, 17.5), "blue", 3)
    c.Paint(c.Poly((12, 23), (30, 12), (34, 36), (12, 29)), "blue", 0)
    belly = c.Ellipse(53, 34, 24, 10) & c.Ellipse(50, 25, 28, 17.5)
    c.Paint(belly, "foam", 0)
    for i in range(5):
        c.On(belly & (abs(c.Y - (32 + i * 2.6)) < .5) & (c.X > 38), "aqua")
    c.Flat(c.Curve([(58, 29), (68, 31), (77, 25)], .7, .6), INK)
    c.Eye(63, 23, 1.8, .5)
    c.Paint(c.Poly((44, 32), (34, 42 + s * 2), (40, 43 + s * 2), (52, 34)), "blue", 1)
    return c.Image()


def Hunter(k):
    return Generic(40, 13, "umber", "red", fin="red", tailSize=8, wig=2.2, eye=0,
                   extra=lambda c, a, b, y, k: (c.Eye(b - 8, y - 2, 1.4, .5, "yellow", True),
                                                 [c.Flat(c.Poly((b - 3 - i * 3, y + 2), (b - 1 - i * 3, y + 2), (b - 2 - i * 3, y + 5)), "cream") for i in range(3)]))(k)


def SwordExtra(c, x0, x1, cy, k):
    c.Flat(c.Curve([(x1 - 2, cy - 1), (x1 + 13, cy - 1.5)], 1.1, .5), "white")


def Sword(k):
    c = Canvas(63, 25)
    cy = 13
    Tail(c, 10, cy, 9, "navy", .7)
    c.Paint(c.Poly((25, 8), (26, 0), (30, 2), (39, 8)), "blue", 1)
    c.Paint(c.Poly((25, 17), (22, 23), (32, 18)), "blue", 0)
    c.Paint(c.Curve([(43, 12), (61, 11)], 1.5, .55), "white", 0)
    Body(c, 9, 48, cy, 13, "blue", "white", .3)
    c.Paint(c.Poly((38, 14), (30, 19), (37, 17)), "navy", 0)
    c.Eye(42, 11.5, 1.4, .4)
    c.Wiggle(1.8, k / 4 * 2 * math.pi, .2)
    return c.Image()


def Teeth(c, x0, x1, cy, k):
    c.Flat(c.Curve([(x1 - 13, cy + 5), (x1 - 8, cy + 5), (x1 - 3, cy + 2)], 1.2, .8), INK)
    for i in range(4):
        c.Dot(x1 - 12 + i * 2.5, cy + 4, "white")
    for i in range(3):
        c.Flat(c.Curve([(x1 - 19 - i * 3, cy - 3), (x1 - 20 - i * 3, cy + 3)], .5, .5), "navy")


def BarbExtra(c, x0, x1, cy, k):
    c.Flat(c.Curve([(x1 - 7, cy + 2), (x1 - 1, cy + 1)], .6, .6), INK)
    for i in range(3):
        c.Dot(x1 - 6 + i * 2, cy + 2, "white")


def Whiskers(c, x0, x1, cy, k):
    for d in (-1, 1):
        c.Flat(c.Curve([(x1 - 2, cy + 1), (x1 + 1, cy + 3), (x1 - 2 + d * 2, cy + 6)], .5, .5), "ochre")


FISH = {
    "sprat": Generic(12, 6, "red", "cream", dorsal=False, tailSize=3, wig=1.2),
    "guppy": Generic(9, 6, "foam", "cream", tail="aqua", dorsal=False, tailSize=5, wig=1.2),
    "shrimp": Shrimp,
    "goby": Generic(11, 6, "yellow", "cream", tail="gold", fin="gold", tailSize=3, wig=1.1, stripes=(4, 1.2, "gold")),
    "anchovy": Generic(13, 4, "slate", "white", dorsal=False, tailSize=3, wig=1.2),
    "urchin": Urchin, "seahorse": Seahorse,
    "mackerel": Generic(23, 9, "teal", "white", tailSize=6, stripes=(4, 1.5, "navy"), nose=.4),
    "flounder": Generic(20, 13, "ochre", "sand", fin="brown", tailSize=5, wig=1.2, stripes=(5, 1.6, "brown"), nose=.5),
    "puffer": Puffer, "squid": Squid, "flying": Flying, "eel": Eel,
    "catfish": Generic(26, 11, "slate", "sand", tailSize=6, nose=.3, extra=Whiskers),
    "koi": Generic(23, 10, "cream", "white", tail="coral", fin="coral", tailSize=8, wig=1.8, stripes=(7, 4, "coral")),
    "barracuda": Generic(41, 9, "grey", "white", fin="slate", tailSize=8, wig=2, nose=.25, stripes=(5, 1.4, "slate"), extra=BarbExtra),
    "tuna": Generic(37, 17, "blue", "white", fin="yellow", tail="navy", tailSize=10, wig=1.8, nose=.42),
    "turtle": Turtle, "octopus": Octopus, "ray": Ray, "angler": Angler, "swordfish": Sword,
    "shark": Generic(60, 21, "slate", "white", tailSize=15, wig=2.6, nose=.36, extra=Teeth),
    "whale": Whale, "sunfish": Sunfish, "boot": Boot, "hunter": Hunter,
}


def Make(outDir):
    for name, draw in FISH.items():
        Sheet([draw(k) for k in range(FRAMES)], f"{outDir}/{name}.png")
