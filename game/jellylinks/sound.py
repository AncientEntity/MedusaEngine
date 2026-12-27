import pygame

from engine.datatypes.audioclip import AudioClip
from engine.prefabs.audio.AudioSinglePrefab import CreateAudioSingle
from engine.tools.platform import IsHeadless
from game.jellylinks.save import save

MUSIC_LEVEL = 0.55

_clips = {}


def PlaySound(currentScene, name, volume=1.0):
    """Plays game/jellylinks/audio/sfx_<name>.ogg once. The scene needs an AudioSystem."""
    volume *= save.settings["sound"]
    if IsHeadless() or volume <= 0:
        return
    _PlayClip(currentScene, "sfx_" + name, volume)


def PlayJingle(currentScene, name):
    if IsHeadless() or save.settings["music"] <= 0:
        return
    clip = _PlayClip(currentScene, "music_" + name, save.settings["music"] * MUSIC_LEVEL * 1.2)
    Music.Duck(clip.sound.get_length())


def _PlayClip(currentScene, name, volume):
    if name not in _clips:
        _clips[name] = AudioClip(f"game/jellylinks/audio/{name}.ogg")
    CreateAudioSingle(currentScene, "Sound " + name, _clips[name], min(1.0, volume))
    return _clips[name]


class Music:
    """The looping song. Unlike an AudioPlayer it isn't tied to a scene, so it plays on through scene changes."""
    current = None
    duckTime = 0.0
    level = 1.0

    @staticmethod
    def Play(name):
        if IsHeadless() or Music.current == name:
            return
        Music.current = name
        pygame.mixer.music.load(f"game/jellylinks/audio/music_{name}.ogg")
        pygame.mixer.music.play(-1)
        Music.duckTime = 0.0
        Music.level = 1.0
        Music._Apply()

    @staticmethod
    def Duck(seconds):
        Music.duckTime = seconds

    @staticmethod
    def Tick(deltaTime):
        Music.duckTime = max(0.0, Music.duckTime - deltaTime)
        target = 0.0 if Music.duckTime > 0 else 1.0
        speed = 5.0 if target < Music.level else 1.2
        Music.level += max(-speed * deltaTime, min(speed * deltaTime, target - Music.level))
        Music._Apply()

    @staticmethod
    def _Apply():
        if not IsHeadless():
            pygame.mixer.music.set_volume(save.settings["music"] * MUSIC_LEVEL * Music.level)
