"""Sound effects and music. The engine's AudioSystem can't change a volume while playing or loop without a gap,
so this drives pygame's mixer channels directly."""
import random

import pygame

from engine.tools.platform import IsHeadless
from game.undermost.settings import Settings

VARIANTS = {"dig": 3, "break": 3}
MUSIC_CHANNELS = 2
JET_CHANNEL = 2


class Sound:
    _sounds = {}
    _playing = ()       # Names on the music channels
    _layerVolume = [1.0, 0.0]
    _lastPlayed = {}
    _ready = False

    @staticmethod
    def _Load(name):
        if name not in Sound._sounds:
            Sound._sounds[name] = pygame.mixer.Sound(f"game/undermost/audio/{name}.ogg")
        return Sound._sounds[name]

    @staticmethod
    def _Available():
        if IsHeadless() or not pygame.mixer.get_init():
            return False
        if not Sound._ready:
            pygame.mixer.set_num_channels(28)
            pygame.mixer.set_reserved(MUSIC_CHANNELS + 1)
            Sound._ready = True
        return True

    @staticmethod
    def Play(name, volume=1.0, gap=0.03):
        if not Sound._Available():
            return
        now = pygame.time.get_ticks()
        if now - Sound._lastPlayed.get(name, -10000) < gap * 1000: # Many at once would only be loud
            return
        Sound._lastPlayed[name] = now
        clip = Sound._Load(f"{name}{random.randrange(VARIANTS[name])}" if name in VARIANTS else name)
        channel = pygame.mixer.find_channel()
        if channel:
            channel.set_volume(volume * Settings.values["sfx"])
            channel.play(clip)

    @staticmethod
    def Music(*names, loops=-1):
        if not Sound._Available() or Sound._playing == names:
            return
        Sound._playing = names
        Sound._layerVolume = [1.0, 0.0]
        clips = [Sound._Load(name) for name in names] # Load first, so that the layers start together
        for i in range(MUSIC_CHANNELS):
            pygame.mixer.Channel(i).stop()
        for i, clip in enumerate(clips):
            pygame.mixer.Channel(i).play(clip, loops=loops)
        Sound.RefreshVolume()

    @staticmethod
    def SetLayer(index, volume):
        if abs(Sound._layerVolume[index] - volume) > 0.004:
            Sound._layerVolume[index] = volume
            Sound.RefreshVolume()

    @staticmethod
    def GetLayer(index):
        return Sound._layerVolume[index]

    @staticmethod
    def RefreshVolume():
        if Sound._Available():
            for i in range(MUSIC_CHANNELS):
                pygame.mixer.Channel(i).set_volume(Sound._layerVolume[i] * Settings.values["music"])

    @staticmethod
    def Jet(on):
        if not Sound._Available():
            return
        channel = pygame.mixer.Channel(JET_CHANNEL)
        if on and not channel.get_busy():
            channel.play(Sound._Load("jet"), loops=-1, fade_ms=60)
        elif not on and channel.get_busy():
            channel.stop()
        channel.set_volume(0.45 * Settings.values["sfx"])
