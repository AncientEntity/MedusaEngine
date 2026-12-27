"""The game's own lettering. Each glyph is rows from the top, split by /, so it needs no font file and stays sharp."""
import pygame

_GLYPHS = """
A .###./#...#/#...#/#####/#...#/#...#/#...#
B ####./#...#/#...#/####./#...#/#...#/####.
C .####/#..../#..../#..../#..../#..../.####
D ####./#...#/#...#/#...#/#...#/#...#/####.
E #####/#..../#..../####./#..../#..../#####
F #####/#..../#..../####./#..../#..../#....
G .####/#..../#..../#..##/#...#/#...#/.####
H #...#/#...#/#...#/#####/#...#/#...#/#...#
I ###/.#./.#./.#./.#./.#./###
J ..###/...#./...#./...#./...#./#..#./.##..
K #...#/#..#./#.#../##.../#.#../#..#./#...#
L #..../#..../#..../#..../#..../#..../#####
M #...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#
N #...#/##..#/##..#/#.#.#/#..##/#..##/#...#
O .###./#...#/#...#/#...#/#...#/#...#/.###.
P ####./#...#/#...#/####./#..../#..../#....
Q .###./#...#/#...#/#...#/#.#.#/#..#./.##.#
R ####./#...#/#...#/####./#.#../#..#./#...#
S .####/#..../#..../.###./....#/....#/####.
T #####/..#../..#../..#../..#../..#../..#..
U #...#/#...#/#...#/#...#/#...#/#...#/.###.
V #...#/#...#/#...#/#...#/.#.#./.#.#./..#..
W #...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#
X #...#/#...#/.#.#./..#../.#.#./#...#/#...#
Y #...#/#...#/.#.#./..#../..#../..#../..#..
Z #####/....#/...#./..#../.#.../#..../#####
a ...../...../.###./....#/.####/#...#/.####
b #..../#..../####./#...#/#...#/#...#/####.
c ..../..../.###/#.../#.../#.../.###
d ....#/....#/.####/#...#/#...#/#...#/.####
e ...../...../.###./#...#/#####/#..../.####
f ..##/.#../####/.#../.#../.#../.#..
g ...../...../.####/#...#/#...#/#...#/.####/....#/.###.
h #..../#..../####./#...#/#...#/#...#/#...#
i #/./#/#/#/#/#
j ..#/.../..#/..#/..#/..#/..#/..#/##.
k #.../#.../#..#/#.#./##../#.#./#..#
l #./#./#./#./#./#./.#
m ...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#
n ...../...../####./#...#/#...#/#...#/#...#
o ...../...../.###./#...#/#...#/#...#/.###.
p ...../...../####./#...#/#...#/#...#/####./#..../#....
q ...../...../.####/#...#/#...#/#...#/.####/....#/....#
r ..../..../#.##/##../#.../#.../#...
s ..../..../.###/#.../.##./...#/###.
t .#../.#../####/.#../.#../.#../..##
u ...../...../#...#/#...#/#...#/#...#/.####
v ...../...../#...#/#...#/#...#/.#.#./..#..
w ...../...../#...#/#.#.#/#.#.#/#.#.#/.#.#.
x ...../...../#...#/.#.#./..#../.#.#./#...#
y ...../...../#...#/#...#/#...#/#...#/.####/....#/.###.
z ..../..../####/...#/.##./#.../####
0 .###./#...#/#..##/#.#.#/##..#/#...#/.###.
1 .#./##./.#./.#./.#./.#./###
2 .###./#...#/....#/...#./..#../.#.../#####
3 ####./....#/....#/.###./....#/....#/####.
4 #...#/#...#/#...#/#####/....#/....#/....#
5 #####/#..../####./....#/....#/#...#/.###.
6 .###./#..../#..../####./#...#/#...#/.###.
7 #####/....#/...#./..#../..#../..#../..#..
8 .###./#...#/#...#/.###./#...#/#...#/.###.
9 .###./#...#/#...#/.####/....#/....#/.###.
. ./././././#/#
, ../../../../../.#/.#/#.
! #/#/#/#/#/./#
? .###./#...#/....#/...#./..#../...../..#..
' #/#/.
" #.#/#.#/...
: ././#/././#/.
; ../../.#/../../.#/.#/#.
- .../.../.../###/.../.../...
+ ...../..#../..#../#####/..#../..#../.....
/ ...#/...#/..#./..#./.#../.#../#...
( .#/#./#./#./#./#./.#
) #./.#/.#/.#/.#/.#/#.
& .##../#..#./#..#./.##../#.#.#/#..#./.##.#
% ##..#/##..#/...#./..#../.#.../#..##/#..##
* ...../#.#.#/.###./#####/.###./#.#.#/.....
> #.../.#../..#./...#/..#./.#../#...
< ...#/..#./.#../#.../.#../..#./...#
_ ...../...../...../...../...../...../#####
= ..../..../####/..../####/..../....
"""

LINE = 11  # Pixels from one line to the next, at scale 1


def _Parse():
    glyphs = {" ": (3, [])}
    for line in _GLYPHS.strip().split("\n"):
        char, rows = line[0], line[2:].split("/") if line[0] != "/" else line[2:].split("/")
        glyphs[char] = (max(len(row) for row in rows), [(x, y) for y, row in enumerate(rows) for x, dot in enumerate(row) if dot == "#"])
    return glyphs


_glyphs = _Parse()
_cache = {}


def Width(text, scale=1):
    return max(0, sum(_glyphs.get(c, _glyphs["?"])[0] + 1 for c in text) - 1) * scale


def Wrap(text, width, scale=1):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            if line and Width(line + " " + word, scale) > width:
                lines.append(line)
                line = word
            else:
                line = line + " " + word if line else word
        lines.append(line)
    return lines


def Render(text, colour, scale=1, shadow=None):
    key = (text, colour, scale, shadow)
    surface = _cache.get(key)
    if surface:
        return surface
    if len(_cache) > 1200:
        _cache.clear()
    surface = pygame.Surface((Width(text) + 2, 11), pygame.SRCALPHA)
    for offset, tone in ((1, shadow), (0, colour)):
        if tone is None:
            continue
        x = offset
        for char in text:
            width, dots = _glyphs.get(char, _glyphs["?"])
            for dx, dy in dots:
                surface.set_at((x + dx, offset + dy), tone)
            x += width + 1
    if scale != 1:
        surface = pygame.transform.scale(surface, (surface.get_width() * scale, surface.get_height() * scale))
    surface = surface.convert_alpha()
    _cache[key] = surface
    return surface


def Draw(target, text, x, y, colour, scale=1, align="left", shadow=None):
    if not text:
        return
    if align == "center":
        x -= Width(text, scale) // 2
    elif align == "right":
        x -= Width(text, scale)
    target.blit(Render(text, colour, scale, shadow), (round(x), round(y)))


def DrawWrapped(target, text, x, y, width, colour, scale=1, align="left", shadow=None, letters=None, spacing=LINE):
    """letters limits how much is shown, for text that types itself out. Returns the y after the last line."""
    for line in Wrap(text, width, scale):
        shown = line if letters is None else line[:max(0, letters)]
        if align == "center":  # Placed by the whole line, so that it doesn't slide about while being typed
            Draw(target, shown, x - Width(line, scale) // 2, y, colour, scale, "left", shadow)
        else:
            Draw(target, shown, x, y, colour, scale, align, shadow)
        if letters is not None:
            letters -= len(line) + 1
        y += spacing * scale
    return y
