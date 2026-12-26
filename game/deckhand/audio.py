"""Sound effects and layered music.

The engine's AudioSystem restarts a loop by timing it, which leaves a gap, and stops everything when a scene ends. The
music here is played by the mixer itself with loops=-1 so the seam is exact. A song is a few stems that start together;
changing the mood only changes their volumes, so it never loses the beat."""
import os
import random

import pygame

from game.deckhand.save import Save

FOLDER = "game/deckhand/audio/"

SONGS = {       # song : stems
    "menu": ["menu"],
    "voyage": ["voyage_calm", "voyage_drive"],
    "boss": ["boss_calm", "boss_drive"],
    "end": ["end"],
}
SFX_CHANNELS = 14


class Audio:
    _sounds = {}
    _ready = None
    _song = None
    _stems = []         # [channel, current volume, target volume]
    _fading = []
    mood = 0.0          # 0 calm while fishing, 1 driving while throwing
    duck = 1.0
    _bank = 0
    loopId = None

    @staticmethod
    def _Init():
        if Audio._ready is None:
            Audio._ready = bool(pygame.mixer.get_init())
            if Audio._ready:
                pygame.mixer.set_num_channels(SFX_CHANNELS + 4)
                pygame.mixer.set_reserved(4)
        return Audio._ready

    @staticmethod
    def Load(name):
        if name not in Audio._sounds:
            Audio._sounds[name] = pygame.mixer.Sound(f"{FOLDER}{name}.wav")
        return Audio._sounds[name]

    @staticmethod
    def Play(name, volume=1.0, variants=1):
        if not Audio._Init() or Save.data["sound"] == 0:
            return
        if variants > 1:
            name = f"{name}{random.randrange(variants)}"
        channel = Audio.Load(name).play()
        if channel:
            channel.set_volume(volume * (Save.data["sound"] / 10) ** 1.5)

    @staticmethod
    def Preload():
        """Loads everything up front, so no sound or song causes a hitch during play."""
        if Audio._Init():
            for file in os.listdir(FOLDER):
                if file.endswith(".wav"):
                    Audio.Load(file[:-4])

    # ---- music
    @staticmethod
    def Music(song):
        if not Audio._Init() or Audio._song == song:
            return
        Audio._song = song
        for stem in Audio._stems:
            stem[2] = 0
            Audio._fading.append(stem)
        Audio._stems = []
        if not song:
            return
        # Two banks of two channels, so the old song can fade out under the new one.
        Audio._bank = 1 - Audio._bank
        channels = [pygame.mixer.Channel(Audio._bank * 2 + i) for i in range(len(SONGS[song]))]
        Audio._fading = [f for f in Audio._fading if f[0] not in channels]
        sounds = [Audio.Load(name) for name in SONGS[song]]
        for channel, sound in zip(channels, sounds):
            channel.stop()
            channel.set_volume(0)
        for channel, sound in zip(channels, sounds):
            channel.play(sound, loops=-1)
            channel.set_volume(0)
            Audio._stems.append([channel, 0.0, 1.0])

    @staticmethod
    def Tick(dt):
        if not Audio._ready:
            return
        master = (Save.data["music"] / 10) ** 1.5 * Audio.duck
        for i, stem in enumerate(Audio._stems):
            stem[2] = 1.0 if i == 0 else Audio.mood
            stem[1] += (stem[2] - stem[1]) * min(1, dt * 2.5)
            stem[0].set_volume(stem[1] * master)
        for stem in Audio._fading[:]:
            stem[1] -= dt * 1.5
            if stem[1] <= 0:
                stem[0].stop()
                Audio._fading.remove(stem)
            else:
                stem[0].set_volume(stem[1] * master)
