"""Loads art and sound once, on first use (sprites can't be made before the display exists)."""
import json
from pathlib import Path

import pygame

from engine.datatypes.sprites import Sprite
from game.noisecomplaint.save import save

ART, AUDIO = Path("game/noisecomplaint/art"), Path("game/noisecomplaint/audio")
_images, _sounds, _fighters = {}, {}, {}


def Image(name):
    if name not in _images:
        _images[name] = pygame.image.load(str(ART / f"{name}.png")).convert_alpha()
    return _images[name]


def Room(name):
    if name not in _images:
        _images[name] = pygame.image.load(str(ART / "rooms" / f"{name}.png")).convert()
    return _images[name]


class FighterSprites:
    """Every pose of one fighter, facing both ways, with white copies for hit flashes."""
    def __init__(self, name):
        info = json.loads((ART / "fighters" / "frames.json").read_text())
        sheet = Image(f"fighters/{name}")
        w, h = info["width"], info["height"]
        self.anchor = info["anchor"]
        self.size = (w, h)
        self.frames = {}
        for i, pose in enumerate(info["frames"]):
            right = sheet.subsurface((i % info["columns"] * w, i // info["columns"] * h, w, h))
            self.frames[pose, 1] = Sprite(right)
            self.frames[pose, -1] = Sprite(pygame.transform.flip(right, True, False))
        self.flashes = {}

    def Get(self, pose, facing, flash=None):
        if not flash:
            return self.frames[pose, facing]
        key = (pose, facing, flash)
        if key not in self.flashes:
            sprite = self.frames[pose, facing].Copy()
            sprite.SetColor(flash)
            self.flashes[key] = sprite
        return self.flashes[key]

    def Offset(self, facing):
        """From the fighter's feet to the middle of the sprite, which is what SpriteRenderer wants."""
        return [(self.size[0] / 2 - self.anchor[0]) * facing, self.size[1] / 2 - self.anchor[1]]


def Fighter(name):
    if name not in _fighters:
        _fighters[name] = FighterSprites(name)
    return _fighters[name]


def Sfx(name, volume=1.0):
    """Plays straight on a mixer channel. The engine's AudioSystem waits a frame and won't overlap a sound with itself,
    and both of those are audible when hits are meant to sit on the beat."""
    if name not in _sounds:
        _sounds[name] = pygame.mixer.Sound(str(AUDIO / "sfx" / f"{name}.ogg"))
    if save["sfx"] > 0:
        channel = _sounds[name].play()
        if channel:
            channel.set_volume(volume * (save["sfx"] / 10) ** 1.5)


def PreloadSfx():
    for path in (AUDIO / "sfx").glob("*.ogg"):
        if path.stem not in _sounds:
            _sounds[path.stem] = pygame.mixer.Sound(str(path))
