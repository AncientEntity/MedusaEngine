"""Loads art and sound on first use, as neither can be loaded before the engine has created the display and mixer."""
import pygame

from engine.datatypes.audioclip import AudioClip
from game.constants import CREAM

_ART = "game/art/savesnine/"
_AUDIO = "game/audio/"
_frames = {}
_flashFrames = {}
_clips = {}


def GetFrames(name, count=1):
    """The frames of a horizontal strip."""
    if name not in _frames:
        sheet = pygame.image.load(_ART + name + ".png").convert_alpha()
        width = sheet.get_width() // count
        _frames[name] = [sheet.subsurface((i * width, 0, width, sheet.get_height())).copy() for i in range(count)]
    return _frames[name]


def GetImage(name):
    return GetFrames(name)[0]


def GetFlashFrames(name, count=1):
    """The same frames in solid cream, for hits."""
    if name not in _flashFrames:
        _flashFrames[name] = [Silhouette(frame, CREAM) for frame in GetFrames(name, count)]
    return _flashFrames[name]


def Silhouette(surface, color, alpha=255):
    return pygame.mask.from_surface(surface, 100).to_surface(setcolor=tuple(color) + (alpha,), unsetcolor=(0, 0, 0, 0))


def GetClip(name):
    if name not in _clips:
        _clips[name] = AudioClip(_AUDIO + name + ".wav")
    return _clips[name]
