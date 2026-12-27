"""Draws the game's pixel font and saves it as a real .ttf, so the engine's TextRenderer can use it.
Run from the repo root: python game/tools/make_font.py   (needs fontTools)
At text size 10 one font pixel is one game pixel; use multiples of 10."""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

UNIT = 100          # Font units per pixel
ASCENT, DESCENT = 8, 2

# Rows from the top. Row 7 (index 6) sits on the baseline, any further rows hang below it.
G = {}
def Add(text):
    lines = text.strip("\n").split("\n")
    names = lines[0].split(" ")
    rows = [line.split(" ") for line in lines[1:]]
    for i, name in enumerate(names):
        G[name] = [row[i] for row in rows if i < len(row) and row[i] != "|"]

Add("""
A B C D E F G H I J
.###. ####. .#### ####. ##### ##### .#### #...# ### ..###
#...# #...# #.... #...# #.... #.... #.... #...# .#. ....#
#...# #...# #.... #...# #.... #.... #.... #...# .#. ....#
##### ####. #.... #...# ####. ####. #.### ##### .#. ....#
#...# #...# #.... #...# #.... #.... #...# #...# .#. ....#
#...# #...# #.... #...# #.... #.... #...# #...# .#. #...#
#...# ####. .#### ####. ##### #.... .#### #...# ### .###.
""")
Add("""
K L M N O P Q R S T
#...# #.... #...# #...# .###. ####. .###. ####. .#### #####
#..#. #.... ##.## ##..# #...# #...# #...# #...# #.... ..#..
#.#.. #.... #.#.# ##..# #...# #...# #...# #...# #.... ..#..
##... #.... #.#.# #.#.# #...# ####. #...# ####. .###. ..#..
#.#.. #.... #...# #..## #...# #.... #.#.# #.#.. ....# ..#..
#..#. #.... #...# #..## #...# #.... #..#. #..#. ....# ..#..
#...# ##### #...# #...# .###. #.... .##.# #...# ####. ..#..
""")
Add("""
U V W X Y Z 0 1 2 3
#...# #...# #...# #...# #...# ##### .###. .#. .###. ####.
#...# #...# #...# #...# #...# ....# #...# ##. #...# ....#
#...# #...# #...# .#.#. .#.#. ...#. #..## .#. ....# ....#
#...# #...# #.#.# ..#.. ..#.. ..#.. #.#.# .#. ..##. .###.
#...# .#.#. #.#.# .#.#. ..#.. .#... ##..# .#. .#... ....#
#...# .#.#. ##.## #...# ..#.. #.... #...# .#. #.... ....#
.###. ..#.. #...# #...# ..#.. ##### .###. ### ##### ####.
""")
Add("""
4 5 6 7 8 9 ! ? . ,
...#. ##### .###. ##### .###. .###. # .###. . ..
..##. #.... #.... ....# #...# #...# # #...# . ..
.#.#. ####. #.... ...#. #...# #...# # ....# . ..
#..#. ....# ####. ...#. .###. .#### # ..##. . ..
##### ....# #...# ..#.. #...# ....# # ..#.. . ..
...#. #...# #...# ..#.. #...# ....# . ..... . .#
...#. .###. .###. ..#.. .###. .###. # ..#.. # .#
| | | | | | | | | #.
""")
Add("""
a b c d e f g h i j
..... #.... .... ....# ..... ..## ..... #.... # ..#
..... #.... .... ....# ..... .#.. ..... #.... . ...
.###. ####. .### .#### .###. ###. .#### ####. # ..#
....# #...# #... #...# #...# .#.. #...# #...# # ..#
.#### #...# #... #...# ##### .#.. #...# #...# # ..#
#...# #...# #... #...# #.... .#.. #...# #...# # ..#
.#### ####. .### .#### .#### .#.. .#### #...# # ..#
| | | | | | ....# | | #.#
| | | | | | .###. | | .#.
""")
Add("""
k l m n o p q r s t
#... #. ..... ..... ..... ..... ..... .... .... .#..
#... #. ..... ..... ..... ..... ..... .... .... .#..
#..# #. ##.#. ####. .###. ####. .#### #.## .### ###.
#.#. #. #.#.# #...# #...# #...# #...# ##.. #... .#..
##.. #. #.#.# #...# #...# #...# #...# #... .##. .#..
#.#. #. #.#.# #...# #...# #...# #...# #... ...# .#..
#..# .# #.#.# #...# .###. ####. .#### #... ###. ..##
| | | | | #.... ....# | | |
| | | | | #.... ....# | | |
""")
Add("""
u v w x y z ' " - +
..... ..... ..... ..... ..... .... # #.# ... .....
..... ..... ..... ..... ..... .... # #.# ... ..#..
#...# #...# #.#.# #...# #...# #### . ... ... ..#..
#...# #...# #.#.# .#.#. #...# ..#. . ... ### #####
#...# #...# #.#.# ..#.. #...# .#.. . ... ... ..#..
#...# .#.#. #.#.# .#.#. #...# #... . ... ... ..#..
.#### ..#.. .#.#. #...# .#### #### . ... ... .....
| | | | ....# | | | | |
| | | | .###. | | | | |
""")
Add("""
: ; / ( ) % = * # &
. .. ....# .# #. ##..# .... ..... .#.#. .##..
. .. ....# #. .# ##.#. .... #.#.# .#.#. #..#.
# .# ...#. #. .# ...#. #### .###. ##### .##..
. .. ..#.. #. .# ..#.. .... ##### .#.#. .##..
. .. .#... #. .# .#... #### .###. ##### #..##
# .# #.... #. .# .#.## .... #.#.# .#.#. #..#.
. .# #.... .# #. #..## .... ..... .#.#. .##.#
| #. | | | | | | | |
""")
G["<"] = ["...#", "..#.", ".#..", "#...", ".#..", "..#.", "...#"]
G[">"] = ["#...", ".#..", "..#.", "...#", "..#.", ".#..", "#..."]
G["["] = ["##", "#.", "#.", "#.", "#.", "#.", "##"]
G["]"] = ["##", ".#", ".#", ".#", ".#", ".#", "##"]
G["_"] = ["....", "....", "....", "....", "....", "....", "####"]
G["|"] = ["#"] * 7

# Special shapes used in the interface.
G["\u2605"] = ["...#...", "..###..", "#######", ".#####.", ".#####.", "##...##", "......."]   # star
G["\u2665"] = [".#.#.", "#####", "#####", "#####", ".###.", "..#..", "....."]                # heart
G["\u2022"] = ["...", "...", "...", "###", "###", "...", "..."]                             # bullet


def Outline(rows):
    pen = TTGlyphPen(None)
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            if row[x] != "#":
                x += 1
                continue
            end = x
            while end < len(row) and row[end] == "#":
                end += 1
            top, bottom = (7 - y) * UNIT, (6 - y) * UNIT
            pen.moveTo((x * UNIT, bottom))
            pen.lineTo((x * UNIT, top))
            pen.lineTo((end * UNIT, top))
            pen.lineTo((end * UNIT, bottom))
            pen.closePath()
            x = end
    return pen.glyph()


def Main():
    names, glyphs, metrics, cmap = [".notdef", "space"], {}, {}, {32: "space"}
    empty = TTGlyphPen(None).glyph()
    glyphs[".notdef"], glyphs["space"] = empty, empty
    metrics[".notdef"] = metrics["space"] = (4 * UNIT, 0)
    for char, rows in G.items():
        name = f"u{ord(char):04X}"
        names.append(name)
        cmap[ord(char)] = name
        glyphs[name] = Outline(rows)
        width = max(len(row) for row in rows)
        left = min((row.index("#") for row in rows if "#" in row), default=0)
        metrics[name] = ((width + 1) * UNIT, left * UNIT)
    font = FontBuilder((ASCENT + DESCENT) * UNIT, isTTF=True)
    font.setupGlyphOrder(names)
    font.setupCharacterMap(cmap)
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=ASCENT * UNIT, descent=-DESCENT * UNIT)
    font.setupNameTable({"familyName": "Thistle", "styleName": "Regular"})
    font.setupOS2(sTypoAscender=ASCENT * UNIT, sTypoDescender=-DESCENT * UNIT, usWinAscent=ASCENT * UNIT, usWinDescent=DESCENT * UNIT)
    font.setupPost()
    font.save("game/art/thistle.ttf")


Main()
