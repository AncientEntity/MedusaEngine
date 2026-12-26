"""A 5x7 bitmap font, so text stays crisp at the game's low internal resolution.

PixelFont can be passed to the engine's TextRenderer in place of engine.datatypes.font.Font. HUD and menus, which draw
many strings onto one surface, use Write() directly."""
import pygame

from game.flipcrawl.settings import Pal

# One string per character from space to ~: five columns of two hex digits, lowest bit at the top.
_COLUMNS = (
    "0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0008070300 001C224100 0041221C00 "
    "2A1C7F1C2A 08083E0808 0080703000 0808080808 0000606000 2010080402 3E5149453E 00427F4000 7249494946 2141494D33 "
    "1814127F10 2745454539 3C4A494931 4121110907 3649494936 464949291E 0036360000 0040340000 0008142241 1414141414 "
    "0041221408 0201590906 3E415D594E 7C1211127C 7F49494936 3E41414122 7F4141413E 7F49494941 7F09090901 3E41415173 "
    "7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F 7F0408107F 3E4141413E 7F09090906 3E4151215E "
    "7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F 6314081463 0304780403 6159494D43 007F414141 "
    "0204081020 004141417F 0402010204 4040404040 0003070800 2054547840 7F28444438 3844444428 384444287F 3854545418 "
    "00087E0902 18A4A49C78 7F08040478 00447D4000 2040403D00 7F10284400 00417F4000 7C04780478 7C08040478 3844444438 "
    "FC18242418 18242418FC 7C08040408 4854545424 04043F4424 3C4040207C 1C2040201C 3C4030403C 4428102844 4C9090907C "
    "4464544C44 0008364100 0000770000 0041360800 0201020402").split()

# Two extra characters for slider bars: a filled and an empty notch.
FULL, EMPTY = "\x01", "\x02"
_glyphs = {FULL: [0x7F] * 4, EMPTY: [0x7F, 0x41, 0x41, 0x7F]}      # character -> list of columns
_cache = {}       # (text, color, scale, shadow) -> surface
LINE = 10


def _Glyph(char):
    if char not in _glyphs:
        index = ord(char) - 32
        code = _COLUMNS[index] if 0 <= index < len(_COLUMNS) else _COLUMNS[31]
        columns = [int(code[i:i + 2], 16) for i in range(0, 10, 2)]
        while columns and columns[0] == 0:
            columns.pop(0)
        while columns and columns[-1] == 0:
            columns.pop()
        _glyphs[char] = columns or [0, 0, 0]
    return _glyphs[char]


def Width(text, scale=1):
    return sum(len(_Glyph(char)) + 1 for char in text) * scale


def Render(text, color, scale=1, shadow=None):
    key = (text, color, scale, shadow)
    if key in _cache:
        return _cache[key]
    if len(_cache) > 1500:
        _cache.clear()
    lines = text.split("\n")
    width = max(1, max(Width(line) for line in lines)) + 1
    surface = pygame.Surface((width, len(lines) * LINE), pygame.SRCALPHA)
    for pass_ in ((shadow, 1), (color, 0)) if shadow else ((color, 0),):
        ink, offset = pass_
        for row, line in enumerate(lines):
            x = offset
            for char in line:
                for column in _Glyph(char):
                    for bit in range(8):
                        if column >> bit & 1:
                            surface.set_at((x, row * LINE + bit + offset), ink)
                    x += 1
                x += 1
    if scale != 1:
        surface = pygame.transform.scale(surface, (surface.get_width() * scale, surface.get_height() * scale))
    _cache[key] = surface
    return surface


def Write(target, text, x, y, color=Pal.BONE, align=0, scale=1, shadow=Pal.BLACK):
    """align: 0 left, 0.5 centre, 1 right."""
    surface = Render(text, color, scale, shadow)
    target.blit(surface, (int(x - surface.get_width() * align), int(y)))


def Wrap(text, width):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            attempt = f"{line} {word}" if line else word
            if line and Width(attempt) > width:
                lines.append(line)
                line = word
            else:
                line = attempt
        lines.append(line)
    return lines


class _PygameFontLike:
    """The parts of pygame.font.Font that TextRenderer uses."""
    def __init__(self, size, shadow):
        self._shadow = shadow
        self.set_point_size(size)

    def set_point_size(self, size):
        self._scale = max(1, size // 8)

    def size(self, text):
        return Width(text, self._scale), LINE * self._scale

    def render(self, text, antialias, color):
        # TextRenderer renders once before it has any text.
        return Render(text or "", tuple(color), self._scale, self._shadow)


class PixelFont:
    def __init__(self, shadow=Pal.BLACK):
        self._shadow = shadow

    def GetPygameFont(self, fontSize, bold=False, italic=False):
        return _PygameFontLike(fontSize, self._shadow)
