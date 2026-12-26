import pygame

from engine.datatypes.audioclip import AudioClip
from engine.ecs import EntitySystem, Scene
from engine.tools.platform import IsHeadless
from game.keeptime.constants import COLUMNS
from game.keeptime.save import save


MASTER = 0.62       # Leaves room for a full page of notes at once without distorting


class SoundSystem(EntitySystem):
    """
    Plays sounds straight away. The engine's AudioSystem starts them on a later frame and can't overlap a clip with
    itself, which is no good when the sounds are the music.
    """
    _clips = {}

    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True

    def OnEnable(self, currentScene: Scene):
        pygame.mixer.set_num_channels(48)

    def OnDisable(self, currentScene: Scene):
        pygame.mixer.fadeout(500)

    @staticmethod
    def Preload(names):
        for name in names:
            SoundSystem._Load(name)

    @staticmethod
    def _Load(name):
        if name not in SoundSystem._clips:
            SoundSystem._clips[name] = AudioClip(f"game/keeptime/audio/{name}.ogg")
        return SoundSystem._clips[name].GetSound()

    @staticmethod
    def _Play(name, volume, pan):
        if IsHeadless() or not pygame.mixer.get_init() or volume <= 0:
            return
        volume *= MASTER
        channel = SoundSystem._Load(name).play()
        if channel:  # None if there are already too many
            channel.set_volume(volume * min(1, 1 - pan), volume * min(1, 1 + pan))

    @staticmethod
    def Sound(name, volume=1.0, pan=0.0):
        SoundSystem._Play(name, volume * save.sounds, pan)

    @staticmethod
    def Music(name, volume=1.0, pan=0.0):
        SoundSystem._Play(name, volume * save.music, pan)

    @staticmethod
    def Pan(column):
        """Notes come from their side of the page."""
        return (column / (COLUMNS - 1) - 0.5) * 0.8
