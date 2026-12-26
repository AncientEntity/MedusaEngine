"""Sound effects, layered music and the engine note.

The engine's AudioSystem restarts loops a frame late, which leaves a gap, so looping sounds here go straight to
mixer channels with loops=-1. Music layers are the same length and start together, so fading between them stays in time."""
import os

import pygame

from engine.ecs import EntitySystem
from game.deadheat.save import Save

FOLDER = "game/deadheat/audio/"
# Mode -> volume of each layer
MIXES = {
    "menu": {"menu": 0.9},
    "leads": {"bass": 0.8, "keys": 0.7},
    "think": {"bass": 0.35, "keys": 0.3},
    "lap": {"bass": 0.8, "heat": 0.75},
    "chase": {"bass": 0.85, "heat": 0.9, "keys": 0.5},
    "silence": {},
}
GEARS = 6


class Audio:
    sounds = {}
    ready = False
    mode = None
    _levels = {}
    _channels = {}
    _duck = 1.0

    @staticmethod
    def Init():
        if Audio.ready or not pygame.mixer.get_init():
            return
        pygame.mixer.set_num_channels(40)
        pygame.mixer.set_reserved(16)  # Loops own these. Effects use the rest.
        for file in os.listdir(FOLDER):
            if file.endswith(".ogg"):
                Audio.sounds[file[:-4]] = pygame.mixer.Sound(FOLDER + file)
        for i, name in enumerate(["menu", "bass", "keys", "heat", "screech", "rain"] + [f"engine{g}" for g in range(GEARS)]):
            Audio._channels[name] = pygame.mixer.Channel(i)
            Audio._levels[name] = 0.0
        for name in ("bass", "keys", "heat", "menu", "screech", "rain", *[f"engine{g}" for g in range(GEARS)]):
            if name in Audio.sounds:
                Audio._channels[name].play(Audio.sounds[name], loops=-1)
                Audio._channels[name].set_volume(0)
        Audio.ready = True

    @staticmethod
    def Play(name, volume=1.0, pan=0.0):
        if not Audio.ready or name not in Audio.sounds or Save.sound == 0:
            return
        channel = pygame.mixer.find_channel()
        if channel is None:
            return
        channel.play(Audio.sounds[name])
        level = volume * (Save.sound / 10) ** 1.5
        channel.set_volume(level * min(1, 1 - pan), level * min(1, 1 + pan))

    @staticmethod
    def Music(mode):
        if mode != Audio.mode:
            if mode in ("leads", "lap", "chase") and Audio.mode in (None, "menu", "silence"):
                for name in ("bass", "keys", "heat"):  # From the top, together
                    if Audio.ready and name in Audio.sounds:
                        Audio._channels[name].play(Audio.sounds[name], loops=-1)
                        Audio._channels[name].set_volume(0)
                        Audio._levels[name] = 0.0
            Audio.mode = mode


class SoundSystem(EntitySystem):
    """Fades loops towards what the scene asks for each frame."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.engine = 0.0     # 0 to 1 speed of the player's car, or None for no engine
        self.throttle = 0.0
        self.screech = 0.0
        self.rain = 0.0
        self.duck = 1.0

    def OnEnable(self, currentScene):
        Audio.Init()

    def Update(self, currentScene):
        if not Audio.ready:
            return
        dt = self.game.deltaTime
        music = (Save.music / 10) ** 1.5 * 0.8 * self.duck
        effects = (Save.sound / 10) ** 1.5
        wanted = {name: 0.0 for name in Audio._channels}
        for name, level in MIXES.get(Audio.mode, {}).items():
            wanted[name] = level * music
        wanted["screech"] = self.screech * 0.34 * effects
        wanted["rain"] = self.rain * 0.30 * effects
        if self.engine is not None:
            gear = min(1.0, max(0.0, self.engine)) * (GEARS - 1)
            for g in range(GEARS):
                wanted[f"engine{g}"] = max(0.0, 1 - abs(gear - g)) * (0.16 + 0.12 * self.throttle) * effects
        for name, target in wanted.items():
            rate = 1.6 if name in ("menu", "bass", "keys", "heat", "rain") else 9.0
            level = Audio._levels[name]
            level += max(-rate * dt, min(rate * dt, target - level))
            if level != Audio._levels[name]:
                Audio._levels[name] = level
                Audio._channels[name].set_volume(level)
