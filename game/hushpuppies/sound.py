"""Sound effects and layered music.

The engine's AudioSystem loops a sound by restarting it a frame after it ends, which is an audible gap, and stops
everything when the scene changes. So this talks to the mixer directly: every music layer loops natively, in step with
the others, and the game only ever fades layers up and down.
"""
import os
import random

import pygame

from game.hushpuppies.savedata import save

LAYERS = ["bass", "melody", "sizzle", "danger"]
CHANNELS = 28

_sounds = {}
_layerSounds = {}
_layerVolumes = {name: 0.0 for name in LAYERS}
_layerTargets = {name: 0.0 for name in LAYERS}
_layerChannels = {}
_loops = {}             # name -> channel, for looping effects such as the sizzling pan
_duck = 0.0


def Ready():
    return pygame.mixer.get_init() is not None


def Start():
    """Load everything and start the music silently. Safe to call again."""
    if not Ready() or _layerSounds:
        return
    pygame.mixer.set_num_channels(CHANNELS)
    pygame.mixer.set_reserved(len(LAYERS) + 2)
    for file in os.listdir("game/hushpuppies/audio"):
        name, extension = os.path.splitext(file)
        if extension != ".wav":
            continue
        sound = pygame.mixer.Sound("game/hushpuppies/audio/" + file)
        if name.startswith("music_"):
            _layerSounds[name[6:]] = sound
        else:
            _sounds[name] = sound
    for index, name in enumerate(LAYERS):
        channel = pygame.mixer.Channel(index)
        _layerSounds[name].set_volume(1)
        channel.set_volume(0)
        _layerChannels[name] = channel
    for index, name in enumerate(LAYERS):
        _layerChannels[name].play(_layerSounds[name], loops=-1)
        _layerChannels[name].set_volume(0)


def SetMusic(**layers):
    """Fade to these layer volumes. Any layer not named fades out."""
    for name in LAYERS:
        _layerTargets[name] = layers.get(name, 0.0)


def Duck(seconds):
    """Quieten the music for a moment, so a jingle can be heard."""
    global _duck
    _duck = max(_duck, seconds)


def Tick(delta):
    global _duck
    if not _layerChannels:
        return
    _duck = max(0.0, _duck - delta)
    for name in LAYERS:
        target = _layerTargets[name] * (0.2 if _duck > 0 else 1.0)
        volume = _layerVolumes[name]
        speed = delta * (2.5 if target > volume else 1.2)
        _layerVolumes[name] = min(target, volume + speed) if target > volume else max(target, volume - speed)
        _layerChannels[name].set_volume(_layerVolumes[name] * save.musicVolume)


def Play(name, volume=1.0, position=None):
    """Play an effect. If there are numbered variants (step0, step1...), picks one."""
    if not Ready():
        return
    if name not in _sounds:
        variants = [key for key in _sounds if key[:-1] == name and key[-1].isdigit()]
        if not variants:
            return
        name = random.choice(variants)
    channel = pygame.mixer.find_channel()
    if channel is None:
        return
    channel.play(_sounds[name])
    volume *= save.soundVolume * 0.85     # Headroom, for when everything happens at once
    if position is None:
        channel.set_volume(volume)
    else:
        pan = max(-1.0, min(1.0, position[0] / 260))
        channel.set_volume(volume * min(1.0, 1 - pan * 0.7), volume * min(1.0, 1 + pan * 0.7))


def Loop(name, volume):
    """Keep a looping effect at this volume. 0 stops it."""
    if not Ready() or name not in _sounds:
        return
    channel = _loops.get(name)
    if channel is None:
        channel = _loops[name] = pygame.mixer.Channel(len(LAYERS) + len(_loops))
    if volume <= 0:
        if channel.get_busy():
            channel.fadeout(150)
        return
    if not channel.get_busy():
        channel.play(_sounds[name], loops=-1)
    channel.set_volume(volume * save.soundVolume)
