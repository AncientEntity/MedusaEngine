"""A small proportional pixel font, drawn for this game. Text is cached, so drawing the same words every frame is cheap."""
import pygame

# Seven body rows and two descender rows. Each glyph lists its rows, # is ink.
_GLYPHS = {
"A": " ### |#   #|#   #|#####|#   #|#   #|#   #", "B": "#### |#   #|#   #|#### |#   #|#   #|#### ",
"C": " ### |#   #|#    |#    |#    |#   #| ### ", "D": "#### |#   #|#   #|#   #|#   #|#   #|#### ",
"E": "#####|#    |#    |#### |#    |#    |#####", "F": "#####|#    |#    |#### |#    |#    |#    ",
"G": " ### |#   #|#    |# ###|#   #|#   #| ### ", "H": "#   #|#   #|#   #|#####|#   #|#   #|#   #",
"I": "###| # | # | # | # | # |###", "J": "  ###|    #|    #|    #|    #|#   #| ### ",
"K": "#   #|#  # |# #  |##   |# #  |#  # |#   #", "L": "#    |#    |#    |#    |#    |#    |#####",
"M": "#   #|## ##|# # #|# # #|#   #|#   #|#   #", "N": "#   #|##  #|# # #|#  ##|#   #|#   #|#   #",
"O": " ### |#   #|#   #|#   #|#   #|#   #| ### ", "P": "#### |#   #|#   #|#### |#    |#    |#    ",
"Q": " ### |#   #|#   #|#   #|# # #|#  # | ## #", "R": "#### |#   #|#   #|#### |# #  |#  # |#   #",
"S": " ####|#    |#    | ### |    #|    #|#### ", "T": "#####|  #  |  #  |  #  |  #  |  #  |  #  ",
"U": "#   #|#   #|#   #|#   #|#   #|#   #| ### ", "V": "#   #|#   #|#   #|#   #|#   #| # # |  #  ",
"W": "#   #|#   #|#   #|# # #|# # #|## ##|#   #", "X": "#   #|#   #| # # |  #  | # # |#   #|#   #",
"Y": "#   #|#   #| # # |  #  |  #  |  #  |  #  ", "Z": "#####|    #|   # |  #  | #   |#    |#####",
"a": "    |    | ## |   #| ###|#  #| ###", "b": "#   |#   |### |#  #|#  #|#  #|### ",
"c": "   |   | ##|#  |#  |#  | ##", "d": "   #|   #| ###|#  #|#  #|#  #| ###",
"e": "    |    | ## |#  #|####|#   | ## ", "f": " ##|#  |###|#  |#  |#  |#  ",
"g": "    |    | ###|#  #|#  #|#  #| ###|   #| ## ", "h": "#   |#   |### |#  #|#  #|#  #|#  #",
"i": "#| |#|#|#|#|#", "j": " #|  | #| #| #| #| #| #|# ",
"k": "#   |#   |#  #|# # |##  |# # |#  #", "l": "# |# |# |# |# |# | #",
"m": "     |     |#### |# # #|# # #|# # #|# # #", "n": "    |    |### |#  #|#  #|#  #|#  #",
"o": "    |    | ## |#  #|#  #|#  #| ## ", "p": "    |    |### |#  #|#  #|#  #|### |#   |#   ",
"q": "    |    | ###|#  #|#  #|#  #| ###|   #|   #", "r": "   |   |# #|## |#  |#  |#  ",
"s": "    |    | ###|#   | ## |   #|### ", "t": "#  |#  |###|#  |#  |#  | ##",
"u": "    |    |#  #|#  #|#  #|#  #| ###", "v": "     |     |#   #|#   #|#   #| # # |  #  ",
"w": "     |     |#   #|# # #|# # #|# # #| # # ", "x": "   |   |# #|# #| # |# #|# #",
"y": "    |    |#  #|#  #|#  #|#  #| ###|   #| ## ", "z": "    |    |####|   #| ## |#   |####",
"0": " ### |#   #|#  ##|# # #|##  #|#   #| ### ", "1": " # |## | # | # | # | # |###",
"2": " ### |#   #|    #|  ## | #   |#    |#####", "3": " ### |#   #|    #|  ## |    #|#   #| ### ",
"4": "   # |  ## | # # |#  # |#####|   # |   # ", "5": "#####|#    |#### |    #|    #|#   #| ### ",
"6": " ### |#    |#    |#### |#   #|#   #| ### ", "7": "#####|    #|   # |  #  |  #  | #   | #   ",
"8": " ### |#   #|#   #| ### |#   #|#   #| ### ", "9": " ### |#   #|#   #| ####|    #|    #| ### ",
".": " | | | | | |#", ",": "  |  |  |  |  | #| #|# ", "!": "#|#|#|#|#| |#", "?": " ## |#  #|   #|  # | #  |    | #  ",
"'": "#|#| | | | | ", '"': "# #|# #|   |   |   |   |   ", ":": " | |#| | |#| ", ";": "  |  | #|  |  | #|# ",
"-": "   |   |   |###|   |   |   ", "+": "   |   | # |###| # |   |   ", "/": "   #|   #|  # |  # | #  | #  |#   ",
"(": " #|# |# |# |# |# | #", ")": "# | #| #| #| #| #|# ", "%": "#   #|   # |   # |  #  | #   | #   |#   #",
"&": " ##  |#  # |# #  | #   |# # #|#  # | ## #", "=": "   |   |###|   |###|   |   ", "*": "     |  #  |# # #| ### |# # #|  #  |     ",
"#": " # # |#####| # # | # # | # # |#####| # # ", "$": "  #  | ####|# #  | ### |  # #|#### |  #  ",
"<": "   #|  # | #  |#   | #  |  # |   #", ">": "#   | #  |  # |   #|  # | #  |#   ", "_": "    |    |    |    |    |    |####",
"[": "##|# |# |# |# |# |##", "]": "##| #| #| #| #| #|##", "|": "##|##|##|##|##|##|##", " ": "   |   |   |   |   |   |   ",
}

LINE = 11
_strips = {}  # char -> alpha surface in white
_cache = {}


def _Glyph(char):
    if char not in _strips:
        rows = _GLYPHS.get(char, _GLYPHS["?"]).split("|")
        surface = pygame.Surface((len(rows[0]), 9), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    surface.set_at((x, y), (255, 255, 255, 255))
        _strips[char] = surface
    return _strips[char]


_ADVANCE = {char: len(glyph.split("|")[0]) + 1 for char, glyph in _GLYPHS.items()}
_widths = {}


def Width(text, scale=1):
    if text not in _widths:
        if len(_widths) > 4000:
            _widths.clear()
        _widths[text] = max(0, sum(_ADVANCE.get(c, 5) for c in text) - 1)
    return _widths[text] * scale


def Render(text, colour, scale=1, shadow=None):
    key = (text, colour, scale, shadow)
    found = _cache.get(key)
    if found:
        return found
    if len(_cache) > 900:
        _cache.clear()
    width = max(1, Width(text))
    plain = pygame.Surface((width, 9), pygame.SRCALPHA)
    x = 0
    for char in text:
        glyph = _Glyph(char)
        plain.blit(glyph, (x, 0))
        x += glyph.get_width() + 1
    if scale != 1:
        plain = pygame.transform.scale(plain, (width * scale, 9 * scale))
    inked = plain.copy()
    inked.fill((*colour, 255), special_flags=pygame.BLEND_RGBA_MULT)
    if shadow:
        full = pygame.Surface((width * scale + scale, 9 * scale + scale), pygame.SRCALPHA)
        plain.fill((*shadow, 255), special_flags=pygame.BLEND_RGBA_MULT)
        full.blit(plain, (scale, scale))
        full.blit(inked, (0, 0))
        inked = full
    _cache[key] = inked
    return inked


def Draw(target, text, x, y, colour, scale=1, align="left", shadow=None):
    """Draws one line. x is the left, centre or right edge, y is the top of the capitals. Returns the width."""
    image = Render(text, colour, scale, shadow)
    width = Width(text, scale)
    if align == "center":
        x -= width // 2
    elif align == "right":
        x -= width
    target.blit(image, (x, y))
    return width


def Wrap(text, width, scale=1):
    key = (text, width, scale)
    if key not in _wraps:
        if len(_wraps) > 400:
            _wraps.clear()
        _wraps[key] = _Wrap(text, width, scale)
    return _wraps[key]


_wraps = {}


def _Wrap(text, width, scale):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            attempt = word if not line else line + " " + word
            if Width(attempt, scale) > width and line:
                lines.append(line)
                line = word
            else:
                line = attempt
        lines.append(line)
    return lines


def DrawWrapped(target, text, x, y, width, colour, scale=1, align="left", shadow=None, letters=None, spacing=LINE):
    """Draws wrapped text and returns the y below it. letters limits how many characters show, for typing effects."""
    for line in Wrap(text, width, scale):
        shown = line
        if letters is not None:
            if letters <= 0:
                shown = ""
            elif letters < len(line):
                shown = line[:letters]
            letters -= len(line)
        if shown:
            Draw(target, shown, x + (width // 2 if align == "center" else 0), y, colour, scale, align, shadow)
        y += spacing * scale
    return y
