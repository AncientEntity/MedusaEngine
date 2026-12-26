"""Draws every image in game/flipcrawl/art. Run from the repo root with a Python that has numpy and Pillow:
    python game/flipcrawl/tools/make_art.py
Small sprites are typed in as text, usually only the left half, which is then mirrored and outlined."""
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, ".")
from game.flipcrawl.settings import *

OUT = "game/flipcrawl/art/"
KEY = {"k": Pal.BLACK, "i": Pal.INK, "d": Pal.DUSK, "s": Pal.SLATE, "t": Pal.STONE, "f": Pal.FOG, "b": Pal.BONE,
       "w": Pal.WHITE, "r": Pal.RED, "n": Pal.WINE, "o": Pal.ORANGE, "g": Pal.GOLD, "m": Pal.BROWN, "e": Pal.GREEN,
       "p": Pal.PINE, "l": Pal.TEAL, "u": Pal.BLUE, "y": Pal.SKY, "v": Pal.VIOLET, "q": Pal.PINK}


def Text(rows, mirror=True, outline=True):
    rows = [r for r in rows.strip("\n").split("\n")]
    width = max(len(r) for r in rows)
    rows = [r.ljust(width, ".") for r in rows]
    if mirror:
        rows = [r + r[::-1] for r in rows]
    image = Image.new("RGBA", (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in KEY:
                image.putpixel((x, y), KEY[char] + (255,))
    return Outline(image) if outline else image


def Outline(image, color=Pal.BLACK, corners=False):
    big = Image.new("RGBA", (image.width + 2, image.height + 2))
    big.paste(image, (1, 1))
    a = np.array(big)
    solid = a[..., 3] > 0
    grown = np.zeros_like(solid)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (-1, 1), (1, -1), (-1, -1)) if corners else ()):
        grown |= np.roll(np.roll(solid, dx, 1), dy, 0)
    a[grown & ~solid] = color + (255,)
    return Image.fromarray(a)


def Fit(image, size):
    canvas = Image.new("RGBA", size)
    canvas.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return canvas


def Bob(image):
    """Second idle frame: everything above the feet drops one pixel."""
    a = np.array(image)
    h = a.shape[0]
    out = a.copy()
    cut = h - 4
    out[1:cut] = a[0:cut - 1]
    out[0] = 0
    return Image.fromarray(out)


def Tone(image, factor):
    a = np.array(image).astype(float)
    a[..., :3] = np.clip(a[..., :3] * factor, 0, 255)
    return Image.fromarray(a.astype(np.uint8))


# ------------------------------------------------------------------ monsters
MONSTERS = {}
MONSTERS["skeleton"] = """
..bbbbb
.bbbwww
.bbbbbb
.bkkkbb
.bkrkbb
.bbbbbk
..fbbbb
..fkbkb
...kkkk
.b.fbbb
.bb.kfb
...ffbb
...f.kk
..bb...
"""
MONSTERS["bat"] = """
.......
v......
vv...v.
vvv..vv
vvvvvvv
nvvvvvv
n.vvrwv
..nvrrv
..nvvvv
...nvww
....nvv
.....nn
.......
.......
"""
MONSTERS["slime"] = """
.......
.......
....eee
..eewww
.eeweee
.eeeeee
eeeekke
eeeekwe
eeeeeee
eeeeeek
peeeeee
ppeeeee
.pppppp
.......
"""
MONSTERS["slimelet"] = """
.......
.......
.......
.......
.......
....eee
...ewwe
..eeeee
..eekee
..eekee
..eeeee
..ppeee
...pppp
.......
"""
MONSTERS["archer"] = """
...nnnn
..nrrrr
.nrrrrr
.nrkkkk
.nrkgkb
.nrkkbb
..nrrbb
.m.nnrr
m.brrrr
m.brrmm
m..nrrr
.m.nrrr
...mm.k
...mm..
"""
MONSTERS["shielder"] = """
....ttt
...tfff
..tffff
..tkkkk
..tkykk
..stttt
.sttfff
.ssttff
guuuuuu
guuuyyg
guuuygg
.guuuyg
..guuuu
...gggg
"""
MONSTERS["spider"] = """
.......
..l....
.l.l...
l...lll
l..vvvv
...vvqq
.llvqqv
l..vvvv
l.llvvv
.l..vrv
.l.llvv
.l..lvv
......w
.......
"""
MONSTERS["shroom"] = """
....rrr
..rrrrr
.rrwwrr
rrrwwrr
rrrrrrr
rwrrrrr
nrrrrww
.nnnrww
...bbbb
..bbkbb
..bbkbb
..bbbbk
..fbbbb
...ffff
"""
MONSTERS["ghost"] = """
...yyyy
..ywwww
.ywwwww
.ywwwww
ywwkkww
ywwkkww
ywwkkww
ywwwwww
ywwwwkk
ywwwwkk
ywwwwww
yywwyww
yy.yyyw
y...y.y
"""
MONSTERS["necro"] = """
....vvv
...vvvv
..vvvvv
..vvkkk
g.vkkll
gg.vkkk
m.vvvkk
m.vvvvv
mvvnvvg
m.vnvvg
m.vnvvg
m.vnvvv
m.vvvvv
.nnnnnn
"""
MONSTERS["brute"] = """
.o...oo
.oo.ooo
.gooooo
..ookko
..ookgo
..ooooo
.nooowk
nnoookk
noooooo
oooonno
oo.oonn
bo.mmmm
...mmmk
..mmm..
"""
MONSTERS["egg"] = """
.......
.......
....fff
...fbbb
..fbwwb
..fbwbb
.fbbbbb
.fbvbbb
.fbbbvv
.sfbbvb
.sfbbbb
..sffbb
...ssss
.......
"""
MONSTERS["bolt"] = """
.......
.......
.....gg
.....gg
.....mm
.....mm
.....mm
.....mm
.....ff
....fff
.....ff
......f
.......
.......
"""
MONSTERS["orb"] = """
.......
.......
.....vv
...vvqq
..vvqqq
..vqqww
.vvqwww
.vvqwww
..vqqww
..vvqqq
...vvqq
.....vv
.......
.......
"""


def BigCanvas(w, h):
    image = Image.new("RGBA", (w, h))
    return image, ImageDraw.Draw(image)


def Mirror(image):
    """Copies the left half over the right half."""
    left = image.crop((0, 0, image.width // 2, image.height))
    image.paste(left.transpose(Image.FLIP_LEFT_RIGHT), (image.width - image.width // 2, 0))
    return image


def Gaoler(arm=0):
    im, d = BigCanvas(46, 38)
    d.ellipse((9, 12, 36, 37), fill=Pal.SLATE)                      # Belly
    d.ellipse((12, 16, 33, 37), fill=Pal.STONE)
    d.rectangle((9, 30, 36, 33), fill=Pal.BROWN)                    # Belt
    d.rectangle((21, 29, 24, 34), fill=Pal.GOLD)
    d.ellipse((1, 12 + arm, 12, 23 + arm), fill=Pal.SLATE)          # Shoulders
    d.ellipse((2, 13 + arm, 10, 20 + arm), fill=Pal.STONE)
    d.ellipse((0, 24 + arm, 9, 33 + arm), fill=Pal.FOG)             # Fists
    d.rectangle((3, 20 + arm, 8, 26 + arm), fill=Pal.SLATE)
    d.rounded_rectangle((13, 1, 32, 20), 6, fill=Pal.WINE)          # Executioner hood
    d.rounded_rectangle((15, 2, 30, 17), 5, fill=Pal.RED)
    d.rectangle((16, 8, 29, 12), fill=Pal.BLACK)
    d.rectangle((18, 9, 20, 10), fill=Pal.GOLD)
    d.polygon([(13, 18), (22, 24), (22, 18)], fill=Pal.WINE)
    for x in (13, 16, 19):                                          # Ring of keys
        d.line((x, 34, x, 37), fill=Pal.GOLD)
    Mirror(im)
    d.line((22, 14, 23, 14), fill=Pal.WINE)
    return Outline(im)


def Brood(arm=0):
    im, d = BigCanvas(46, 38)
    for i, (x, y) in enumerate(((2, 8), (0, 17), (1, 27), (6, 35))):
        y += arm if i % 2 else -arm
        kneeX, kneeY = x + 5, y - 5 if i < 3 else y - 8
        d.line((18, 20, kneeX, kneeY), fill=Pal.PINE, width=2)
        d.line((kneeX, kneeY, x, y + 2), fill=Pal.TEAL, width=1)
    d.ellipse((10, 0, 35, 23), fill=Pal.PINE)                       # Abdomen
    d.ellipse((13, 2, 32, 19), fill=Pal.GREEN)
    d.ellipse((16, 4, 21, 9), fill=Pal.GOLD)
    d.ellipse((20, 11, 25, 16), fill=Pal.GOLD)
    d.ellipse((13, 11, 16, 14), fill=Pal.GOLD)
    d.ellipse((14, 18, 31, 34), fill=Pal.PINE)                      # Head
    d.ellipse((16, 19, 29, 31), fill=Pal.DUSK)
    d.rectangle((17, 23, 19, 25), fill=Pal.RED)
    d.rectangle((20, 27, 21, 28), fill=Pal.RED)
    d.rectangle((18, 23, 18, 23), fill=Pal.WHITE)
    d.polygon([(18, 31), (21, 31), (20, 36)], fill=Pal.BONE)
    Mirror(im)
    return Outline(im)


def Wizard(arm=0):
    im, d = BigCanvas(46, 40)
    d.polygon([(22, 16), (6, 39), (39, 39), (23, 16)], fill=Pal.VIOLET)    # Robe
    d.polygon([(22, 18), (14, 39), (22, 39)], fill=Pal.WINE)
    d.polygon([(14, 20), (1, 23 + arm), (5, 30 + arm), (15, 27)], fill=Pal.VIOLET)
    d.ellipse((0, 22 + arm, 6, 28 + arm), fill=Pal.BONE)
    d.ellipse((14, 9, 31, 25), fill=Pal.BONE)                       # Face, a pinball
    d.polygon([(15, 19), (22, 37), (22, 19)], fill=Pal.WHITE)       # Beard
    d.polygon([(17, 24), (22, 37), (22, 25)], fill=Pal.FOG)
    d.rectangle((17, 14, 20, 17), fill=Pal.BLACK)
    d.rectangle((18, 15, 19, 16), fill=Pal.TEAL)
    d.line((16, 12, 20, 14), fill=Pal.FOG)
    d.polygon([(9, 12), (22, 8), (22, 13)], fill=Pal.BLUE)          # Hat
    d.polygon([(14, 10), (21, -4), (22, -4), (22, 10)], fill=Pal.BLUE)
    d.line((14, 10, 22, 9), fill=Pal.GOLD)
    d.point((18, 6), fill=Pal.GOLD)
    d.point((20, 3), fill=Pal.GOLD)
    d.line((22, 17, 22, 19), fill=Pal.ORANGE)
    Mirror(im)
    return Outline(im)


# ------------------------------------------------------------------ table pieces, icons
SMALL = {}
SMALL["heart"] = """
.rr.rr.
rrrrwrr
rrrrrrr
rrrrrrr
.rrrrr.
..rrr..
...r...
"""
SMALL["heart_empty"] = """
.dd.dd.
ddddddd
ddddddd
ddddddd
.ddddd.
..ddd..
...d...
"""
SMALL["coin"] = """
..ggg..
.gwggo.
.wggog.
.gggog.
.gggog.
.googo.
..ooo..
"""
SMALL["nudge"] = """
...y...
..yyy..
.yyyyy.
...y...
...y...
...y...
.......
"""
SMALL["nudge_empty"] = """
...d...
..ddd..
.ddddd.
...d...
...d...
...d...
.......
"""

# Relic and door icons: 12x12, not mirrored.
ICONS = {}
ICONS["whetstone"] = """
.........ff.
........fwf.
.......fwf..
......fwf...
.....fwf....
g...fwf.....
gg.fwf......
.gggf.......
..gg........
.mggg.......
mm..gg......
m...........
"""
ICONS["thunder"] = """
......ggg...
.....ggg....
....ggg.....
...ggg......
..gggggg....
....wggg....
....ggg.....
...ggg......
..ggg.......
..gg........
.gg.........
.g..........
"""
ICONS["ember"] = """
.....o......
....oo......
...ooo..o...
...oooo.oo..
..ooogooo...
.ooogggooo..
.oogggggoo..
.oogwwggoo..
.oogwwwgoo..
..oogwwgo...
...oogoo....
............
"""
ICONS["hourglass"] = """
.gggggggggg.
..gyyyyyyg..
...yooooy...
...yyooyy...
....yooy....
.....yy.....
....yooy....
...yyooyy...
...yyooyy...
..gyooooyg..
.gggggggggg.
............
"""
ICONS["twin"] = """
............
...ttt......
..tfwff.....
..tffff.....
..tffffyyy..
...ttyywwyy.
.....yywyyy.
.....yyyyyy.
.....yyyyyy.
......yyyy..
............
............
"""
ICONS["gargoyle"] = """
.t........t.
.tt......tt.
.ttt.tt.ttt.
..tttttttt..
...trttrt...
...tttttt...
...ttkktt...
..tttttttt..
.tttttttttt.
.tt.tttt.tt.
.....tt.....
....tttt....
"""
ICONS["fang"] = """
..rrrrrrrr..
.rrrrrrrrrr.
.rwwr..rwwr.
.rww....wwr.
..ww....ww..
..ww....ww..
...w....w...
...w....w...
........r...
...r........
........r...
............
"""
ICONS["iron"] = """
..ff....ff..
.fwff..ffff.
.wffffffffft
.fffffffffft
.fffffffffft
.ffffffffft.
..fffffffft.
...ffffftt..
....ffftt...
.....ftt....
......t.....
............
"""
ICONS["longarm"] = """
..........y.
.........yyy
........y.y.
.......y....
......ff....
.....fwf....
....fwf.....
...fwf......
.ggwf.......
.gog........
.ggg........
............
"""
ICONS["lucky"] = """
...oooooo...
..ogggggGo..
.oggwwgggoo.
.ogwgggggoo.
.oggwwgggoo.
.oggggwggoo.
.oggwwgggoo.
.oggggggooo.
..oggggooo..
...oooooo...
............
............
"""
ICONS["dagger"] = """
.....gg.....
.....mm.....
.....mm.....
...gggggg...
.....fw.....
.....fw.....
.....fw.....
.....fw.....
.....fw.....
.....ff.....
.....r......
............
"""
ICONS["keg"] = """
......go....
.....m......
...mmmmmm...
..mmoooomm..
..ffffffff..
..moooooom..
..morrrrom..
..morrrrom..
..ffffffff..
..mmoooomm..
...mmmmmm...
............
"""
ICONS["breath"] = """
............
...yyyyy....
......yyy...
.yyyyyyy....
............
.wwwwwwwww..
.........ww.
.wwww...ww..
....wwwww...
............
...yyyyyy...
............
"""
ICONS["phoenix"] = """
.........o..
.......ooo..
......oogo..
.....oggo...
....oggoo...
...ogggo....
..oggoo.....
..oggo......
.rogo.......
.roo........
.r..........
r...........
"""
ICONS["net"] = """
b..........b
bb........bb
.bb......bb.
.bbbb..bbbb.
.b.bbbbbb.b.
..bb.bb.bb..
..bbbbbbbb..
...b.bb.b...
...bbbbbb...
....bbbb....
.....bb.....
............
"""
ICONS["overload"] = """
.....ll.....
.....ll.....
..l......l..
...llllll...
...lwwwwl...
ll.lwwwwl.ll
ll.lwwwwl.ll
...lwwwwl...
...llllll...
..l......l..
.....ll.....
.....ll.....
"""
ICONS["berserk"] = """
.nn......nn.
nrrn....nrrn
nrrrn..nrrrn
.nrrrrrrrrn.
..nrrrrrrn..
.nrwrrrrwrn.
.nrkkrrkkrn.
.nrrrrrrrrn.
..nrkkkkrn..
..nrwkkwrn..
...nrrrrn...
....nnnn....
"""
ICONS["moat"] = """
............
.f...f...f..
.f...f...f..
.w...w...w..
ffw.ffw.ffw.
ffw.ffw.ffw.
ffwfffwfffw.
fffffffffff.
sssssssssss.
uuyuuuyuuuy.
uuuuuuuuuuu.
............
"""
ICONS["frost"] = """
.....yy.....
...y.yy.y...
....yyyy....
.y...yy...y.
.yyy.yy.yyy.
...yywwyy...
...yywwyy...
.yyy.yy.yyy.
.y...yy...y.
....yyyy....
...y.yy.y...
.....yy.....
"""
ICONS["boots"] = """
............
..mmm.mmm...
..mom.mom...
..mom.mom...
..mom.mom...
..mom.mom...
..moommoom..
..mooomoooo.
..mmmmmmmmm.
..fffffffff.
............
............
"""
ICONS["potion"] = """
....mmm.....
....fwf.....
.....f......
....fwf.....
...f..wf....
..f.....f...
.frrrrrrrf..
.frwrrrrrf..
.frrrrrwrf..
.frrrrrrrf..
..fffffff...
............
"""
ICONS["gold"] = """
............
......gg....
.....gwgo...
.....gggo...
..gg..oo.gg.
.gwgo...gwgo
.gggo...gggo
..oogg...oo.
...gwgogg...
...gggwggo..
....oogggo..
......oo....
"""
ICONS["elite"] = """
.g..g..g..g.
.gg.gggg.gg.
.gggggggggg.
..bbbbbbbb..
.bbbbbbbbbb.
.bkkbbbbkkb.
.bkrkbbkrkb.
.bbkkbbkkbb.
..bbbkkbbb..
..bbbbbbbb..
...bkbbkb...
...b.bb.b...
"""
ICONS["shop"] = """
....mmmm....
...m....m...
...m....m...
.oooooooooo.
.oggggggggo.
.ogggwwgggo.
.oggwgggggo.
.ogggwwgggo.
.ogggggwggo.
.ogggwwgggo.
.oggggggggo.
..oooooooo..
"""
ICONS["rest"] = """
.....o......
....oo..o...
...oogo.....
...ogggo....
..oggwgo....
..ogwwggo...
..oggwwgo...
...oggoo....
.mm.oo..mm..
..mmmmmmm...
.mm.mmm.mm..
mm.......mm.
"""
ICONS["relic"] = """
............
............
..gggggggg..
.gmmmmmmmmg.
.gmmmmmmmmg.
gggggggggggg
gmmmmggmmmmg
gmmmgkkgmmmg
gmmmmkkmmmmg
gmmmmmmmmmmg
gggggggggggg
............
"""
ICONS["boss"] = """
............
r..........r
rr.bbbbbb.rr
.rbbbbbbbbr.
..bbbbbbbb..
.bbkkbbkkbb.
.bbkrbbrkbb.
.bbbbbbbbbb.
..bbbkkbbb..
...bbbbbb...
...bkbbkb...
....b..b....
"""
ICONS["up"] = """
.....ww.....
....wwww....
...wwwwww...
..wwwwwwww..
.wwwwwwwwww.
....wwww....
....wwww....
....wwww....
....wwww....
....wwww....
............
............
"""


def Sphere(size, dark, mid, light, shine):
    im = Image.new("RGBA", (size, size))
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            dx, dy = (x - c) / (size / 2), (y - c) / (size / 2)
            r = math.hypot(dx, dy)
            if r <= 1.0:
                lit = -dx * 0.55 - dy * 0.75 + (1 - r) * 0.35
                color = shine if lit > 0.72 else light if lit > 0.25 else mid if lit > -0.35 else dark
                im.putpixel((x, y), color + (255,))
    return im


def Roundel(size, layers):
    """Concentric discs: a list of (radius, color)."""
    im = Image.new("RGBA", (size, size))
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - c, y - c)
            for radius, color in layers:
                if r <= radius:
                    im.putpixel((x, y), color + (255,))
    return im


BALLS = {   # dark, mid, light, shine, visor, plume
    "knight": (Pal.SLATE, Pal.STONE, Pal.FOG, Pal.WHITE, Pal.BLACK, Pal.RED),
    "golem": (Pal.PINE, Pal.PINE, Pal.GREEN, Pal.BONE, Pal.GOLD, Pal.BROWN),
    "imp": (Pal.WINE, Pal.RED, Pal.ORANGE, Pal.GOLD, Pal.BLACK, Pal.WINE),
    "witch": (Pal.DUSK, Pal.VIOLET, Pal.PINK, Pal.WHITE, Pal.TEAL, Pal.BLUE),
}


def BallSheet(name):
    dark, mid, light, shine, visor, plume = BALLS[name]
    size = 13 if name == "golem" else 11
    frames = 16
    sheet = Image.new("RGBA", (16 * frames, 16))
    for f in range(frames):
        angle = f / frames * math.tau
        ball = Sphere(size, dark, mid, light, shine)
        c = (size - 1) / 2
        for y in range(size):
            for x in range(size):
                if ball.getpixel((x, y))[3] == 0:
                    continue
                u = (x - c) * math.cos(angle) + (y - c) * math.sin(angle)
                v = -(x - c) * math.sin(angle) + (y - c) * math.cos(angle)
                if abs(u) < 0.75 and v < -1.2:
                    ball.putpixel((x, y), plume + (255,))
                if -1.2 <= v <= 0.7 and abs(u) < size * 0.36:
                    ball.putpixel((x, y), visor + (255,))
                if name == "knight" and abs(u) < 0.6 and 0.7 < v:
                    ball.putpixel((x, y), visor + (255,))
        sheet.paste(Fit(Outline(ball), (16, 16)), (16 * f, 0))
    return sheet


def FlipperSheet(length):
    """17 angles of the left flipper, a broadsword. Each frame is 96x96 centred on the pivot."""
    frames = []
    scale = 4
    for f in range(17):
        angle = -FLIPPER_REST + (FLIPPER_REST + FLIPPER_UP) * f / 16
        im = Image.new("RGBA", (96, 96))
        for y in range(96):
            for x in range(96):
                dx, dy = x - 47.5, y - 47.5
                u = dx * math.cos(angle) - dy * math.sin(angle)
                v = dx * math.sin(angle) + dy * math.cos(angle)
                t = min(1, max(0, u / length))
                r = 5 - 2 * t
                dist = math.hypot(u - t * length, v)
                if dist > r + 0.4:
                    continue
                if dist > r - 0.8:
                    color = Pal.BLACK
                elif u < 5.5:
                    color = Pal.BROWN
                elif u < 8.5:
                    color = Pal.GOLD
                elif v < -0.4:
                    color = Pal.WHITE if v < -1.5 else Pal.FOG
                else:
                    color = Pal.STONE if v < 1.4 else Pal.SLATE
                if math.hypot(dx, dy) < 3.1:
                    color = Pal.GOLD
                if math.hypot(dx, dy) < 1.6:
                    color = Pal.RED
                im.putpixel((x, y), color + (255,))
        frames.append(im)
    sheet = Image.new("RGBA", (96 * 17, 96))
    for f, im in enumerate(frames):
        sheet.paste(im, (96 * f, 0))
    return sheet


# ------------------------------------------------------------------ backgrounds
ACTS = {
    1: dict(floor=[(38, 36, 58), (42, 39, 63), (35, 33, 54)], seam=(27, 24, 42), wall=Pal.SLATE, wallHi=Pal.STONE,
            wallLo=Pal.DUSK, trim=Pal.FOG, glow=(74, 122, 220)),
    2: dict(floor=[(30, 50, 52), (33, 55, 55), (28, 46, 49)], seam=(20, 34, 40), wall=(40, 92, 78),
            wallHi=(86, 150, 96), wallLo=(24, 56, 58), trim=Pal.GREEN, glow=(64, 200, 184)),
    3: dict(floor=[(52, 32, 66), (57, 35, 71), (47, 29, 61)], seam=(34, 21, 48), wall=(104, 52, 128),
            wallHi=(170, 96, 190), wallLo=(62, 30, 84), trim=Pal.GOLD, glow=(240, 130, 180)),
}


def Shade(color, k):
    return tuple(int(max(0, min(255, c * k))) for c in color)


def TableBackground(act):
    rng = random.Random(act * 77)
    a = ACTS[act]
    im = Image.new("RGB", (TABLE_W, TABLE_H), a["seam"])
    d = ImageDraw.Draw(im)
    for row in range(-2, 19):
        for col in range(COLS):
            x, y = GRID_X + col * CELL, GRID_Y + row * CELL
            base = a["floor"][(col + row) % 2]
            if rng.random() < 0.18:
                base = a["floor"][2]
            d.rectangle((x, y, x + 14, y + 14), fill=base)
            d.line((x, y, x + 14, y), fill=Shade(base, 1.14))
            d.line((x, y, x, y + 14), fill=Shade(base, 1.08))
            roll = rng.random()
            if roll < 0.12:                                          # Cracks
                px, py = x + rng.randint(3, 11), y + rng.randint(2, 6)
                for _ in range(rng.randint(4, 8)):
                    if x <= px <= x + 14 and max(0, y) <= py <= min(y + 14, TABLE_H - 1):
                        im.putpixel((px, py), a["seam"])
                    px += rng.choice((-1, 0, 1))
                    py += 1
            elif roll < 0.18 and act == 2 and 0 <= row < 17:                           # Moss and mushrooms
                for _ in range(12):
                    im.putpixel((x + rng.randint(1, 13), y + rng.randint(1, 13)), (58, 104, 70))
                im.putpixel((x + 7, y + 7), Pal.TEAL)
            elif roll < 0.20 and act == 3 and 0 <= row < 17:                           # Inlaid stars
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    im.putpixel((x + 7 + dx, y + 7 + dy), Pal.GOLD if (dx, dy) == (0, 0) else (120, 84, 90))
            elif roll < 0.17 and act == 1:                           # Bones
                d.line((x + 4, y + 9, x + 9, y + 6), fill=(96, 92, 112))
    px = np.array(im).astype(float)
    # Light falls off towards the edges, and the flipper pit is darker.
    yy, xx = np.mgrid[0:TABLE_H, 0:TABLE_W]
    light = 1.12 - 0.42 * (np.abs(xx - 112) / 112) ** 2.2 - 0.18 * (np.abs(yy - 130) / 190) ** 2
    light[DANGER_Y:] *= 0.72
    light = np.round(light * 14) / 14                                # Banded, to stay pixel art
    px *= light[..., None]
    im = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # Danger line
    for x in range(8, 216, 8):
        d.rectangle((x + 1, DANGER_Y, x + 5, DANGER_Y), fill=Pal.WINE)

    im = im.convert("RGBA")
    return im


def BrickRect(d, x0, y0, x1, y1, a, rng, brick=(12, 6)):
    d.rectangle((x0, y0, x1, y1), fill=a["wallLo"])
    y = y0
    row = 0
    while y <= y1:
        x = x0 - (brick[0] // 2 if row % 2 else 0)
        while x <= x1:
            color = Shade(a["wall"], rng.choice((0.82, 0.9, 1.0, 1.0, 1.06)))
            left, right = max(x0, x), min(x1, x + brick[0] - 2)
            if right >= left:
                bottom = min(y1, y + brick[1] - 2)
                d.rectangle((left, y, right, bottom), fill=color)
                d.line((left, y, right, y), fill=Shade(color, 1.25))
            x += brick[0]
        y += brick[1]
        row += 1


def TableWalls(act):
    """Drawn over the balls: side walls, ceiling, guides, slingshots."""
    rng = random.Random(act * 31)
    a = ACTS[act]
    im = Image.new("RGBA", (TABLE_W, TABLE_H))
    d = ImageDraw.Draw(im)
    BrickRect(d, 0, 0, 7, 319, a, rng, (8, 8))
    BrickRect(d, 216, 0, 223, 319, a, rng, (8, 8))
    d.line((7, 26, 7, 319), fill=Pal.BLACK)
    d.line((216, 26, 216, 319), fill=Pal.BLACK)
    d.line((6, 26, 6, 319), fill=a["wallHi"])
    d.line((217, 26, 217, 319), fill=a["wallHi"])
    BrickRect(d, 0, 0, 223, 24, a, rng)
    d.line((8, 25, 215, 25), fill=a["wallHi"])
    d.line((8, 26, 215, 26), fill=Pal.BLACK)
    for s in (1, -1):
        X = (lambda x: x) if s > 0 else (lambda x: TABLE_W - 1 - x)
        d.polygon([(X(8), 26), (X(27), 26), (X(8), 45)], fill=a["wall"], outline=Pal.BLACK)
        d.line((X(8), 43, X(25), 26), fill=a["wallHi"])
        # Inlane guide
        d.line((X(21), 236, X(21), 250), fill=Pal.BLACK, width=5)
        d.line((X(21), 250, X(60), 272), fill=Pal.BLACK, width=5)
        d.line((X(21), 236, X(21), 250), fill=a["trim"], width=3)
        d.line((X(21), 250, X(60), 272), fill=a["trim"], width=3)
        d.line((X(21), 237, X(21), 250), fill=Pal.WHITE)
        # Slingshot
        d.polygon([(X(41), 224), (X(41), 243), (X(57), 252)], fill=Pal.BLACK)
        d.line([(X(41), 224), (X(41), 243), (X(57), 252), (X(41), 224)], fill=Pal.BLACK, width=5)
        d.line([(X(41), 224), (X(41), 243), (X(57), 252)], fill=a["wallHi"], width=3)
        d.polygon([(X(43), 230), (X(43), 241), (X(52), 246)], fill=a["wall"])
        d.line([(X(41), 224), (X(57), 252)], fill=Pal.RED, width=3)
        for px, py in ((41, 224), (41, 243), (57, 252)):
            d.rectangle((X(px) - 1, py - 1, X(px) + 1, py + 1), fill=Pal.GOLD)
    return im


def SlingFlash():
    im = Image.new("RGBA", (28, 40))
    d = ImageDraw.Draw(im)
    d.line((6, 6, 22, 34), fill=Pal.WHITE, width=5)
    d.line((6, 6, 22, 34), fill=Pal.GOLD, width=2)
    return im


def Door(act, isOpen, boss=False):
    a = ACTS[act]
    im = Image.new("RGBA", (34, 28))
    d = ImageDraw.Draw(im)
    frame = Pal.RED if boss else a["trim"]
    d.rounded_rectangle((1, 1, 32, 40), 9, fill=Pal.BLACK)
    d.rounded_rectangle((2, 2, 31, 40), 9, fill=frame)
    d.rounded_rectangle((5, 5, 28, 40), 7, fill=Pal.BLACK)
    if isOpen:
        glow = Pal.RED if boss else a["glow"]
        for i in range(6):
            d.rounded_rectangle((6 + i, 6 + i * 2, 27 - i, 40), 6, fill=Shade(glow, 0.3 + i * 0.09))
    else:
        d.rounded_rectangle((6, 6, 27, 40), 6, fill=Pal.INK)
        for x in range(8, 28, 5):
            d.line((x, 6, x, 28), fill=Pal.STONE)
            d.line((x + 1, 6, x + 1, 28), fill=Pal.SLATE)
        d.line((6, 15, 27, 15), fill=Pal.STONE)
    for x, y in ((2, 14), (30, 14), (16, 2)):
        d.rectangle((x, y, x + 1, y + 1), fill=Pal.WHITE)
    return im


def Panel():
    rng = random.Random(9)
    im = Image.new("RGB", (PANEL_W, VIEW_H), Pal.INK)
    d = ImageDraw.Draw(im)
    a = dict(wallLo=(20, 17, 31), wall=(33, 28, 49))
    BrickRect(d, 0, 0, PANEL_W - 1, VIEW_H - 1, a, rng, (22, 11))
    d.rectangle((0, 0, PANEL_W - 1, VIEW_H - 1), outline=Pal.BLACK)
    d.rectangle((1, 1, PANEL_W - 2, VIEW_H - 2), outline=Pal.SLATE)
    d.rectangle((2, 2, PANEL_W - 3, VIEW_H - 3), outline=Pal.DUSK)
    for x, y in ((2, 2), (PANEL_W - 5, 2), (2, VIEW_H - 5), (PANEL_W - 5, VIEW_H - 5)):
        d.rectangle((x, y, x + 2, y + 2), fill=Pal.GOLD)
    return im


def TitleScene():
    """Night sky and the wizard's tower."""
    rng = random.Random(4)
    W, H = VIEW_W, VIEW_H
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    bands = [(14, 11, 26), (20, 15, 38), (28, 20, 52), (40, 26, 68), (58, 32, 84), (84, 40, 96), (118, 50, 100)]
    for y in range(H):
        t = y / H * (len(bands) - 1)
        i = int(t)
        for x in range(W):
            pick = i + (1 if (t - i) > [[0.2, 0.7], [0.95, 0.45]][y % 2][x % 2] else 0)
            im.putpixel((x, y), bands[min(pick, len(bands) - 1)])
    for _ in range(110):
        x, y = rng.randrange(W), rng.randrange(200)
        im.putpixel((x, y), rng.choice((Pal.FOG, Pal.STONE, Pal.WHITE)))
    d.ellipse((330, 112, 382, 164), fill=Pal.BONE)                     # Moon, faintly a pinball
    d.ellipse((335, 114, 382, 160), fill=Pal.WHITE)
    for x, y, r in ((348, 130, 5), (364, 144, 4), (356, 152, 2), (368, 124, 3)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=Pal.BONE)
    for base, color, amp in ((262, (32, 20, 50), 26), (284, (22, 15, 36), 18)):
        for x in range(W):
            y = base - amp * abs(math.sin(x * 0.017 + base)) - 6 * abs(math.sin(x * 0.07))
            d.line((x, y, x, H), fill=color)
    # Tower at the left
    a = dict(wallLo=(24, 19, 38), wall=(56, 48, 82))
    BrickRect(d, 34, 92, 88, H, a, rng, (12, 7))
    d.rectangle((28, 84, 94, 98), fill=(70, 60, 100))
    d.line((28, 84, 94, 84), fill=Pal.STONE)
    for x in range(28, 95, 12):
        d.rectangle((x, 76, x + 6, 84), fill=(70, 60, 100))
        d.line((x, 76, x + 6, 76), fill=Pal.STONE)
    d.polygon([(38, 76), (61, 22), (84, 76)], fill=Pal.WINE)
    d.polygon([(61, 22), (84, 76), (66, 76)], fill=(84, 20, 48))
    d.ellipse((57, 14, 65, 22), fill=Pal.GOLD)
    d.point((59, 16), fill=Pal.WHITE)
    for x, y in ((52, 116), (66, 150), (50, 184), (68, 220), (54, 256)):
        d.rounded_rectangle((x, y, x + 8, y + 14), 4, fill=Pal.BLACK)
        d.rounded_rectangle((x + 1, y + 1, x + 7, y + 13), 3, fill=Pal.ORANGE)
        d.rectangle((x + 3, y + 4, x + 5, y + 13), fill=Pal.GOLD)
    d.line((88, 98, 88, H), fill=Pal.BLACK)
    d.line((34, 98, 34, H), fill=Pal.STONE)
    return im


def Save(image, name):
    image.save(OUT + name + ".png")


def Main():
    names = sorted(MONSTERS)
    sheet = Image.new("RGBA", (32, 16 * len(names)))
    regions = []
    for i, name in enumerate(names):
        frame = Fit(Text(MONSTERS[name]), (16, 16))
        sheet.paste(frame, (0, i * 16))
        sheet.paste(Bob(frame), (16, i * 16))
        regions += [f"{name}_0 0 {i * 16} 16 16", f"{name}_1 16 {i * 16} 16 16"]
    Save(sheet, "monsters")
    with open(OUT + "monsters.txt", "w", newline="\n") as f:
        f.write("\n".join(regions))

    names = sorted(ICONS)
    sheet = Image.new("RGBA", (16 * len(names), 16))
    regions = []
    for i, name in enumerate(names):
        sheet.paste(Fit(Text(ICONS[name].replace("G", "g"), mirror=False), (16, 16)), (i * 16, 0))
        regions.append(f"{name} {i * 16} 0 16 16")
    Save(sheet, "icons")
    with open(OUT + "icons.txt", "w", newline="\n") as f:
        f.write("\n".join(regions))

    for name, func in (("gaoler", Gaoler), ("brood", Brood), ("wizard", Wizard)):
        a, b = func(0), func(2)
        sheet = Image.new("RGBA", (a.width * 2, a.height))
        sheet.paste(a, (0, 0))
        sheet.paste(b, (a.width, 0))
        Save(sheet, "boss_" + name)

    for name in SMALL:
        Save(Text(SMALL[name], mirror=False, outline=not name.endswith("empty")), "ui_" + name)
    for name in BALLS:
        Save(BallSheet(name), "ball_" + name)
    Save(FlipperSheet(FLIPPER_LENGTH), "flipper")
    Save(FlipperSheet(FLIPPER_LONG), "flipper_long")
    Save(SlingFlash(), "sling")

    # Bumper: 2 frames (idle, struck). Pillar, keg, chest, pedestal, gargoyle.
    idle = Roundel(20, [(9.5, Pal.BLACK), (8.6, Pal.BLUE), (7, Pal.SKY), (5.6, Pal.DUSK), (3.4, Pal.TEAL), (1.6, Pal.WHITE)])
    lit = Roundel(20, [(10, Pal.WHITE), (8.6, Pal.GOLD), (7, Pal.WHITE), (5.6, Pal.ORANGE), (3.8, Pal.GOLD), (2.2, Pal.WHITE)])
    sheet = Image.new("RGBA", (40, 20))
    sheet.paste(idle, (0, 0))
    sheet.paste(lit, (20, 0))
    Save(sheet, "bumper")
    pillar = Roundel(18, [(8.5, Pal.BLACK), (7.6, Pal.SLATE), (6, Pal.STONE), (4, Pal.FOG), (2.4, Pal.STONE)])
    Save(pillar, "pillar")
    Save(Fit(Text("""
..mmmm
.moooo
ffffff
mooooo
moorrr
morrrr
morrrr
moorrr
mooooo
ffffff
.moooo
..mmmm
"""), (16, 16)), "keg")
    Save(Fit(Text("""
..ggggg
.gmmmmm
gmmoooo
gmmmmmm
ggggggg
gmmmmgk
gmmmmgk
gmmmmmg
gmmmmmm
ggggggg
"""), (16, 16)), "chest")
    Save(Fit(Text("""
..fffffff
.fttttttt
.sttttttt
..sssssss
....stttt
....stttt
...sttttt
..sssssss
"""), (24, 16)), "pedestal")
    Save(Fit(Text(ICONS["gargoyle"], mirror=False), (16, 16)), "gargoyle")

    for act in ACTS:
        Save(TableBackground(act), f"floor{act}")
        Save(TableWalls(act), f"walls{act}")
        Save(Door(act, False), f"door{act}")
        Save(Door(act, True), f"door{act}_open")
        Save(Door(act, True, True), f"door{act}_boss")
    Save(Panel(), "panel")
    Save(TitleScene(), "title")
    icon = Image.open(OUT + "ball_knight.png").crop((0, 0, 16, 16)).resize((64, 64), Image.NEAREST)
    Save(icon, "icon")


if __name__ == "__main__":
    Main()
