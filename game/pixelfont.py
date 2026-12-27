"""A 5x7 bitmap font. System fonts turn to mush at 480x270, so the game carries its own."""
import pygame

INK = (27, 18, 38)

# One byte per column, lowest bit at the top.
_ASCII = """
0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649552250 0005030000 001C224100 0041221C00 14083E0814 08083E0808
0050300000 0808080808 0060600000 2010080402 3E5149453E 00427F4000 4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503
3649494936 064949291E 0036360000 0056360000 0814224100 1414141414 0041221408 0201510906 324979413E 7E1111117E 7F49494936 3E41414122
7F4141221C 7F49494941 7F09090901 3E4149497A 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F020C027F 7F0408107F 3E4141413E
7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 3F4038403F 6314081463 0708700807 6151494543
"""

GLYPHS = {}
for _i, _hex in enumerate(_ASCII.split()):
    GLYPHS[chr(32 + _i)] = [int(_hex[j:j + 2], 16) for j in range(0, 10, 2)]


def _Trim(columns):
    columns = columns[:]
    while columns and columns[0] == 0:
        columns.pop(0)
    while columns and columns[-1] == 0:
        columns.pop()
    return columns


GLYPHS = {c: (_Trim(g) if c != " " else [0, 0, 0]) for c, g in GLYPHS.items()}
GLYPHS["\x01"] = [0x3E] * 4      # A full and an empty block, for sliders
GLYPHS["\x02"] = [0x3E, 0x22, 0x22, 0x3E]
_cache = {}


def Width(text, scale=1, bold=False):
    return sum(len(GLYPHS.get(c, GLYPHS["?"])) + (2 if bold else 1) for c in text.upper()) * scale - scale


def Render(text, color, scale=1, outline=None, bold=False, shadow=None):
    """Returns a cached surface. With an outline it is padded by one unit on every side."""
    key = (text, color, scale, outline, bold, shadow)
    if key in _cache:
        return _cache[key]
    if len(_cache) > 1500:
        _cache.clear()
    text = text.upper()
    small = pygame.Surface((max(1, Width(text, 1, bold)) + 2, 10), pygame.SRCALPHA)

    def Stamp(tint, dx, dy):
        x = 1 + dx
        for c in text:
            glyph = GLYPHS.get(c, GLYPHS["?"])
            for column, bits in enumerate(glyph):
                for row in range(7):
                    if bits >> row & 1:
                        small.fill(tint, (x + column, 1 + row + dy, 2 if bold else 1, 1))
            x += len(glyph) + (2 if bold else 1)

    if outline:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1, 2 if shadow else 1):
                if dx or dy:
                    Stamp(outline, dx, dy)
    elif shadow:
        Stamp(shadow, 1, 1)
    Stamp(color, 0, 0)
    surface = small if scale == 1 else pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))
    _cache[key] = surface
    return surface


def Draw(target, text, x, y, color=(250, 246, 236), scale=1, align=0.0, outline=None, bold=False, shadow=None, alpha=255):
    """y is the top of the letters. align: 0 left, 0.5 centre, 1 right. Returns the drawn width."""
    surface = Render(str(text), color, scale, outline, bold, shadow)
    width = surface.get_width() - 2 * scale
    if alpha < 255:
        surface = surface.copy()
        surface.set_alpha(max(0, alpha))
    target.blit(surface, (round(x - width * align) - scale, round(y) - scale))
    return width


def Wrap(text, width, scale=1):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if Width(trial, scale) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]
