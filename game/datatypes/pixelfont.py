"""A tiny 5x7 pixel font that plugs into the engine's TextRenderer.

TextRenderer only ever calls size(), render() and set_point_size() on its pygame font, so an object with those three
methods is enough. Sizes are multiples of 8: 8 is 1x, 16 is 2x, and so on.
"""
import pygame

from engine.datatypes.font import Font

_GLYPHS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "D": "1E11111111111E", "E": "1F10101E10101F",
    "F": "1F10101E101010", "G": "0E11101711110F", "H": "1111111F111111", "I": "0E04040404040E", "J": "0702020202120C",
    "K": "11121418141211", "L": "1010101010101F", "M": "111B1515111111", "N": "11111915131111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404",
    "U": "1111111111110E", "V": "11111111110A04", "W": "1111111515150A", "X": "11110A040A1111", "Y": "1111110A040404",
    "Z": "1F01020408101F", "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010204081F", "3": "1F02040201110E",
    "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E",
    "9": "0E11110F01020C", ".": "00000000000C0C", ",": "000000000C0408", "!": "04040404040004", "?": "0E110102040004",
    "'": "04040800000000", "\"": "0A0A0000000000", ":": "000C0C000C0C00", "-": "0000000E000000", "+": "0004041F040400",
    "/": "00010204081000", "%": "18190204081303", "(": "02040808080402", ")": "08040202020408", "&": "0C12140815120D",
    "*": "00150E1F0E1500", "=": "00001F001F0000", "<": "02040810080402", ">": "08040201020408", "#": "0A0A1F0A1F0A0A",
}
_SPACE_WIDTH = 3
_HEIGHT = 7


def _BuildGlyph(code):
    rows = [int(code[i:i + 2], 16) for i in range(0, 14, 2)]
    used = 0
    for row in rows:
        used |= row
    left = 5 - used.bit_length()
    right = 0
    while not (used >> right) & 1:
        right += 1
    pixels = [(x - left, y) for y, row in enumerate(rows) for x in range(5) if (row >> (4 - x)) & 1]
    return 5 - left - right, pixels


_built = {char: _BuildGlyph(code) for char, code in _GLYPHS.items()}


class _PixelFontFace:
    def __init__(self, size, outline):
        self._outline = outline
        self._size = size

    @property
    def _scale(self):
        return max(1, int(self._size) // 8)

    def set_point_size(self, size):
        self._size = size

    def _RawWidth(self, text):
        return max(0, sum((_built[c][0] if c in _built else _SPACE_WIDTH) + 1 for c in text.upper()) - 1)

    def size(self, text):
        if self._size < 1:  # TextRenderer shrinks until the text fits, so there has to be a size at which it does.
            return 0, 0
        pad = 2 if self._outline else 0
        return self._RawWidth(text) * self._scale + pad, _HEIGHT * self._scale + pad

    def render(self, text, antialias, color):
        text = (text or "").upper()     # TextRenderer draws once before it has any text
        scale = self._scale
        mask = pygame.Surface((max(1, self._RawWidth(text)), _HEIGHT), pygame.SRCALPHA)
        x = 0
        for char in text:
            width, pixels = _built.get(char, (_SPACE_WIDTH, ()))
            for px, py in pixels:
                mask.set_at((x + px, py), (255, 255, 255, 255))
            x += width + 1
        if scale > 1:
            mask = pygame.transform.scale(mask, (mask.get_width() * scale, mask.get_height() * scale))
        front = _Colored(mask, color)
        if not self._outline:
            return front
        back = _Colored(mask, self._outline)
        surface = pygame.Surface((mask.get_width() + 2, mask.get_height() + 2), pygame.SRCALPHA)
        for offset in ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)):
            surface.blit(back, offset)
        surface.blit(front, (1, 1))
        return surface


def _Colored(mask, color):
    colored = mask.copy()
    colored.fill(tuple(color)[:3] + (255,), special_flags=pygame.BLEND_RGBA_MULT)
    return colored


class PixelFont(Font):
    def __init__(self, outline=None):
        super().__init__("")
        self._outline = outline

    def GetPygameFont(self, fontSize, bold=False, italic=False):
        return _PixelFontFace(fontSize, self._outline)


def WrapText(text, maxWidth, size=8):
    face = _PixelFontFace(size, None)
    lines = [""]
    for word in text.split(" "):
        candidate = (lines[-1] + " " + word).strip()
        if lines[-1] and face.size(candidate)[0] > maxWidth:
            lines.append(word)
        else:
            lines[-1] = candidate
    return lines
