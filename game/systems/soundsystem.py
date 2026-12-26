import pygame

from engine.components.audioplayer import AudioPlayer
from engine.ecs import EntitySystem, Scene
from engine.prefabs.audio.AudioSinglePrefab import CreateAudioSingle
from game import save
from game.assets import GetClip

MUSIC_VOLUMES = {"calm": 0.75, "busy": 0.55, "boss": 0.6}


class SoundSystem(EntitySystem):
    """Sound effects, and music in three layers that play in step and fade in and out separately.
    Playback itself is done by the engine's AudioSystem, which the scene also needs."""
    def __init__(self, layers=("calm",)):
        super().__init__([])
        self.removeOnHeadless = True
        self.targets = {name: 1.0 if name in layers else 0.0 for name in MUSIC_VOLUMES}
        self.duck = 1.0
        self._scene = None
        self._levels = {}
        self._players = {}
        self._lastPlayed = {}

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        pygame.mixer.set_num_channels(32)
        for name in MUSIC_VOLUMES:
            player = AudioPlayer(GetClip("music_" + name), playOnStart=True, volume=0)
            player.loops = True
            self._players[name] = player
            self._levels[name] = 0.0
            currentScene.CreateEntity("Music " + name, [0, 0], [player])

    def SetLayers(self, *names):
        for name in self.targets:
            self.targets[name] = 1.0 if name in names else 0.0

    def Update(self, currentScene : Scene):
        for name, player in self._players.items():
            target = self.targets[name] * self.duck
            step = self.game.deltaTime * 0.9
            self._levels[name] += max(-step, min(step, target - self._levels[name]))
            player._volume = self._levels[name] * MUSIC_VOLUMES[name] * save.data["music"] / 10
            player.GetSound()       # Applies the volume to the sound while it plays

    def Play(self, name, volume=1.0):
        # The same sound twice in one moment is only louder, not better.
        now = pygame.time.get_ticks()
        if save.data["sound"] == 0 or now - self._lastPlayed.get(name, -1000) < 45:
            return
        self._lastPlayed[name] = now
        CreateAudioSingle(self._scene, "Sound " + name, GetClip(name), volume * save.data["sound"] / 10)
