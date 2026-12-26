"""Music stems and sound effects.

The engine's AudioSystem restarts loops by polling, which leaves a gap, and it can't fade or keep layers in time.
So music plays here on reserved mixer channels that outlive any one scene."""
from functools import lru_cache

import pygame

from engine.tools.platform import IsHeadless
from game.tilldeath.save import save

SONGS = {"menu": ("menu",), "field1": ("field1_base", "field1_drums", "field1_tune"),
         "field2": ("field2_base", "field2_drums", "field2_tune")}
STEMS = 3
MUSIC_GAIN = 0.75
SOUND_GAIN = 0.9


class AudioDirector:
    def __init__(self):
        self._ready = False
        self._song = None
        self._next = None
        self._level = 0.0           # Fades the whole song when changing track.
        self._stems = [0.0] * STEMS
        self._targets = [1.0] * STEMS
        self._duck = self._duckTarget = 1.0

    def _Prepare(self):
        if not self._ready and pygame.mixer.get_init():
            pygame.mixer.set_num_channels(28)
            pygame.mixer.set_reserved(STEMS)
            self._ready = True
        return self._ready

    @lru_cache(maxsize=None)
    def _Sound(self, name):
        return pygame.mixer.Sound(f"game/tilldeath/audio/{name}.wav")

    def Preload(self):
        if self._Prepare():
            for name in ("jump", "land", "pick", "bounce", "plant", "die", "grow1", "grow2", "grow3", "ripe", "compost", "deliver",
                         "bell", "dash", "crumble", "dawn", "win", "lose", "swap", "deny", "coin", "star", "caw"):
                self._Sound(name)

    def Play(self, name, volume=1.0):
        if IsHeadless() or not self._Prepare() or not save.data["sound"]:
            return
        channel = self._Sound(name).play()
        if channel:
            channel.set_volume(volume * SOUND_GAIN * save.data["sound"] / 10)

    def Music(self, song, stems=(1.0, 1.0, 1.0)):
        if self._Prepare():         # Loaded now, behind the scene's opening iris, not when the fade ends mid-play.
            for stem in SONGS[song]:
                self._Sound(stem)
        self._targets = list(stems)
        if song != self._song and song != self._next:
            self._next = song
        elif song == self._song:
            self._next = None

    def SetStems(self, stems):
        self._targets = list(stems)

    def Duck(self, amount):
        self._duckTarget = amount

    def Update(self, dt):
        if IsHeadless() or not self._Prepare():
            return
        if self._next:
            self._level = max(0.0, self._level - dt * 2.5) if self._song else 0.0
            if self._level <= 0:
                self._song, self._next = self._next, None
                self._stems = [self._targets[0]] + [0.0] * (STEMS - 1)
                for i in range(STEMS):
                    pygame.mixer.Channel(i).stop()
                for i, stem in enumerate(SONGS[self._song]):
                    channel = pygame.mixer.Channel(i)
                    channel.set_volume(0)
                    channel.play(self._Sound(stem), loops=-1)
        else:
            self._level = min(1.0, self._level + dt * 2)
        self._duck += max(-dt * 5, min(dt * 2.5, self._duckTarget - self._duck))
        for i in range(STEMS):
            self._stems[i] += max(-dt * 1.2, min(dt * 1.2, self._targets[i] - self._stems[i]))
            pygame.mixer.Channel(i).set_volume(
                self._stems[i] * self._level * self._duck * MUSIC_GAIN * save.data["music"] / 10)


audio = AudioDirector()
