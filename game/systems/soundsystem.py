import pygame

from engine.ecs import EntitySystem, Scene
from game import session


class SoundSystem(EntitySystem):
    """Plays the scene's music and all sound effects.
    The engine's AudioSystem can't change the volume of a playing sound, or loop without a gap, so this drives the mixer itself."""
    _sounds = {}
    _playing = None         # Music that is loaded, kept between scenes so the same tune carries on
    _lastPlayed = {}

    def __init__(self, music=None):
        super().__init__()
        self.removeOnHeadless = True
        self.music = music

    def OnEnable(self, currentScene : Scene):
        SoundSystem.SetMusic(self.music)

    @staticmethod
    def SetMusic(name, loop=True):
        if not pygame.mixer.get_init():
            return
        if name != SoundSystem._playing:
            SoundSystem._playing = name
            if name is None:
                pygame.mixer.music.fadeout(400)
                return
            pygame.mixer.music.load(f"game/audio/{name}.wav")
            pygame.mixer.music.play(-1 if loop else 0, fade_ms=300 if loop else 0)
        SoundSystem.UpdateVolume()

    @staticmethod
    def UpdateVolume(duck=1.0):
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume((session.settings["music"] / 10) ** 1.5 * 0.75 * duck)

    @staticmethod
    def Play(name, volume=1.0, gap=0.045):
        """gap stops a crowd making the same sound many times at once."""
        level = (session.settings["sound"] / 10) ** 1.5 * volume
        if not pygame.mixer.get_init() or level <= 0:
            return
        now = pygame.time.get_ticks()
        if now - SoundSystem._lastPlayed.get(name, -9999) < gap * 1000:
            return
        SoundSystem._lastPlayed[name] = now
        if name not in SoundSystem._sounds:
            SoundSystem._sounds[name] = pygame.mixer.Sound(f"game/audio/{name}.wav")
        channel = pygame.mixer.find_channel()
        if channel:
            channel.set_volume(min(level, 1.0))
            channel.play(SoundSystem._sounds[name])
