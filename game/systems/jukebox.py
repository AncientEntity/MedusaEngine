import random

import pygame

from engine.ecs import EntitySystem
from game.core.session import session

# The engine's AudioSystem stops everything when the scene changes and can't fade, so music has its own two channels here.
_music = {"calm": None, "hunt": None}   # Which file each channel is playing
_volume = {"calm": 0.0, "hunt": 0.0}
_wanted = {"calm": "music_menu", "hunt": None}
_target = {"calm": 1.0, "hunt": 0.0}
_channels = {}
_sounds = {}

LOUDNESS = {"calm": 0.62, "hunt": 0.6}


def _Sound(name):
    if name not in _sounds:
        _sounds[name] = pygame.mixer.Sound(f"game/audio/{name}.wav")
    return _sounds[name]


def Play(name, volume=1.0, variants=0):
    """Plays a sound effect at once. variants picks between name0, name1, ..."""
    if not pygame.mixer.get_init():
        return
    sound = _Sound(name + str(random.randrange(variants)) if variants else name)
    channel = pygame.mixer.find_channel()
    if channel:
        channel.set_volume(volume * session.settings["sound"] / 10)
        channel.play(sound)


def Music(name):
    _wanted["calm"] = name


def Danger(amount):
    """How loud the hunting music is over the top, 0 to 1"""
    _target["hunt"] = amount
    _target["calm"] = 1.0 - 0.45 * amount


class JukeboxSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True

    def OnEnable(self, currentScene):
        Danger(0)
        _wanted["hunt"] = "music_hunt"
        if not _channels:
            pygame.mixer.set_num_channels(20)
            pygame.mixer.set_reserved(2)
            _channels["calm"], _channels["hunt"] = pygame.mixer.Channel(0), pygame.mixer.Channel(1)

    def Update(self, currentScene):
        step = self.game.deltaTime
        for part, channel in _channels.items():
            changing = _music[part] != _wanted[part]
            target = 0.0 if changing else _target[part]
            rate = step * (2.2 if changing or part == "hunt" else 0.7)
            _volume[part] += max(-rate, min(rate, target - _volume[part]))
            if changing and _volume[part] <= 0.01:
                _music[part] = _wanted[part]
                channel.play(_Sound(_music[part]), loops=-1)
            channel.set_volume(_volume[part] * LOUDNESS[part] * session.settings["music"] / 10)
