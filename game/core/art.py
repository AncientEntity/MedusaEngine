"""Pictures, loaded once and shared. Surfaces are never changed after loading; use Copy for one you want to alter."""
import pygame

_cache = {}
_sheets = {}

INK = (14, 11, 22)
NIGHT = (26, 20, 38)
PLUM = (42, 32, 56)
DUSK = (65, 48, 77)
MAUVE = (140, 116, 140)
UMBER = (84, 54, 48)
BROWN = (120, 82, 62)
BONE = (236, 219, 180)
LAMP = (255, 203, 106)
RED = (178, 48, 60)
ROSE = (236, 84, 84)
PALE = (206, 217, 205)
SCARVES = [(206, 62, 62), (232, 176, 64), (92, 164, 110), (90, 142, 206), (178, 112, 190), (226, 226, 214), (226, 132, 70), (110, 196, 196)]


def Get(name):
    if name not in _cache:
        _cache[name] = pygame.image.load(f"game/art/{name}.png").convert_alpha()
    return _cache[name]


def Copy(name):
    return Get(name).copy()


def Frame(name, column, row, width, height, flip=False):
    key = (name, column, row, flip)
    if key not in _sheets:
        frame = Get(name).subsurface((column * width, row * height, width, height))
        _sheets[key] = pygame.transform.flip(frame, True, False) if flip else frame
    return _sheets[key]


def Panel(target, rect, fill=NIGHT, edge=(199, 152, 98)):
    """A plain framed box, used by every menu and speech bubble."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(target, INK, rect.inflate(4, 4))
    pygame.draw.rect(target, fill, rect)
    pygame.draw.rect(target, edge, rect, 1)
    for corner in (rect.topleft, (rect.right - 3, rect.top), (rect.left, rect.bottom - 3), (rect.right - 3, rect.bottom - 3)):
        pygame.draw.rect(target, edge, (*corner, 3, 3))
