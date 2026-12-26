"""Sound effects and music.

Music loops inside the mixer (AudioSystem restarts looping clips a frame late, which leaves a gap), and every dungeon
track has a calm and a full version of the same length, played together and cross-faded as fights start and end."""
import os

import pygame

from engine.datatypes.audioclip import AudioClip
from engine.ecs import EntitySystem, Scene
from engine.logging import Log, LOG_WARNINGS
from game.flipcrawl.savedata import save

FOLDER = "game/flipcrawl/audio/"
_clips = {}
_recent = {}
_music = {"name": "none", "full": False, "channels": [], "levels": [0.0, 0.0], "duck": 1.0}
_fading = []            # [channel, level] of the previous track
_MUSIC_CHANNELS = 4


def _Clip(name):
    if name not in _clips:
        path = FOLDER + name + ".wav"
        clip = None
        if pygame.mixer.get_init() and os.path.exists(path):
            clip = AudioClip(path)
        elif pygame.mixer.get_init():
            Log(f"Missing sound: {name}", LOG_WARNINGS)
        _clips[name] = clip
    return _clips[name]


def Setup():
    if pygame.mixer.get_init() and pygame.mixer.get_num_channels() < 32:
        pygame.mixer.set_num_channels(32)
        pygame.mixer.set_reserved(_MUSIC_CHANNELS)


def Sfx(name, volume=1.0):
    clip = _Clip(name)
    now = pygame.time.get_ticks()
    if clip is None or save["sfx"] == 0 or now - _recent.get(name, -1000) < 35:
        return
    _recent[name] = now
    channel = pygame.mixer.find_channel()
    if channel:
        channel.play(clip.GetSound())
        channel.set_volume(volume * (save["sfx"] / 10) ** 1.5)


def Music(name, full=True):
    """Switches track, or between the calm and full mix of the current one."""
    _music["full"] = full
    Setup()
    if name == _music["name"] or not pygame.mixer.get_init():
        return
    _fading.extend([channel, level] for channel, level in zip(_music["channels"], _music["levels"]))
    _music["name"] = name
    _music["channels"] = []
    _music["levels"] = [0.0, 0.0]
    if name == "none":
        return
    busy = [entry[0] for entry in _fading]
    free = [pygame.mixer.Channel(i) for i in range(_MUSIC_CHANNELS)]
    names = [f"music_{name}_calm", f"music_{name}"] if name.startswith("act") else [f"music_{name}"]
    clips = [_Clip(n) for n in names]
    if None in clips:
        return
    # Two tracks fade at most, so take the pair of channels the last one didn't use.
    pair = [c for c in free if not any(c is b or _SameChannel(c, b) for b in busy)][:len(clips)]
    if len(pair) < len(clips):
        for entry in _fading:
            entry[0].stop()
        _fading.clear()
        pair = free[:len(clips)]
    for channel, clip in zip(pair, clips):
        channel.set_volume(0)
        channel.play(clip.GetSound(), loops=0 if name in ("win",) else -1)
        channel.set_volume(0)
    _music["channels"] = pair


def _SameChannel(a, b):
    return getattr(a, "id", a) == getattr(b, "id", b)


class MusicSystem(EntitySystem):
    """Moves music volumes towards where they should be."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True

    def Update(self, currentScene : Scene):
        clock = getattr(currentScene, "clock", None)
        quiet = 0.35 if clock and clock.paused else 1.0
        dt = min(0.05, self.game.deltaTime)
        volume = (save["music"] / 10) ** 1.5 * 0.8
        _music["duck"] += (quiet - _music["duck"]) * min(1, dt * 8)
        channels = _music["channels"]
        for i, channel in enumerate(channels):
            wanted = 1.0 if len(channels) == 1 or (i == 1) == _music["full"] else 0.0
            level = _music["levels"][i]
            step = dt / 0.7
            level = min(wanted, level + step) if level < wanted else max(wanted, level - step)
            _music["levels"][i] = level
            channel.set_volume(level * volume * _music["duck"])
        for entry in _fading[:]:
            entry[1] -= dt / 0.5
            if entry[1] <= 0:
                entry[0].stop()
                _fading.remove(entry)
            else:
                entry[0].set_volume(entry[1] * volume)
