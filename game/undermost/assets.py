"""Loads the atlas and the pixel font. Everything is loaded on first use, as surfaces need a display."""
import pygame

from engine.datatypes.sprites import Sprite
from engine.datatypes.spritesheet import SpriteSheet

CREAM = (255, 240, 208)
GOLD = (255, 200, 79)
DIM = (150, 138, 168)
RED = (255, 112, 90)
MINT = (120, 226, 190)
INK = (22, 16, 28)
PANEL = (30, 24, 42)
PANEL_LIGHT = (52, 43, 70)


class Art:
    _sheet = None
    _surfaces = {}
    _sprites = {}
    _images = {}
    _rotated = {}

    @staticmethod
    def Get(name, flip=False) -> pygame.Surface:
        key = (name, flip)
        if key not in Art._surfaces:
            if not Art._sheet:
                Art._sheet = SpriteSheet("game/undermost/art/atlas.png", -1, "game/undermost/art/atlas_map")
            surface = Art._sheet[name].convert_alpha()
            Art._surfaces[key] = pygame.transform.flip(surface, True, False) if flip else surface
        return Art._surfaces[key]

    @staticmethod
    def Sprite(name, flip=False) -> Sprite: # Shared, so never tint these
        key = (name, flip)
        if key not in Art._sprites:
            Art._sprites[key] = Sprite(Art.Get(name, flip))
        return Art._sprites[key]

    @staticmethod
    def Rotated(name, degrees, step=10):
        degrees = int(round(degrees / step) * step) % 360
        key = (name, degrees)
        if key not in Art._rotated:
            surface = Art.Get(name)
            if 90 < degrees < 270: # Keep the shading the right way up
                surface = pygame.transform.flip(surface, False, True)
            Art._rotated[key] = pygame.transform.rotate(surface, degrees)
        return Art._rotated[key]

    @staticmethod
    def Image(name) -> pygame.Surface:
        if name not in Art._images:
            image = pygame.image.load(f"game/undermost/art/{name}.png")
            Art._images[name] = image.convert_alpha() if name == "logo" else image.convert()
        return Art._images[name]


class Text:
    """Pixel font. Rendered strings are cached, so drawing the same text every frame is cheap."""
    _glyphs = None
    _cache = {}

    @staticmethod
    def _Load():
        sheet = SpriteSheet("game/undermost/art/font.png", -1, "game/undermost/art/font_map")
        Text._glyphs = {chr(int(code)): surface.convert_alpha() for code, surface in sheet.sprites.items()}

    @staticmethod
    def Width(text, scale=1):
        if Text._glyphs is None:
            Text._Load()
        return sum(Text._glyphs[c].get_width() + 1 if c in Text._glyphs else 3 for c in text) * scale

    @staticmethod
    def Render(text, color=CREAM, scale=1, shadow=True):
        key = (text, color, scale, shadow)
        surface = Text._cache.get(key)
        if surface:
            return surface
        if len(Text._cache) > 600:
            Text._cache.clear()
        width = max(1, Text.Width(text))
        mask = pygame.Surface((width + 1, 10), pygame.SRCALPHA)
        x = 0
        for c in text:
            glyph = Text._glyphs.get(c)
            if glyph:
                mask.blit(glyph, (x, 0))
                x += glyph.get_width() + 1
            else:
                x += 3
        surface = pygame.Surface(mask.get_size(), pygame.SRCALPHA)
        if shadow:
            dark = mask.copy()
            dark.fill(INK + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(dark, (1, 1))
            surface.blit(dark, (0, 1))
        mask.fill(tuple(color[:3]) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(mask, (0, 0))
        if scale != 1:
            surface = pygame.transform.scale(surface, (surface.get_width() * scale, surface.get_height() * scale))
        Text._cache[key] = surface
        return surface

    @staticmethod
    def Draw(target, text, position, color=CREAM, scale=1, align="left", shadow=True, alpha=255):
        surface = Text.Render(text, color, scale, shadow)
        x, y = position
        if align == "center":
            x -= Text.Width(text, scale) // 2
        elif align == "right":
            x -= Text.Width(text, scale)
        if alpha < 255:
            surface = surface.copy()
            surface.set_alpha(alpha)
        target.blit(surface, (int(x), int(y)))

    @staticmethod
    def Wrap(text, width):
        lines, line = [], ""
        for word in text.split(" "):
            longer = f"{line} {word}" if line else word
            if line and Text.Width(longer) > width:
                lines.append(line)
                line = word
            else:
                line = longer
        lines.append(line)
        return lines
