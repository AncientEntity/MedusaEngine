"""Boats, the captain portraits, icons, hazards and the three backdrops."""
import math
import random

import numpy as np
from PIL import Image

from pixelkit import Canvas, INK, RAMPS, Hex, Sheet

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def Dither(w, h, stops):
    """Vertical gradient through (position, hex) stops, ordered dithered between neighbours only."""
    out = np.zeros((h, w, 3), np.uint8)
    for y in range(h):
        t = y / max(1, h - 1)
        for (p0, a), (p1, b) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                f = (t - p0) / max(1e-6, p1 - p0)
                pick = BAYER[y % 4][np.arange(w) % 4] < f
                out[y] = np.where(pick[:, None], Hex(b), Hex(a))
    return out


# ------------------------------------------------------------------ boats
def Hull(c, ramp, trim, s, x0=6, x1=80, y=50, h=17, square=False):
    c.Paint(c.Poly((x0, y), (x1 + 4, y - 4), (x1 - 8, y + h), (x0 + (4 if square else 10), y + h)), ramp, 3)
    for i in range(1, 3):
        c.On(c.Poly((x0, y + i * 5), (x1, y + i * 5 - 2), (x1, y + i * 5 - 1), (x0, y + i * 5 + 1)), RAMPS[ramp][0])
    c.Paint(c.Poly((x0 - 2, y - 2), (x1 + 6, y - 7), (x1 + 6, y - 3), (x0 - 2, y + 2)), trim, 1)


def Rod(c, x, y):
    c.Flat(c.Curve([(x, y), (x + 20, y - 26), (x + 42, y - 30)], 1.1, .6), "ochre")
    c.Flat(c.Curve([(x + 2, y - 2), (x + 21, y - 27), (x + 42, y - 31)], .5, .5), "brown")
    c.Paint(c.Ellipse(x + 5, y - 5, 2.6, 2.6), "grey", 1)


def Face(c, x, y, skin="peach"):
    c.Paint(c.Ellipse(x, y, 7, 7), skin, 1)


def Skip(c, s):
    Rod(c, 46, 36)
    Hull(c, "red", "cream", s)
    c2 = 40 + s
    c.Paint(c.Poly((25, 48), (28, c2 - 6), (40, c2 - 8), (47, 48)), "yellow", 2)
    c.Paint(c.Curve([(33, c2 - 1), (40, c2 + 4), (47, 36)], 3, 2.6), "yellow", 1)
    c.Paint(c.Ellipse(48, 36, 2.4, 2.4), "peach", 0)
    Face(c, 36, c2 - 14)
    c.Paint(c.Poly((29, c2 - 13), (33, c2 - 9), (43, c2 - 9), (42, c2 - 3), (33, c2 - 3)), "white", 1)  # beard
    c.Paint(c.Ellipse(36, c2 - 20, 8, 6) & (c.Y < c2 - 17), "yellow", 1)
    c.Paint(c.Poly((25, c2 - 16), (28, c2 - 19), (44, c2 - 19), (48, c2 - 15), (46, c2 - 16)), "yellow", 0)
    c.Dot(40, c2 - 14, INK); c.Dot(36, c2 - 14, INK)
    c.Dot(42, c2 - 12, "coral"); c.Dot(43, c2 - 12, "coral")


def Marge(c, s):
    Rod(c, 50, 34)
    Hull(c, "blue", "yellow", s, square=True)
    c.Paint(c.Rect(6, 24, 17, 25), "cream", 2); c.Paint(c.Rect(9, 28, 9, 8), "teal", 1); c.Paint(c.Rect(4, 20, 21, 5), "red", 1)
    c.Paint(c.Rect(12, 10, 6, 11), "slate", 1); c.Paint(c.Rect(11, 10, 8, 3), "red", 0)
    c2 = 38 + s
    c.Paint(c.Poly((26, 48), (28, c2 - 4), (43, c2 - 5), (48, 48)), "blue", 2)
    c.Paint(c.Rect(30, c2 - 2, 14, 10), "coral", 1)
    c.Paint(c.Curve([(33, c2), (42, c2 + 5), (51, 35)], 3.2, 2.8), "cream", 1)
    c.Paint(c.Ellipse(52, 34, 2.5, 2.5), "ochre", 0)
    c.Paint(c.Ellipse(33, c2 - 14, 8.5, 8), "red", 1)
    Face(c, 38, c2 - 12, "ochre")
    c.Paint(c.Ellipse(36, c2 - 18, 9, 5) & (c.Y < c2 - 15), "teal", 1)
    c.Dot(41, c2 - 12, INK); c.Dot(37, c2 - 12, INK)
    c.Flat(c.Rect(38, c2 - 9, 4, 1), INK)


def Bones(c, s):
    Rod(c, 46, 36)
    Hull(c, "slate", "green", s)
    c.Erase(c.Ellipse(24, 58, 4, 3.4)); c.Paint(c.Ellipse(24, 58, 3.6, 3), "ink", 0)
    c.Paint(c.Poly((60, 48), (80, 43), (80, 47), (60, 52)), "green", 0)
    c2 = 40 + s
    c.Paint(c.Poly((25, 48), (28, c2 - 6), (40, c2 - 8), (47, 48)), "plum", 2)
    c.Paint(c.Curve([(33, c2 - 1), (40, c2 + 4), (47, 36)], 1.6, 1.4), "cream", 0)
    c.Paint(c.Ellipse(48, 36, 2.2, 2.2), "cream", 0)
    for i in range(3):
        c.Flat(c.Rect(33, c2 - 3 + i * 3, 8, 1), "cream")
    c.Paint(c.Ellipse(36, c2 - 14, 7.5, 7), "cream", 1); c.Paint(c.Rect(33, c2 - 10, 9, 5), "cream", 0)
    for x in (34, 40):
        c.Flat(c.Ellipse(x + .5, c2 - 13.5, 2, 2.2), INK); c.Dot(x + .5, c2 - 14, "lime")
    for i in range(4):
        c.Dot(34 + i * 2, c2 - 7, INK)
    c.Paint(c.Poly((24, c2 - 17), (36, c2 - 27), (49, c2 - 17), (36, c2 - 20)), "ink", 1)
    c.Dot(36, c2 - 22, "cream", 1.2)


def Boats(out):
    for name, draw in (("skip", Skip), ("marge", Marge), ("bones", Bones)):
        frames = []
        for k in range(4):
            c = Canvas(94, 70)
            draw(c, (0, 0, 1, 1)[k])
            frames.append(c.Image())
        Sheet(frames, f"{out}/boat_{name}.png")


# ------------------------------------------------------------------ icons
P = {"#": "ink", "w": "cream", "r": "red", "o": "coral", "p": "peach", "y": "yellow", "g": "gold", "b": "blue", "t": "teal",
     "a": "aqua", "f": "foam", "v": "violet", "m": "plum", "k": "pink", "s": "slate", "e": "grey", "h": "white", "l": "lime",
     "n": "green", "c": "ochre", "u": "brown", "d": "sand"}
ICONS = {
    "dmg": ".......ww/......wrw/.....wrrw/w...wrrw./ww.wrrw../.wwrrw.../..www..../.ccww..../cc..ww...",
    "block": ".aaaaaaa./afffffffa/afaaaaafa/afaaaaafa/afaaaaafa/.afaaafa./.aafafaa./..aafaa../....a....",
    "venom": "....l..../...lll.../...lll.../..lwlnl../.lwllnnl./.lwllnnl./.llllnnl./..lnnnl../...lll...",
    "cast": "......yy./......yy./......ww./......ww./.w....ww./.ww...ww./.ww...ww./..wwwww../...www...",
    "energy": "....yyy../...yyy.../..yyy..../.yyyyyy../...yyyy../...yyy.../..yyy..../..yy...../.y.......",
    "heal": "........./.rr...rr./rwkr.rrrr/rkrrrrrrr/rrrrrrrrr/.rrrrrrr./..rrrrr../...rrr.../....r....",
    "weak": "...mmm.../..mvvvm../.mvkvvvm./.mvvvvvm./mmvvvvvmm/mvvmvmvvm/.mm.m.mm./..m...m../.........",
    "expose": "....o..../..ooooo../.oo...oo./.o..o..o./oo.ooo.oo/.o..o..o./.oo...oo./..ooooo../....o....",
    "fury": "..r...r../..rr.rr../.rrrrrrr./.rwrrrwr./rrrwrwrrr/rrrrrrrrr/.rrwwwrr./..rwrwr../...rrr...",
    "fish": "........./...ooo.../o.oooooo./oooooowoo/ooooooooo/oooppppo./o..pppp../........./.........",
    "belly": "..yyyyy../.y.....y./y.......y/y.oo.o..y/y.oooo..y/y.oo.o..y/y.......y/.y.....y./..yyyyy..",
    "ink": "...v...../..vvv..v./.vkvvv.../vvkvvvv../vkkvvvvv./vvvvvvvvv/.vvvvvmm./..vvvmm../....v....",
    "current": "........./.aaa...a./a...aaa../........./.fff...f./f...fff../........./.aaa...a./a...aaa..",
    "jelly": "..kkkkk../.kwkkkkk./kkkkkkkkk/kvkkvkkvk/.k.k.k.k./.v.v.v.v./.k.k..k.k/..v..v.../.........",
    "junk": ".uuuu..../.cccc..../.uuuu..../.uuuu..../.uuuu..../.uuuuuu../.uuuuuuu./.sssssss./.........",
    "hunter": "......s../.....ss../....sss../...ssss../..sssss../.ssssss../ssssssss./........./aa.aaa.aa",
    "steal": "........./.ww.ww.ww/.ww.ww.ww/.ww.ww.ww/.wwwwwwww/w.wwwwwww/ww.wwwwww/.wwwwwww./..wwwww..",
    "snip": "ee.....ee/.ee...ee./..ee.ee../...eee.../...eee.../..ee.ee../.rr...rr./r..r.r..r/.rr...rr.",
    "shell": "....d..../..ddddd../.dcdcdcd./.dcdcdcd./ddcdcdcdd/ddcdcdcdd/.dcdcdcd./..ddddd../...ddd...",
    "star": "....y..../....y..../...yyy.../yyyyyyyyy/.yywyyyy./..yyyyy../..yyyyy../.yyy.yyy./.y.....y.",
    "lock": "...eee.../..e...e../..e...e../.ggggggg./.gyyyyyg./.gyy#yyg./.gyy#yyg./.gyyyyyg./.ggggggg.",
    "sound": "....w..w./...ww...w/wwwww.w.w/wwwww.w.w/wwwww.w.w/wwwww.w.w/...ww...w/....w..w./.........",
    "music": "..wwwwww./..wwwwww./..w....w./..w....w./..w....w./.ww...ww./www..www./.w....w../.........",
    "skull": ".wwwwwww./wwwwwwwww/w##www##w/w##www##w/wwww#wwww/.wwwwwww./..w#w#w../..wwwww../.........",
}


def Icons(out):
    names = list(ICONS)
    sheet = Image.new("RGBA", (11 * len(names), 11), (0, 0, 0, 0))
    for i, n in enumerate(names):
        c = Canvas(11, 11)
        for y, row in enumerate(ICONS[n].split("/")):
            assert len(row) == 9, (n, y, row)
            for x, ch in enumerate(row):
                if ch != ".":
                    c.Dot(x + 1, y + 1, P[ch])
        sheet.paste(c.Image(), (i * 11, 0))
    sheet.save(f"{out}/icons.png")
    with open(f"{out}/icons.txt", "w", newline="\n") as f:
        f.write("\n".join(names))


# ------------------------------------------------------------------ tackle icons (18x18)
def Tackle(out):
    def New():
        return Canvas(20, 20)
    items = {}
    c = items["sinker"] = New(); c.Paint(c.Poly((10, 4), (15, 13), (13, 17), (7, 17), (5, 13)), "slate", 2); c.Flat(c.Ellipse(10, 4, 2.4, 2.4) & ~c.Ellipse(10, 4, 1.2, 1.2), "grey")
    c = items["longline"] = New(); c.Paint(c.Ellipse(10, 10, 7.5, 7.5), "ochre", 1); c.Paint(c.Ellipse(10, 10, 5.5, 5.5), "cream", 1); c.Paint(c.Ellipse(10, 10, 2, 2), "brown", 0); c.Flat(c.Curve([(15, 10), (19, 14), (15, 18)], .6, .6), "cream")
    c = items["glow"] = New(); c.Paint(c.Ellipse(10, 11, 5.5, 6), "glow", 1); c.Paint(c.Rect(7, 3, 6, 3), "gold", 0); c.Flat(c.Rect(8, 8, 1, 6), "yellow")
    c = items["secondrod"] = New(); c.Flat(c.Curve([(3, 17), (10, 5), (17, 3)], 1.2, .6), "ochre"); c.Flat(c.Curve([(17, 17), (10, 5), (3, 3)], 1.2, .6), "brown"); c.Dot(5, 14, "grey", 1.5); c.Dot(15, 14, "grey", 1.5)
    c = items["baitbox"] = New(); c.Paint(c.Rect(3, 8, 14, 9), "teal", 2); c.Paint(c.Rect(2, 5, 16, 4), "aqua", 1); c.Paint(c.Curve([(13, 11), (8, 10), (7, 14), (11, 14)], 1.4, .8), "coral", 0)
    c = items["gravyboat"] = New(); c.Paint(c.Poly((2, 6), (17, 8), (14, 15), (6, 15)), "cream", 2); c.Paint(c.Ellipse(10, 8, 6, 1.8), "brown", 0); c.Flat(c.Curve([(16, 9), (20, 9), (15, 14)], .8, .8), "cream")
    c = items["planks"] = New(); [c.Paint(c.Poly((2, 5 + i * 5), (18, 3 + i * 5), (18, 7 + i * 5), (2, 9 + i * 5)), "ochre", 1) for i in range(3)]
    c = items["chum"] = New(); c.Paint(c.Poly((4, 7), (16, 7), (14, 17), (6, 17)), "grey", 2); c.Paint(c.Ellipse(10, 7, 6, 2.6), "red", 1); c.Dot(8, 6, "peach"); c.Dot(12, 5, "coral")
    c = items["magnet"] = New(); c.Paint((c.Ellipse(10, 9, 7, 7) | c.Rect(3, 9, 14, 6)) & ~(c.Ellipse(10, 9, 3, 3) | c.Rect(7, 9, 6, 8)), "red", 1); c.Paint(c.Rect(3, 14, 4, 3), "white", 0); c.Paint(c.Rect(13, 14, 4, 3), "white", 0)
    c = items["flask"] = New(); c.Paint(c.Rect(5, 6, 10, 12), "grey", 2); c.Paint(c.Rect(8, 2, 4, 4), "slate", 1); c.Flat(c.Rect(7, 10, 6, 4), "red")
    c = items["cooler"] = New(); c.Paint(c.Rect(2, 9, 16, 8), "white", 1); c.Paint(c.Rect(2, 5, 16, 5), "blue", 1); c.Flat(c.Rect(8, 11, 4, 3), "aqua")
    c = items["foghorn"] = New(); c.Paint(c.Poly((2, 9), (12, 7), (18, 3), (18, 17), (12, 13), (2, 11)), "gold", 2); c.Paint(c.Ellipse(17, 10, 1.6, 6), "brown", 0)
    c = items["goggles"] = New(); c.Paint(c.Ellipse(6, 10, 4.6, 4.6), "gold", 1); c.Paint(c.Ellipse(14, 10, 4.6, 4.6), "gold", 1); c.Paint(c.Ellipse(6, 10, 2.8, 2.8), "aqua", 1); c.Paint(c.Ellipse(14, 10, 2.8, 2.8), "aqua", 1)
    c = items["bighook"] = New(); c.Flat(c.Curve([(13, 3), (13, 12), (13, 18), (5, 18), (4, 11)], 1.4, 1), "grey"); c.Flat(c.Poly((2, 13), (4, 9), (8, 12)), "white"); c.Flat(c.Ellipse(13, 3, 2.4, 2.4) & ~c.Ellipse(13, 3, 1, 1), "white")
    c = items["ironhull"] = New(); c.Paint(c.Poly((2, 4), (18, 4), (15, 16), (5, 16)), "slate", 2); [c.Dot(x, y, "white") for x in (5, 10, 14) for y in (6, 13)]
    c = items["pepper"] = New(); c.Paint(c.Curve([(12, 5), (15, 12), (5, 17)], 3, 1), "red", 1); c.Flat(c.Curve([(12, 5), (11, 2)], 1, .7), "green")
    names = list(items)
    Sheet([items[n].Image() for n in names], f"{out}/tackle.png")
    with open(f"{out}/tackle.txt", "w", newline="\n") as f:
        f.write("\n".join(names))


# ------------------------------------------------------------------ small things
def Small(out):
    frames = []
    for k in range(4):
        c = Canvas(24, 30)
        s = math.sin(k / 4 * 2 * math.pi)
        for i in range(4):
            c.Paint(c.Curve([(6 + i * 4, 12), (4 + i * 4 + s * 2, 19), (8 + i * 3 - s * 2, 27)], 1.2, .6), "yellow" if i % 2 else "coral", 0)
        c.Paint(c.Ellipse(12, 10, 9 + s * .6, 8 - s * .6) & (c.Y < 14), "coral", 2)
        c.Paint(c.Ellipse(9, 7, 2, 1.6), "yellow", 0); c.Paint(c.Ellipse(15, 9, 1.6, 1.2), "yellow", 0)
        frames.append(c.Image())
    Sheet(frames, f"{out}/stinger.png")
    c = Canvas(9, 12)
    c.Flat(c.Curve([(5, 1), (5, 6), (5, 11), (1, 10), (1.5, 6)], .7, .7), "white")
    c.Dot(1, 6, "white"); c.Dot(2, 7, "white"); c.Dot(5, 0, "yellow"); c.Dot(5, 1, "red")
    c.Image().save(f"{out}/hook.png")
    c = Canvas(26, 26)
    c.Paint(c.Ellipse(12, 12, 10, 9.6), "coral", 2)
    c.Paint(c.Ellipse(12, 12, 10, 9.6) & (c.Y > 13), "cream", 1)
    c.Image().save(f"{out}/bobber.png")


# ------------------------------------------------------------------ backdrops
HORIZON, SURFACE, SW, SH = 82, 96, 480, 270
ZONES = {
    "dusk": dict(sky=[(0, "6b3a6e"), (.35, "d9484a"), (.6, "f4785c"), (.85, "ffb08a"), (1, "fff3d6")],
                 sea=[(0, "e8c48a"), (.3, "3fb5a8"), (1, "1f7a8c")],
                 water=[(0, "3fb5a8"), (.18, "1f7a8c"), (.55, "1d5a78"), (.8, "1d4a6b"), (1, "1f2a4d")],
                 land="9b5fa8", far="d9707c", cloud=("ffb08a", "fff3d6"), sun=("ffd35c", "fff3d6", 330, 60, 21), sand="sand", stars=0),
    "night": dict(sky=[(0, "0c0b1c"), (.4, "14132b"), (.7, "1f2a4d"), (1, "2f5d8c")],
                  sea=[(0, "4f94b8"), (.3, "1f5a7c"), (1, "1d4a6b")],
                  water=[(0, "1f7a8c"), (.15, "1d5a78"), (.5, "1d4a6b"), (.8, "1f2a4d"), (1, "14132b")],
                  land="14132b", far="1f3a60", cloud=("1f2a4d", "2f4a78"), sun=("cfdbe0", "fff3d6", 250, 24, 13), sand="grey", stars=70),
    "storm": dict(sky=[(0, "14132b"), (.35, "2c3350"), (.7, "4a5a72"), (1, "8fa89c")],
                  sea=[(0, "7fa09a"), (.3, "3a6a78"), (1, "24506a")],
                  water=[(0, "2f7a7a"), (.15, "24607a"), (.5, "1d4260"), (.8, "1c2848"), (1, "14132b")],
                  land="1f2a4d", far="3a4662", cloud=("1f2440", "3a4662"), sun=None, sand="slate", stars=0),
}


def Backdrop(name, z, out):
    rnd = random.Random(name)
    im = np.zeros((SURFACE + 8, SW, 3), np.uint8)
    im[:HORIZON] = Dither(SW, HORIZON, z["sky"])
    im[HORIZON:] = Dither(SW, SURFACE + 8 - HORIZON, z["sea"])
    c = Canvas(SW, SURFACE + 8)
    c.rgb[:] = im; c.a[:] = True
    for _ in range(z["stars"]):
        x, y = rnd.randrange(SW), rnd.randrange(60)
        c.Dot(x, y, rnd.choice(["cream", "grey", "slate"]))
    if z["sun"]:
        col, hi, x, y, r = z["sun"]
        c.Flat(c.Ellipse(x, y, r, r) & (c.Y < HORIZON), Hex(col))
        c.Flat(c.Ellipse(x - r * .15, y - r * .15, r * .72, r * .72) & (c.Y < HORIZON), Hex(hi))
        for i in range(8):
            w = r * (1.5 - i * .13) * rnd.uniform(.6, 1)
            c.Flat(c.Rect(x - w, HORIZON + 1 + i * 2, w * 2, 1), Hex(hi))
    # clouds: flat bottomed heaps
    for i in range(9 if name != "storm" else 20):
        x, y, s = rnd.randrange(-20, SW), rnd.randrange(4, 52 if name != "storm" else 34), rnd.uniform(.6, 1.7)
        dark, light = z["cloud"]
        puffs = [(x + rnd.uniform(-22, 22) * s, rnd.uniform(5, 10) * s) for _ in range(5)]
        shape = np.zeros((SURFACE + 8, SW), bool)
        for px, pr in puffs:
            shape |= c.Ellipse(px, y, pr * 1.6, pr * .8)
        shape &= c.Y < y + 1
        c.Flat(shape, Hex(light))
        c.Flat(shape & (c.Y > y - 2.5 * s), Hex(dark))
    # far land then nearer headland
    def Ridge(color, base, amp, seed, x0, x1):
        r = random.Random(seed)
        ph = [r.uniform(0, 6.28) for _ in range(4)]
        for x in range(x0, x1):
            e = min(1, (x - x0) / 30, (x1 - x) / 30)
            h = amp * e * (.55 + .25 * math.sin(x * .045 + ph[0]) + .14 * math.sin(x * .13 + ph[1]) + .1 * math.sin(x * .37 + ph[2]))
            c.rgb[int(HORIZON - h):HORIZON, x] = Hex(color)
    Ridge(z["far"], 0, 20, name + "a", 0, 190); Ridge(z["far"], 0, 14, name + "b", 380, 480)
    Ridge(z["land"], 0, 14, name + "c", -20 + 20, 96)
    # lighthouse
    lx = 60
    c.Flat(c.Poly((lx - 4, HORIZON - 8), (lx + 4, HORIZON - 8), (lx + 2, HORIZON - 36), (lx - 2, HORIZON - 36)), Hex("cfdbe0"))
    c.Flat(c.Rect(lx - 4, HORIZON - 26, 8, 5) & c.Poly((lx - 4, HORIZON - 8), (lx + 4, HORIZON - 8), (lx + 2, HORIZON - 36), (lx - 2, HORIZON - 36)), Hex("d9484a"))
    c.Flat(c.Rect(lx - 3, HORIZON - 41, 6, 5), Hex("ffd35c")); c.Flat(c.Rect(lx - 4, HORIZON - 43, 8, 2), Hex(z["land"]))
    for y in range(HORIZON + 2, SURFACE + 8, 3):    # glints
        for _ in range(12):
            x, w = rnd.randrange(SW), rnd.randrange(3, 14)
            c.Flat(c.Rect(x, y, w, 1), Hex(z["sea"][rnd.choice([0, 1])][1]))
    Image.fromarray(c.rgb).save(f"{out}/sky_{name}.png")

    # water with a see-through top edge, and the seabed
    wh = SH - SURFACE
    rgb = Dither(SW, wh, z["water"])
    c = Canvas(SW, wh)
    c.rgb[:] = rgb
    for i in range(7):      # soft sun shafts
        x = rnd.randrange(SW)
        shaft = c.Poly((x, 0), (x + 16, 0), (x - 26, 120), (x - 62, 120))
        fade = BAYER[(c.Y.astype(int)) % 4, (c.X.astype(int)) % 4] > c.Y / 120
        hit = shaft & fade
        c.rgb[hit] = np.minimum(255, c.rgb[hit].astype(int) + (9, 14, 12))
    c.a[:] = False
    def Bed(x):
        return wh - 24 + 4 * math.sin(x * .021 + 1) + 2 * math.sin(x * .07)
    bed = np.array([Bed(x) for x in range(SW)])
    dark, base, light = RAMPS[z["sand"]]
    mix = lambda col, f: tuple(int(col[i] * (1 - f) + Hex(z["water"][3][1])[i] * f) for i in range(3))
    # silhouettes behind
    def Kelp(x, h, col):
        for lane, scale in ((0, 1), (11, .7), (-10, .55)):
            tall = h * scale
            for j in range(int(tall)):
                yy = wh - 16 - j
                xx = x + lane + math.sin(j * .11 + lane) * 3
                c.Flat(c.Rect(xx, yy, 2 if j < tall * .7 else 1, 1), col)
                if j % 7 == 6:
                    side = 1 if (j // 7) % 2 else -1
                    c.Flat(c.Curve([(xx, yy), (xx + side * 5, yy - 5)], 1.3, .6), col)
    kc = mix(Hex("2c5a50"), .35)
    for x, h in ((24, 78), (100, 40), (180, 30), (300, 34), (380, 52), (452, 92)):
        Kelp(x, h, kc)
    if name == "dusk":
        wreck = mix(Hex("4a2b35"), .4)
        c.Flat(c.Poly((214, wh - 18), (222, wh - 46), (276, wh - 38), (284, wh - 18)), wreck)
        c.Flat(c.Poly((240, wh - 40), (246, wh - 78), (249, wh - 78), (248, wh - 40)), wreck)
    if name == "night":
        for x in (150, 262, 330):
            c.Flat(c.Poly((x - 5, wh - 16), (x + 5, wh - 16), (x + 4, wh - 62), (x - 4, wh - 60)), mix(Hex("5a6580"), .5))
            c.Flat(c.Rect(x - 7, wh - 64, 14, 5), mix(Hex("5a6580"), .4))
    if name == "storm":
        for i in range(6):
            x = 170 + i * 22
            c.Flat(c.Curve([(x, wh - 14), (x - 6, wh - 50 - (3 - abs(i - 2.5)) * 8), (x + 12, wh - 64 - (3 - abs(i - 2.5)) * 8)], 3, 1), mix(Hex("cfdbe0"), .55))
    for x in range(SW):
        top = int(bed[x])
        c.rgb[top:, x] = mix(base, .25)
        c.rgb[top:top + 2, x] = mix(light, .2)
        for y in range(top + 5, wh):
            if BAYER[y % 4][x % 4] < (y - top - 5) / 26:
                c.rgb[y, x] = mix(dark, .35)
    for _ in range(16):
        x, r = rnd.randrange(SW), rnd.uniform(3, 8)
        y = bed[x] + 2
        rock = c.Ellipse(x, y, r * 1.4, r)
        c.Paint(rock, tuple(mix(k, .4) for k in RAMPS["slate"]), 2)
    for _ in range(12):
        x = rnd.randrange(SW); y = bed[x]
        col = rnd.choice(["coral", "violet", "yellow", "pink"])
        for j in range(3):
            c.Flat(c.Curve([(x, y + 3), (x + (j - 1) * 3, y - 4), (x + (j - 1) * 5, y - 7 - rnd.randrange(5))], 1.5, 1), mix(RAMPS[col][1], .35))
    alpha = np.full((wh, SW), 255, np.uint8)
    for y in range(34):
        alpha[y] = int(120 + 135 * y / 34)
    Image.fromarray(np.dstack([c.rgb, alpha]), "RGBA").save(f"{out}/water_{name}.png")


def Make(out):
    Boats(out); Icons(out); Tackle(out); Small(out)
    for name, z in ZONES.items():
        Backdrop(name, z, out)
