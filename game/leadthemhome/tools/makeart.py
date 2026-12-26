"""Draws every sprite in the game and packs them into game/leadthemhome/art/sheet.png + sheet.map (engine SpriteSheet format).

Only needed when changing the art: python game/leadthemhome/tools/makeart.py (from the repo root, needs pygame-ce).
"""
import math
import random

import pygame

PALETTE = {
    "K": (13, 14, 28), "N": (27, 35, 64), "B": (44, 62, 102), "T": (63, 107, 125), "S": (127, 166, 163),
    "W": (242, 234, 208), "w": (196, 186, 168), "Y": (255, 211, 122), "O": (232, 137, 74), "R": (181, 51, 58),
    "D": (92, 42, 53), "G": (138, 127, 134), "g": (90, 85, 102), "h": (58, 55, 76), "L": (176, 122, 74),
    "l": (107, 69, 48), "V": (143, 209, 106), "v": (63, 111, 74), "P": (199, 182, 232), "p": (122, 106, 163),
}
sprites = {}


def Ascii(name, art, extra=None):
    rows = [row for row in art.strip("\n").split("\n")]
    surface = pygame.Surface((max(len(r) for r in rows), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char not in ". ":
                surface.set_at((x, y), PALETTE[char])
    sprites[name] = surface
    return surface


def Blank(name, width, height):
    sprites[name] = pygame.Surface((width, height), pygame.SRCALPHA)
    return sprites[name]


def Outline(surface, color=PALETTE["K"]):
    """1px outline around the shape. Grows the surface by 1 on every side."""
    out = pygame.Surface((surface.get_width() + 2, surface.get_height() + 2), pygame.SRCALPHA)
    mask = pygame.mask.from_surface(surface)
    silhouette = mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
    for offset in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(silhouette, offset)
    out.blit(surface, (1, 1))
    return out


# ---------------------------------------------------------------- ships
Ascii("skiff", """
.........l........
.........lRR......
.........l........
.......WWlW.......
......WWWlWW......
.....WWWWlWWW.....
.....WWWWlWWWW....
....WWWWWlWWWWW...
....wWWWWlWWWWW...
...wwwWWWlwWWWWW..
...wwwwwwlwwwwww..
.........l........
.l.......l......ll
.lLLLLLLLLLLLLLLL.
..LLLlLLLLlLLLLl..
..lLLLLLLLLLLLl...
...lllllllllll....
""")
Ascii("steamer", """
.......hhhh...........
.......RRRR...........
.......WWWW...........
.......RRRR....l......
.......RRRR....l......
....WWWWWWWWW..l......
....WNNWNNWNW..l......
....WNNWNNWNW..l......
....WWWWWWWWWw.l......
.wwwwwwwwwwwwwwl....w.
.w.w.w.w.w.w.w.w.w.ww.
RRRRRRRRRRRRRRRRRRRRRR
BBBBBBBBBBBBBBBBBBBBB.
.BBKBBBKBBBKBBBKBBBB..
.NBBBBBBBBBBBBBBBBBN..
..NNNNNNNNNNNNNNNNN...
""")
Ascii("clipper", """
......l......l........
......lYY....lYY......
....SSlS...SSlS.......
...SSSlSS.SSSlSS......
...SSSlSS.SSSlSSS.....
..TSSSlSS.SSSlSSSS....
..TTSSlSS.TSSlSSSSS...
......l......l.....S..
..TSSSlSSSSSSlSSSS..S.
.TTSSSlSSTSSSlSSSSS..l
.TTTSSlTSTTSSlTSSSS.l.
......l......l....ll..
W.....l......l...l....
WWWWWWWWWWWWWWWWWWW...
.hhhhhhhhhhhhhhhhh....
..hhghhhghhhghhhh.....
...hhhhhhhhhhhhh......
""")
Ascii("plague", """
.........h........
......v..hv.......
.....vv.vhvv......
....vvvvvh.vv.....
....vVvvvhvvvv....
...vvVv.vhvvVvv...
...vv.vvvhvvVv.v..
..vvvvvvvh.vvvvv..
..vv.vvvvhvv.vvv..
...v..vv.hv..vv...
......v..h...v....
.g.......h......gg
.ghhhhhhhhhhhhhhh.
..hhhvhhhhvhhhhh..
..KhhhhhVhhhhhK...
...KKKKKKKKKKK....
""")
Ascii("rowboat", """
......WW........
......WW........
.....BBBB..l....
.....BBBBll.....
....lBBBB.......
.l..lBBB.......l
.lLLLlLLLLLLLLl.
..LLlLLLLLLLLl..
...llllllllll...
""")

# ---------------------------------------------------------------- husk (a drowned sailor)
Ascii("husk_0", """
....TTTT....
...TTTTTT...
...TKTTKT...
...TTTTTT.T.
.T..TKKT..T.
.TT.TTTT.TT.
..TTBTTBTT..
...BTBBTB...
...BBBBBB...
""")
Ascii("husk_1", """
.T..TTTT..T.
.T.TTTTTT.T.
.T.TKTTKT.T.
.TTTTTTTTTT.
..T.TKKT.T..
...TTKKTT...
...BTTTTB...
...BTBBTB...
....BBBB....
""")

# ---------------------------------------------------------------- moth
Ascii("moth_0", """
.PP..........PP.
PPPPP......PPPPP
PpYpPP.ww.PPpYpP
PPpPPPPwwPPPPpPP
.PPPPPpwwpPPPPP.
..ppPppwwppPpp..
...pppp ww.pppp.
....pp.ww.pp....
.......ww.......
""".replace("p ww.pppp.", "p.ww.pppp.").replace(".pppp.\n....pp", ".ppp..\n....pp"))
Ascii("moth_1", """
................
...PP......PP...
..PPPP.ww.PPPP..
..PYpPPwwPPpYP..
..PPpPPwwPPpPP..
...pPppwwppPp...
...pppp.wwppp...
....pp.ww.pp....
.......ww.......
""".replace("pppp.wwppp", "ppp.ww.ppp"))
Ascii("moth_2", """
.......ww.......
.....p.ww.p.....
....pP.ww.Pp....
....PPPwwPPP....
....PYpwwpYP....
....PPpwwpPP....
....Ppp.ww.pP...
.....p.ww.p.....
.......ww.......
""".replace("....Ppp.ww.pP...", "....Pp.ww.pP...."))

# ---------------------------------------------------------------- siren: a lure with something under it
Ascii("siren_0", """
......PPPP......
.....PPPPPP.....
....PPWWWWPP....
....PWKWWKWP....
....PWWWWWWP....
...PPWWKKWWPP...
...PP.WWWW.PP...
...P.WWWWWW.PP..
..PP.WPWWPW..P..
..P..WWWWWW..PP.
..PP.WPWWPW.PP..
.p.P.TWWWWT.P...
...p.TTTTTT..p..
.....STTTTS.....
....SSSTTSSS....
""")
Ascii("siren_1", """
......PPPP......
.....PPPPPP.....
....PPSSSSPP....
....PKKSSKKP....
....PSKSSKSP....
...PPKKKKKKPP...
..PP.KWKWKK..PP.
.PP.SKKKKKKS.PP.
.P..SPKWKWPS..P.
PP.S.SKKKKS.S.PP
.P.S.SSSSSS.S.P.
.p.S.TSSSST.S.p.
.....TTTTTT.....
.....STTTTS.....
....SSSTTSSS....
""")


# The drowned are pale, and everything that moves gets an outline so it stands out on the water.
for name in ("husk_0", "husk_1"):
    pixels = pygame.PixelArray(sprites[name])
    for old, new in (("T", "S"), ("B", "T")):
        pixels.replace(sprites[name].map_rgb(PALETTE[old]), sprites[name].map_rgb(PALETTE[new]))
    pixels.close()
for name in list(sprites):
    sprites[name] = Outline(sprites[name])


# ---------------------------------------------------------------- reefs
def Reef(name, width, height, seed):
    rng = random.Random(seed)
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    base = height - 3
    # Overlapping spires, back to front.
    for i in range(rng.randint(3, 4) + width // 14):
        t = rng.uniform(-1, 1)
        cx = width / 2 + t * (width / 2 - 6)
        tall = (height - 5) * (1 - abs(t) * 0.55) * rng.uniform(0.75, 1)
        half = rng.uniform(4, 6.5)
        bottom = base - rng.randint(0, 2)
        lean = rng.uniform(-2.5, 2.5)
        top = (cx + lean, bottom - tall)
        pygame.draw.polygon(surface, PALETTE["h"], [(cx - half, bottom), top, (cx + half, bottom)])
        pygame.draw.polygon(surface, PALETTE["g"], [(cx - half + 1, bottom), top, (cx + half * 0.25, bottom)])
        pygame.draw.polygon(surface, PALETTE["G"], [(cx - half + 1, bottom - tall * 0.25), top, (cx - half * 0.2, bottom - tall * 0.4)])
        surface.set_at((int(top[0]), max(0, int(top[1]))), PALETTE["w"])
    out = Outline(surface)
    # Foam at the waterline.
    for x in range(2, out.get_width() - 2):
        dx = (x - out.get_width() / 2) / (out.get_width() / 2)
        y = int(base - 1 + 3 * math.sqrt(max(0, 1 - dx * dx)))
        if rng.random() < 0.8:
            out.set_at((x, min(out.get_height() - 1, y)), PALETTE["S"] if rng.random() < 0.6 else PALETTE["W"])
    sprites[name] = out


Reef("reef_0", 24, 20, 3)
Reef("reef_1", 30, 24, 8)
Reef("reef_2", 20, 17, 12)
Reef("reef_3", 34, 21, 21)


# ---------------------------------------------------------------- the lighthouse on its rock
def Lighthouse():
    surface = Blank("lighthouse", 84, 96)
    rng = random.Random(4)
    cx = 42
    # Rock
    for layer, (rx, ry, y, color) in enumerate(((39, 13, 80, "h"), (36, 11, 77, "g"), (30, 8, 74, "G"))):
        points = []
        for i in range(26):
            a = i / 26 * math.tau
            k = rng.uniform(0.86, 1.05)
            points.append((cx + math.cos(a) * rx * k, y + math.sin(a) * ry * k))
        pygame.draw.polygon(surface, PALETTE[color], points)
    for i in range(26):  # Cracks and scrub
        x, y = cx + rng.randint(-27, 27), 74 + rng.randint(-5, 6)
        pygame.draw.line(surface, PALETTE[rng.choice("ghhv")], (x, y), (x + rng.randint(1, 3), y))
    # Jetties
    for side in (-1, 1):
        x0 = cx + side * 22
        for i in range(17):
            x = x0 + side * i
            pygame.draw.line(surface, PALETTE["L" if i % 3 else "l"], (x, 81), (x, 84))
            surface.set_at((x, 85), PALETTE["l"])
        for i in (5, 11, 16):
            pygame.draw.line(surface, PALETTE["l"], (x0 + side * i, 85), (x0 + side * i, 89))
    # Cottage
    pygame.draw.rect(surface, PALETTE["w"], (cx + 9, 62, 17, 11))
    pygame.draw.rect(surface, PALETTE["W"], (cx + 9, 62, 11, 11))
    pygame.draw.polygon(surface, PALETTE["D"], [(cx + 7, 62), (cx + 11, 55), (cx + 25, 55), (cx + 28, 62)])
    pygame.draw.polygon(surface, PALETTE["R"], [(cx + 7, 61), (cx + 11, 55), (cx + 20, 55), (cx + 21, 61)])
    pygame.draw.rect(surface, PALETTE["Y"], (cx + 12, 65, 4, 4))
    pygame.draw.rect(surface, PALETTE["l"], (cx + 21, 65, 3, 8))
    pygame.draw.rect(surface, PALETTE["g"], (cx + 22, 50, 3, 6))
    # Tower: tapering, striped, shaded from the left
    top, bottom = 25, 76
    for y in range(top, bottom):
        t = (y - top) / (bottom - top)
        half = 6 + t * 4.5
        band = int(t * 5)
        light, dark = ("W", "w") if band % 2 == 0 else ("R", "D")
        for x in range(int(cx - half), int(cx + half) + 1):
            k = (x - (cx - half)) / (2 * half)
            color = PALETTE[light] if k < 0.62 else PALETTE[dark]
            if k > 0.9:
                color = PALETTE["g" if light == "W" else "D"]
            surface.set_at((x, y), color)
    for y, dx in ((36, -1), (48, 1), (60, -1)):
        pygame.draw.rect(surface, PALETTE["K"], (cx + dx - 1, y, 3, 4))
    pygame.draw.rect(surface, PALETTE["l"], (cx - 3, 69, 6, 8))
    pygame.draw.rect(surface, PALETTE["K"], (cx - 2, 70, 4, 7))
    # Gallery, lamp room, roof
    pygame.draw.rect(surface, PALETTE["K"], (cx - 10, 24, 21, 3))
    pygame.draw.rect(surface, PALETTE["g"], (cx - 10, 23, 21, 2))
    for x in range(cx - 10, cx + 11, 4):
        pygame.draw.line(surface, PALETTE["g"], (x, 19), (x, 23))
    pygame.draw.line(surface, PALETTE["g"], (cx - 10, 19), (cx + 10, 19))
    pygame.draw.rect(surface, PALETTE["Y"], (cx - 5, 12, 11, 11))
    pygame.draw.rect(surface, PALETTE["W"], (cx - 2, 14, 5, 7))
    for x in (cx - 6, cx - 3, cx + 3, cx + 6):
        pygame.draw.line(surface, PALETTE["K"], (x, 11), (x, 23))
    pygame.draw.polygon(surface, PALETTE["D"], [(cx - 8, 11), (cx, 3), (cx + 8, 11)])
    pygame.draw.polygon(surface, PALETTE["R"], [(cx - 7, 10), (cx, 3), (cx + 1, 10)])
    pygame.draw.line(surface, PALETTE["K"], (cx, 0), (cx, 3))
    sprites["lighthouse"] = Outline(surface)


Lighthouse()


# ---------------------------------------------------------------- leviathan
def LeviathanEye(name, openness, dead=False):
    surface = pygame.Surface((44, 30), pygame.SRCALPHA)
    rng = random.Random(9)
    pygame.draw.ellipse(surface, PALETTE["N"], (0, 2, 44, 27))
    pygame.draw.ellipse(surface, PALETTE["B"], (3, 3, 38, 22))
    for i in range(46):  # Skin
        a, r = rng.uniform(0, math.tau), rng.uniform(0.72, 0.98)
        surface.set_at((int(22 + math.cos(a) * 20 * r), int(15 + math.sin(a) * 12 * r)), PALETTE[rng.choice("NTT")])
    if dead:
        pygame.draw.ellipse(surface, PALETTE["K"], (9, 10, 26, 10))
        for x in range(11, 34, 4):
            pygame.draw.line(surface, PALETTE["D"], (x, 9), (x + 2, 20))
    elif openness <= 0:
        pygame.draw.ellipse(surface, PALETTE["N"], (7, 7, 30, 13))
        pygame.draw.lines(surface, PALETTE["K"], False, [(6, 18), (12, 16), (22, 15), (32, 16), (38, 18)], 2)
        for x in (12, 18, 26, 32):  # Creases in the lid
            pygame.draw.line(surface, PALETTE["B"], (x, 13), (22 + (x - 22) * 0.7, 9))
    else:
        h = max(3, int(18 * openness))
        lid = pygame.Rect(0, 0, 32, h)
        lid.center = (22, 15)
        pygame.draw.ellipse(surface, PALETTE["K"], lid.inflate(3, 3))
        pygame.draw.ellipse(surface, PALETTE["Y"], lid)
        inner = pygame.Surface((44, 30), pygame.SRCALPHA)
        pygame.draw.circle(inner, PALETTE["O"], (22, 15), 9)
        pygame.draw.circle(inner, PALETTE["R"], (22, 15), 7, 1)
        pygame.draw.ellipse(inner, PALETTE["K"], (20, 7, 5, 16))
        mask = pygame.Surface((44, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(mask, (255, 255, 255), lid)
        inner.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        surface.blit(inner, (0, 0))
    sprites[name] = Outline(surface)


LeviathanEye("eye_0", 0)
LeviathanEye("eye_1", 0.4)
LeviathanEye("eye_2", 0.72)
LeviathanEye("eye_3", 1)
LeviathanEye("eye_dead", 0, True)


def Tentacle(name, phase):
    surface = pygame.Surface((26, 46), pygame.SRCALPHA)
    for i in range(43):
        t = i / 42
        x = 13 + math.sin(t * 4.2 + phase) * 6 * t
        y = 43 - i
        r = 5.5 * (1 - t) + 1.2
        pygame.draw.circle(surface, PALETTE["N"], (x, y), r)
    for i in range(43):
        t = i / 42
        x = 13 + math.sin(t * 4.2 + phase) * 6 * t
        y = 43 - i
        r = 5.5 * (1 - t) + 1.2
        pygame.draw.circle(surface, PALETTE["B"], (x - 1, y), max(1, r - 1.6))
        if i % 5 == 0:
            pygame.draw.circle(surface, PALETTE["S"], (x + r * 0.45, y), max(1, r * 0.3))
    sprites[name] = Outline(surface)


for frame in ("eye_0", "eye_1", "eye_2", "eye_3", "eye_dead"):
    sprites[frame.replace("eye", "heart")] = pygame.transform.scale2x(sprites[frame])
sprites["spit_0"] = Outline(Ascii("spit_0", """
...VV...
..VVVV..
.vVVWWV.
.vVVWWVV
vvVVVVVV
vvvVVVVv
.vvvvvv.
..vvvv..
"""))

for i in range(4):
    Tentacle(f"tentacle_{i}", i / 4 * math.tau)

# ---------------------------------------------------------------- UI
Ascii("hope_1", """
....O....
....OO...
...OYO...
..OYYOO..
..OYWYO..
.OYWWYYO.
.OYWWWYO.
..OYWYO..
...www...
...www...
...www...
""")
Ascii("hope_0", """
....g....
....g....
.........
.........
.........
.........
....h....
....h....
...ggg...
...ggg...
...ggg...
""")
Ascii("soul", """
...WW...
..WWWW..
..WKWK..
..WWWW..
.WWWWWW.
.wWWWWw.
..wWWw..
...ww...
""")
Ascii("moon", """
..WWW..
.WWWwW.
WWwWWWW
WWWWWwW
WwWWWWW
.WWWwW.
..WWW..
""")
Ascii("sun", """
....Y....
.Y.....Y.
...YYY...
..YWWWY..
Y.YWWWY.Y
..YWWWY..
...YYY...
.Y.....Y.
....Y....
""")
Ascii("cursor", """
...W...
.......
.......
W..Y..W
.......
.......
...W...
""")
Ascii("pointer", """
W.......
WW......
WYW.....
WYYW....
WYYYW...
WYYYYW..
WYYWWWW.
WYWYW...
WW.WYW..
W..WYW..
....W...
""")


def Panel(name, width, height, fill, border):
    surface = Blank(name, width, height)
    surface.fill(PALETTE["K"])
    pygame.draw.rect(surface, border, (1, 1, width - 2, height - 2), 1)
    pygame.draw.rect(surface, fill, (2, 2, width - 4, height - 4))
    for x, y in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        surface.set_at((x, y), (0, 0, 0, 0))
    for x, y in ((1, 1), (width - 2, 1), (1, height - 2), (width - 2, height - 2)):
        surface.set_at((x, y), PALETTE["K"])
    return surface


Panel("button", 110, 17, PALETTE["N"], PALETTE["T"])
Panel("smallbutton", 72, 17, PALETTE["N"], PALETTE["T"])
Panel("card", 104, 122, PALETTE["N"], PALETTE["T"])
Panel("panel", 190, 150, (18, 23, 44), PALETTE["T"])


# ---------------------------------------------------------------- upgrade icons, 24x24
def Icon(name):
    return Blank("icon_" + name, 24, 24)


def C(char):
    return PALETTE[char]


s = Icon("lens")
pygame.draw.ellipse(s, C("T"), (5, 1, 14, 22)); pygame.draw.ellipse(s, C("S"), (7, 3, 10, 18))
pygame.draw.ellipse(s, C("W"), (9, 5, 4, 9)); pygame.draw.line(s, C("Y"), (0, 12), (4, 12)); pygame.draw.line(s, C("Y"), (19, 12), (23, 7)); pygame.draw.line(s, C("Y"), (19, 12), (23, 17)); pygame.draw.line(s, C("Y"), (19, 12), (23, 12))
s = Icon("wick")
s.blit(pygame.transform.scale(sprites["hope_1"], (18, 22)), (3, 1))
s = Icon("tank")
pygame.draw.rect(s, C("L"), (5, 4, 14, 17)); pygame.draw.rect(s, C("l"), (14, 4, 5, 17))
for y in (4, 11, 19):
    pygame.draw.rect(s, C("g"), (4, y, 16, 2))
pygame.draw.circle(s, C("Y"), (11, 15), 2)
s = Icon("oil")
pygame.draw.polygon(s, C("O"), [(12, 1), (19, 14), (5, 14)]); pygame.draw.circle(s, C("O"), (12, 15), 7); pygame.draw.circle(s, C("Y"), (11, 15), 4); pygame.draw.circle(s, C("W"), (10, 13), 1)
s = Icon("sail")
pygame.draw.line(s, C("l"), (10, 1), (10, 22), 2); pygame.draw.polygon(s, C("W"), [(12, 2), (22, 14), (12, 17)]); pygame.draw.polygon(s, C("w"), [(9, 5), (3, 16), (9, 17)])
for y in (4, 9): pygame.draw.line(s, C("S"), (0, y), (4, y))
s = Icon("hull")
pygame.draw.polygon(s, C("g"), [(1, 8), (22, 8), (18, 20), (5, 20)]); pygame.draw.polygon(s, C("G"), [(1, 8), (22, 8), (21, 12), (2, 12)])
for x in (5, 9, 13, 17): s.set_at((x, 10), C("W")); s.set_at((x + 1, 16), C("h"))
s = Icon("bell")
pygame.draw.circle(s, C("L"), (12, 9), 6); pygame.draw.polygon(s, C("L"), [(6, 9), (18, 9), (21, 18), (3, 18)]); pygame.draw.polygon(s, C("Y"), [(8, 7), (11, 5), (9, 17), (5, 17)]); pygame.draw.circle(s, C("l"), (12, 20), 2); pygame.draw.line(s, C("l"), (12, 0), (12, 3), 2)
s = Icon("flare")
pygame.draw.line(s, C("R"), (3, 21), (12, 12), 4); pygame.draw.line(s, C("W"), (8, 16), (10, 14), 4); pygame.draw.circle(s, C("O"), (15, 9), 6); pygame.draw.circle(s, C("Y"), (15, 9), 4); pygame.draw.circle(s, C("W"), (15, 9), 2)
for a in range(0, 360, 45): s.set_at((int(15 + math.cos(math.radians(a)) * 8), int(9 + math.sin(math.radians(a)) * 8)), C("Y"))
s = Icon("salt")
pygame.draw.circle(s, C("W"), (12, 12), 10, 2); pygame.draw.circle(s, C("S"), (12, 12), 6, 1)
pygame.draw.line(s, C("W"), (12, 4), (12, 20)); pygame.draw.line(s, C("W"), (4, 12), (20, 12))
s = Icon("hope")
for x in (1, 8, 15): s.blit(sprites["hope_1"], (x, 3 if x == 8 else 9))
s = Icon("ember")
for x, y, r in ((12, 12, 5), (5, 6, 2), (19, 5, 2), (4, 18, 2), (20, 18, 3)):
    pygame.draw.circle(s, C("R"), (x, y), r + 1); pygame.draw.circle(s, C("O"), (x, y), r); pygame.draw.circle(s, C("Y"), (x, y), max(1, r - 2))
s = Icon("charts")
pygame.draw.rect(s, C("w"), (2, 4, 20, 16)); pygame.draw.rect(s, C("W"), (2, 4, 14, 16))
for p in ((5, 16), (8, 13), (11, 14), (14, 10)): pygame.draw.circle(s, C("B"), p, 1)
pygame.draw.line(s, C("R"), (16, 6), (20, 10)); pygame.draw.line(s, C("R"), (20, 6), (16, 10))
for name in [n for n in sprites if n.startswith("icon_")]:
    sprites[name] = Outline(sprites[name])


# ---------------------------------------------------------------- separate files
def Sea(size=256):
    """Tiling water in a few flat shades. Built from waves with whole periods so it wraps."""
    rng = random.Random(11)
    waves = []
    for i in range(16):
        kx, ky = rng.randint(-5, 5), rng.randint(3, 12)
        waves.append((kx, ky, rng.uniform(0, math.tau), 1 / (2 + abs(ky) * 0.35)))
    shades = [(58, 104, 140), (68, 120, 152), (84, 140, 166), (118, 172, 184)]
    surface = pygame.Surface((size, size))
    values = [[sum(a * math.sin((x * kx + y * ky) / size * math.tau + p) for kx, ky, p, a in waves)
               for x in range(size)] for y in range(size)]
    ordered = sorted(v for row in values for v in row)
    cuts = [ordered[int(len(ordered) * q)] for q in (0.42, 0.78, 0.95)]
    for y in range(size):
        for x in range(size):
            surface.set_at((x, y), shades[sum(values[y][x] > c for c in cuts)])
    pygame.image.save(surface, "game/leadthemhome/art/sea.png")


def Title():
    """The logo is a rasterised system serif, roughened up."""
    font = pygame.font.SysFont("georgia", 40, True)
    lines = [font.render(t, False, C("W")) for t in ("LEAD THEM", "HOME")]
    width = max(l.get_width() for l in lines) + 8
    surface = pygame.Surface((width, 84), pygame.SRCALPHA)
    rng = random.Random(2)
    for i, line in enumerate(lines):
        pos = ((width - line.get_width()) // 2, i * 36 - 2)
        shadow = pygame.mask.from_surface(line).to_surface(setcolor=C("O"), unsetcolor=(0, 0, 0, 0))
        surface.blit(shadow, (pos[0] + 1, pos[1] + 1))
        surface.blit(line, pos)
    for i in range(900):  # Salt wear
        x, y = rng.randrange(width), rng.randrange(84)
        if surface.get_at((x, y))[3] and rng.random() < 0.35:
            surface.set_at((x, y), C("w"))
    surface = Outline(surface)
    surface = surface.subsurface(surface.get_bounding_rect()).copy()
    pygame.image.save(surface, "game/leadthemhome/art/title.png")


def Pack():
    width, x, y, rowHeight, places = 256, 0, 0, 0, {}
    for name, sprite in sorted(sprites.items(), key=lambda kv: -kv[1].get_height()):
        if x + sprite.get_width() > width:
            x, y, rowHeight = 0, y + rowHeight + 1, 0
        places[name] = (x, y)
        rowHeight = max(rowHeight, sprite.get_height())
        x += sprite.get_width() + 1
    sheet = pygame.Surface((width, y + rowHeight), pygame.SRCALPHA)
    lines = []
    for name, (px, py) in sorted(places.items()):
        sheet.blit(sprites[name], (px, py))
        lines.append(f"{name} {px} {py} {sprites[name].get_width()} {sprites[name].get_height()}")
    pygame.image.save(sheet, "game/leadthemhome/art/sheet.png")
    with open("game/leadthemhome/art/sheet.map", "w") as file:
        file.write("\n".join(lines))


if __name__ == "__main__":
    pygame.init()
    Sea()
    Title()
    Pack()
    icon = pygame.Surface((32, 32), pygame.SRCALPHA)
    icon.fill(C("N"))
    icon.blit(sprites["lighthouse"].subsurface((26, 0, 34, 32)), (-1, 1))
    pygame.image.save(icon, "game/leadthemhome/art/icon.png")
