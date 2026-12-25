import pygame

# Rows are separated by "/". Seven rows sit on the baseline, two more hang below it.
_GLYPHS = {
    "A": ".##./#..#/#..#/####/#..#/#..#/#..#", "B": "###./#..#/#..#/###./#..#/#..#/###.",
    "C": ".##./#..#/#.../#.../#.../#..#/.##.", "D": "###./#..#/#..#/#..#/#..#/#..#/###.",
    "E": "####/#.../#.../###./#.../#.../####", "F": "####/#.../#.../###./#.../#.../#...",
    "G": ".###/#.../#.../#.##/#..#/#..#/.###", "H": "#..#/#..#/#..#/####/#..#/#..#/#..#",
    "I": "###/.#./.#./.#./.#./.#./###", "J": "..##/...#/...#/...#/...#/#..#/.##.",
    "K": "#..#/#..#/#.#./##../#.#./#..#/#..#", "L": "#.../#.../#.../#.../#.../#.../####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#", "N": "#..#/##.#/##.#/#.##/#.##/#..#/#..#",
    "O": ".##./#..#/#..#/#..#/#..#/#..#/.##.", "P": "###./#..#/#..#/###./#.../#.../#...",
    "Q": ".##./#..#/#..#/#..#/#..#/#.#./.#.#", "R": "###./#..#/#..#/###./#.#./#..#/#..#",
    "S": ".###/#.../#.../.##./...#/...#/###.", "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#..#/#..#/#..#/#..#/#..#/#..#/.##.", "V": "#...#/#...#/#...#/#...#/.#.#./.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#", "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "####/...#/..#./..#./.#../#.../####",
    "a": "..../..../.##./...#/.###/#..#/.###", "b": "#.../#.../###./#..#/#..#/#..#/###.",
    "c": ".../.../.##/#../#../#../.##", "d": "...#/...#/.###/#..#/#..#/#..#/.###",
    "e": "..../..../.##./#..#/####/#.../.###", "f": "..#/.#./###/.#./.#./.#./.#.",
    "g": "..../..../.###/#..#/#..#/#..#/.###/...#/.##.", "h": "#.../#.../###./#..#/#..#/#..#/#..#",
    "i": "#/./#/#/#/#/#", "j": ".#/../.#/.#/.#/.#/.#/.#/#.", "k": "#.../#.../#..#/#.#./##../#.#./#..#",
    "l": "#./#./#./#./#./#./.#", "m": "...../...../####./#.#.#/#.#.#/#.#.#/#.#.#",
    "n": "..../..../###./#..#/#..#/#..#/#..#", "o": "..../..../.##./#..#/#..#/#..#/.##.",
    "p": "..../..../###./#..#/#..#/#..#/###./#.../#...", "q": "..../..../.###/#..#/#..#/#..#/.###/...#/...#",
    "r": ".../.../#.#/##./#../#../#..", "s": "..../..../.###/#.../.##./...#/###.",
    "t": ".#./.#./###/.#./.#./.#./..#", "u": "..../..../#..#/#..#/#..#/#..#/.###",
    "v": "...../...../#...#/#...#/.#.#./.#.#./..#..", "w": "...../...../#...#/#.#.#/#.#.#/#.#.#/.#.#.",
    "x": ".../.../#.#/#.#/.#./#.#/#.#", "y": "..../..../#..#/#..#/#..#/#..#/.###/...#/.##.",
    "z": "..../..../####/..#./.#../#.../####",
    "0": ".##./#..#/#..#/#..#/#..#/#..#/.##.", "1": ".#./##./.#./.#./.#./.#./###",
    "2": ".##./#..#/...#/..#./.#../#.../####", "3": "###./...#/...#/.##./...#/...#/###.",
    "4": "#..#/#..#/#..#/####/...#/...#/...#", "5": "####/#.../#.../###./...#/...#/###.",
    "6": ".##./#.../#.../###./#..#/#..#/.##.", "7": "####/...#/...#/..#./..#./.#../.#..",
    "8": ".##./#..#/#..#/.##./#..#/#..#/.##.", "9": ".##./#..#/#..#/.###/...#/...#/.##.",
    ".": "./././././././#"[2:], ",": "../../../../../.#/.#/#.", "!": "#/#/#/#/#/./#", "?": "##./..#/..#/.#./.#./.../.#.",
    ":": "././#/././#/.", ";": "../../.#/../../.#/.#/#.", "'": "#/#/./././././"[:-1], '"': "#.#/#.#/.../.../.../.../...",
    "-": ".../.../.../###/.../.../...", "+": ".../.../.#./###/.#./.../...", "/": "..#/..#/.#./.#./.#./#../#..",
    "%": "#..#/...#/..#./..#./.#../#.../#..#", "(": ".#/#./#./#./#./#./.#", ")": "#./.#/.#/.#/.#/.#/#.",
    " ": "../../../../../../..",
}
LINE_HEIGHT = 10


class _SizedPixelFont:
    """Has the parts of pygame.font.Font that TextRenderer uses."""
    def __init__(self, size):
        self._size = size

    @property
    def _scale(self):
        return max(1, self._size // 8)

    def set_point_size(self, size):
        self._size = size

    def size(self, text):
        if self._size <= 1:
            return 0, 0  # TextRenderer shrinks text until it fits. Ends that loop when it can't.
        lines = (text or "").split("\n")  # TextRenderer renders once before it has any text
        width = max(sum(_Glyph(c).get_width() + 1 for c in line) for line in lines)
        return max(1, width) * self._scale, (len(lines) * LINE_HEIGHT - 1) * self._scale

    def render(self, text, antialias, color):
        width, height = self.size(text)
        surface = pygame.Surface((max(1, width), max(1, height)), pygame.SRCALPHA)
        for i, line in enumerate((text or "").split("\n")):
            x = 0
            for char in line:
                glyph = _Glyph(char)
                surface.blit(pygame.transform.scale_by(glyph, self._scale), (x * self._scale, i * LINE_HEIGHT * self._scale))
                x += glyph.get_width() + 1
        surface.fill(tuple(color[:3]) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        return surface


class PixelFont:
    """A bitmap font that can be passed to TextRenderer in place of an engine Font. Sizes are multiples of 8."""
    def GetPygameFont(self, fontSize, bold=False, italic=False):
        return _SizedPixelFont(fontSize)


_glyphCache = {}


def _Glyph(char):
    if char not in _glyphCache:
        rows = _GLYPHS.get(char, _GLYPHS["?"]).split("/")
        surface = pygame.Surface((max(len(r) for r in rows), 9), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    surface.set_at((x, y), (255, 255, 255, 255))
        _glyphCache[char] = surface
    return _glyphCache[char]


pixelFont = PixelFont()
_textCache = {}


def RenderText(text, color, size=8):
    """A cached, outlined label for things drawn straight onto a canvas."""
    key = (text, color, size)
    if key not in _textCache:
        if len(_textCache) > 300:
            _textCache.clear()
        font = _SizedPixelFont(size)
        front, back = font.render(text, False, color), font.render(text, False, (13, 14, 28))
        surface = pygame.Surface((front.get_width() + 2, front.get_height() + 2), pygame.SRCALPHA)
        for offset in ((0, 1), (2, 1), (1, 0), (1, 2), (2, 2)):
            surface.blit(back, offset)
        surface.blit(front, (1, 1))
        _textCache[key] = surface
    return _textCache[key]


def WrapText(text, width):
    font, lines = _SizedPixelFont(8), []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            if line and font.size(line + " " + word)[0] > width:
                lines.append(line)
                line = word
            else:
                line = f"{line} {word}" if line else word
        lines.append(line)
    return "\n".join(lines)
