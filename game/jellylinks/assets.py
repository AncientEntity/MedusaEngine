import pygame

_images = {}
_frames = {}


def Image(name) -> pygame.Surface:
    """An image from game/jellylinks/art, loaded the first time it's needed. The display has to exist by then."""
    if name not in _images:
        _images[name] = pygame.image.load(f"game/jellylinks/art/{name}.png").convert_alpha()
    return _images[name]


def Frames(name, width, height):
    """Every cell of a sheet, left to right and then down."""
    key = (name, width, height)
    if key not in _frames:
        sheet = Image(name)
        _frames[key] = [sheet.subsurface((x, y, width, height))
                        for y in range(0, sheet.get_height() - height + 1, height)
                        for x in range(0, sheet.get_width() - width + 1, width)]
    return _frames[key]
