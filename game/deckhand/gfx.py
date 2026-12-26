"""Images, animation frames and the pixel font. Everything loaded or built here is cached, so nothing is rebuilt per frame."""
import pygame

from engine.datatypes.sprites import Sprite
from game.deckhand.constants import *

ART = "game/deckhand/art/"
_images = {}
_frames = {}
_sprites = {}


def Image(name):
    if name not in _images:
        _images[name] = pygame.image.load(f"{ART}{name}.png").convert_alpha()
    return _images[name]


def Frames(name, count, flip=False, style=None):
    """A sheet cut into equal frames. style is None, "white" (hit flash), "shade" (silhouette) or "dim"."""
    key = (name, count, flip, style)
    if key not in _frames:
        sheet = Image(name)
        w = sheet.get_width() // count
        frames = [sheet.subsurface((i * w, 0, w, sheet.get_height())).copy() for i in range(count)]
        if flip:
            frames = [pygame.transform.flip(f, True, False) for f in frames]
        for f in frames:
            if style == "white":
                f.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            elif style == "shade":
                f.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
                f.fill((22, 48, 78, 0), special_flags=pygame.BLEND_RGBA_ADD)
            elif style == "dim":
                f.fill((95, 115, 150, 130), special_flags=pygame.BLEND_RGBA_MULT)
        _frames[key] = frames
    return _frames[key]


def SpriteFrames(name, count, flip=False, style=None):
    """The same frames as engine Sprites, for SpriteRenderers. They are shared, so never modify them."""
    key = (name, count, flip, style)
    if key not in _sprites:
        _sprites[key] = [Sprite(f) for f in Frames(name, count, flip, style)]
    return _sprites[key]


def _Strip(name, size):
    """Cuts an icon strip into a dict, using the list of names beside it."""
    with open(f"{ART}{name}.txt") as f:
        names = f.read().split("\n")
    sheet = Image(name)
    return {n: sheet.subsurface((i * size, 0, size, sheet.get_height())) for i, n in enumerate(names)}


_strips = {}


def Icon(name):
    if "icons" not in _strips:
        _strips["icons"] = _Strip("icons", 11)
    return _strips["icons"][name]


def TackleIcon(name):
    if "tackle" not in _strips:
        _strips["tackle"] = _Strip("tackle", 20)
    return _strips["tackle"][name]


# ---------------------------------------------------------------- font
LINE_H = 11
SPACE = 3
_glyphs = {}
_textCache = {}


def _LoadFont():
    sheet = Image("font")
    with open(f"{ART}font.txt", encoding="utf8") as f:
        for line in f.read().split("\n"):
            x, w = line[1:].split(",")
            _glyphs[line[0]] = sheet.subsurface((int(x), 0, int(w), 9))


def _Tokens(text):
    """Splits "Hits for {dmg}8" into characters and icon names."""
    i = 0
    while i < len(text):
        if text[i] == "{":
            end = text.index("}", i)
            yield "{" + text[i + 1:end]
            i = end + 1
        else:
            yield text[i]
            i += 1


def _Advance(token):
    if token == " ":
        return SPACE
    if token[0] == "{" and len(token) > 1:
        return 0 if token[1] == "#" else 12
    return _glyphs.get(token, _glyphs["?"]).get_width() + 1


def TextWidth(text, scale=1):
    if not _glyphs:
        _LoadFont()
    return max(0, sum(_Advance(t) for t in _Tokens(text)) - 1) * scale


NAMED = {"r": CORAL, "b": AQUA, "y": YELLOW, "v": PINK, "g": LIME, "w": CREAM, "s": GREY, "o": GOLD}


def TextSurface(text, color=CREAM, scale=1, outline=None, shadow=None):
    """Text may hold {icon} names, and {#r} style codes that change the colour until {#}."""
    key = (text, color, scale, outline, shadow)
    cached = _textCache.get(key)
    if cached is not None:
        return cached
    if not _glyphs:
        _LoadFont()
    w, pad = TextWidth(text), 1
    layer = pygame.Surface((w + 2, 11 + 2), pygame.SRCALPHA)
    icons = []
    x, ink = pad, color
    for token in _Tokens(text):
        if token[0] == "{" and len(token) > 1:
            if token[1] == "#":
                ink = NAMED.get(token[2:], color)
            else:
                icons.append((token[1:], x - 1))
        elif token != " ":
            glyph = _glyphs.get(token, _glyphs["?"]).copy()
            glyph.fill(ink + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            layer.blit(glyph, (x, 2))
        x += _Advance(token)
    out = pygame.Surface(layer.get_size(), pygame.SRCALPHA)
    if outline or shadow:
        dark = layer.copy()
        dark.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
        dark.fill((outline or shadow) + (0,), special_flags=pygame.BLEND_RGBA_ADD)
        for dx, dy in (((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)) if outline else ((0, 1),)):
            out.blit(dark, (dx, dy))
    out.blit(layer, (0, 0))
    for name, ix in icons:
        out.blit(Icon(name), (ix, 0))
    if scale != 1:
        out = pygame.transform.scale(out, (out.get_width() * scale, out.get_height() * scale))
    if len(_textCache) > 900:
        _textCache.clear()
    _textCache[key] = out
    return out


def Text(target, text, x, y, color=CREAM, align=0, scale=1, outline=None, shadow=None, alpha=None):
    """Draws text with its cap line at y. align: 0 left, .5 centred, 1 right."""
    surface = TextSurface(text, color, scale, outline, shadow)
    if alpha is not None:
        surface = surface.copy()
        surface.set_alpha(alpha)
    target.blit(surface, (round(x - (surface.get_width() - 2 * scale) * align) - scale, round(y) - 2 * scale))
    return surface.get_width()


def Wrap(text, width):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            attempt = f"{line} {word}" if line else word
            if line and TextWidth(attempt) > width:
                lines.append(line)
                line = word
            else:
                line = attempt
        lines.append(line)
    return lines


def Paragraph(target, text, x, y, width, color=CREAM, align=0, lineHeight=LINE_H, shadow=None):
    for line in Wrap(text, width):
        Text(target, line, x + width * align, y, color, align, shadow=shadow)
        y += lineHeight
    return y


# ---------------------------------------------------------------- shapes
def Box(target, rect, fill=NAVY, border=CREAM, edge=INK, shadow=True):
    """The panel used everywhere: notched corners, a border, and a hard drop shadow."""
    x, y, w, h = [round(v) for v in rect]
    if shadow:
        Shade(target, (x + 1, y + 2, w, h), 90)
    pygame.draw.rect(target, edge, (x + 1, y, w - 2, h))
    pygame.draw.rect(target, edge, (x, y + 1, w, h - 2))
    pygame.draw.rect(target, border, (x + 1, y + 1, w - 2, h - 2))
    pygame.draw.rect(target, fill, (x + 2, y + 2, w - 4, h - 4))
    for cx, cy in ((x + 2, y + 2), (x + w - 3, y + 2), (x + 2, y + h - 3), (x + w - 3, y + h - 3)):
        target.fill(border, (cx, cy, 1, 1))


_shades = {}


def Shade(target, rect, alpha, color=INK):
    x, y, w, h = [round(v) for v in rect]
    if w <= 0 or h <= 0:
        return
    key = (w, h, color)
    if key not in _shades:
        if len(_shades) > 200:
            _shades.clear()
        _shades[key] = pygame.Surface((w, h))
        _shades[key].fill(color)
    _shades[key].set_alpha(int(alpha))
    target.blit(_shades[key], (x, y))


def Bar(target, x, y, w, h, value, ghost, color, back=INK):
    pygame.draw.rect(target, INK, (x - 1, y - 1, w + 2, h + 2))
    pygame.draw.rect(target, back, (x, y, w, h))
    if ghost > value:
        pygame.draw.rect(target, CREAM, (x, y, round(w * min(1, ghost)), h))
    if value > 0:
        fill = max(1, round(w * min(1, value)))
        pygame.draw.rect(target, color, (x, y, fill, h))
        pygame.draw.rect(target, tuple(min(255, c + 45) for c in color), (x, y, fill, 1))


def Lerp(a, b, t):
    return a + (b - a) * t


def EaseOut(t):
    return 1 - (1 - min(1, max(0, t))) ** 3


def EaseBack(t):
    t = min(1, max(0, t)) - 1
    return 1 + t * t * (2.7 * t + 1.7)
