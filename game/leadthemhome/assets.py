import pygame

from engine.datatypes.audioclip import AudioClip
from engine.datatypes.sprites import Sprite
from engine.datatypes.spritesheet import SpriteSheet
from engine.prefabs.audio.AudioSinglePrefab import CreateAudioSingle
from engine.tools.platform import IsHeadless
from game.leadthemhome.save import save

sheet = SpriteSheet("game/leadthemhome/art/sheet.png", -1, "game/leadthemhome/art/sheet.map")

_frames = {}
_images = {}
_clips = {}


def Frame(name, flipped=False, flash=None) -> Sprite:
    """A shared Sprite from the sheet. Don't modify it: ask for another version, or use sheet[name] for your own."""
    key = (name, flipped, flash)
    if key not in _frames:
        sprite = Sprite(sheet[name])
        sprite.SetFlipX(flipped)
        if flash:
            sprite.SetColor(flash)
        _frames[key] = sprite
    return _frames[key]


def Image(name, alpha=True) -> pygame.Surface:
    """A whole file from game/leadthemhome/art."""
    if name not in _images:
        image = pygame.image.load(f"game/leadthemhome/art/{name}.png")
        _images[name] = image.convert_alpha() if alpha else image.convert()
    return _images[name]


def PlaySound(scene, name, volume=1.0):
    volume *= save.sfxVolume
    if IsHeadless() or volume <= 0:
        return
    if name not in _clips:
        _clips[name] = AudioClip(f"game/leadthemhome/audio/{name}.ogg")
    CreateAudioSingle(scene, "Sound " + name, _clips[name], volume)
