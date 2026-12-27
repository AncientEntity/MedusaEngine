"""Sounds and music. Music carries on across scenes, which AudioSystem would stop, so it is played on its own channel."""
import random

import pygame

from engine.ecs import EntitySystem
from engine.logging import Log, LOG_WARNINGS
from game.core.save import Save

_sounds = {}
_VARIANTS = {"clack": 4}


def _GetSound(name):
    if name not in _sounds:
        try:
            _sounds[name] = pygame.mixer.Sound(f"game/audio/{name}.wav")
        except (pygame.error, FileNotFoundError) as error:
            Log(f"Could not load sound {name}: {error}", LOG_WARNINGS)
            _sounds[name] = None
    return _sounds[name]


def Play(name, volume=1.0):
    if name in _VARIANTS:
        name = f"{name}{random.randrange(_VARIANTS[name])}"
    sound = _GetSound(name)
    level = Save.Get("sfx") / 10
    if sound and level > 0:
        channel = sound.play()
        if channel:
            channel.set_volume(volume * level)


class MusicSystem(EntitySystem):
    """Fades to the track of the scene it is in."""
    _playing = None

    def __init__(self, track):
        super().__init__()
        self.removeOnHeadless = True
        self.track = track
        self.fade = 0 if track != MusicSystem._playing else 1
        self.duck = 1       # Lowered while paused

    def OnEnable(self, currentScene):
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(2)
        for sound in ("clack0", "clack1", "clack2", "clack3", "stamp", "typo", "true", "coin", "arrive"):
            _GetSound(sound)
        if self.track != MusicSystem._playing:
            # Alternate channels so the old track can fade under the new one.
            old, new = pygame.mixer.Channel(0), pygame.mixer.Channel(1)
            if new.get_busy():
                old, new = new, old
            old.fadeout(500)
            sound = _GetSound(self.track)
            if sound:
                new.play(sound, loops=-1)
                new.set_volume(0)
            MusicSystem._channel = new
            MusicSystem._playing = self.track

    def Update(self, currentScene):
        self.fade = min(1, self.fade + self.game.deltaTime)
        target = 0.45 if getattr(currentScene, "paused", False) else 1
        self.duck += (target - self.duck) * min(1, self.game.deltaTime * 6)
        MusicSystem._channel.set_volume(self.fade * self.duck * Save.Get("music") / 10 * 0.8)
