import pygame

from engine.ecs import EntitySystem, Scene
from engine.tools.platform import IsHeadless
from game.leadthemhome.save import save
from game.leadthemhome.systems.clocksystem import GameClock

MUSIC = ("music_base", "music_melody", "music_drums", "music_danger", "music_dawn")
AMBIENCE = ("sea", "rain", "burn")


class SoundtrackSystem(EntitySystem):
    """Plays every music stem and ambience loop at once, all the time, and only ever changes how loud each one is.

    The stems were written to line up (see tools/makeaudio.py), and they carry on from scene to scene.
    """
    _channels = {}
    _volumes = {}

    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.targets = {}

    def OnEnable(self, currentScene: Scene):
        if SoundtrackSystem._channels or IsHeadless() or not pygame.mixer.get_init():
            return
        loops = MUSIC + AMBIENCE
        pygame.mixer.set_num_channels(40)
        pygame.mixer.set_reserved(len(loops))  # Keeps sound effects off these channels
        sounds = [pygame.mixer.Sound(f"game/leadthemhome/audio/{name}.ogg") for name in loops]
        for i, name in enumerate(loops):
            channel = pygame.mixer.Channel(i)
            channel.set_volume(0)
            SoundtrackSystem._channels[name] = channel
            SoundtrackSystem._volumes[name] = 0.0
        for channel, sound in zip(SoundtrackSystem._channels.values(), sounds):
            channel.play(sound, loops=-1)
        for channel in SoundtrackSystem._channels.values():
            channel.set_volume(0)  # play() resets it

    def Set(self, **targets):
        """Volumes from 0 to 1 by loop name. Anything not mentioned keeps its target, which starts at 0."""
        self.targets.update(targets)

    def Update(self, currentScene: Scene):
        for name, channel in SoundtrackSystem._channels.items():
            target = self.targets.get(name, 0.0)
            if GameClock.paused:
                target *= 0.0 if name == "burn" else 0.35
            speed = 12 if name == "burn" else 1.6
            volume = SoundtrackSystem._volumes[name]
            volume += (target - volume) * min(1, GameClock.rawDt * speed)
            SoundtrackSystem._volumes[name] = volume
            channel.set_volume(volume * (save.musicVolume if name in MUSIC else save.sfxVolume))
