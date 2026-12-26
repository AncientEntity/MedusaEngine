from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.keeptime.constants import GOLD, RED, SCREEN_SIZE
from game.keeptime.movements import EndlessHealth, EndlessWave
from game.keeptime.performance import COMPOSING, PLAYING, WON
from game.keeptime.rests import RESTS
from game.keeptime.save import save
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.restsystem import RestSystem
from game.keeptime.systems.soundsystem import SoundSystem

EARLY_BONUS = 15


class WaveSystem(EntitySystem):
    """Sends in the rests, and decides when a wave or the level is over."""
    def __init__(self):
        super().__init__([])
        self._scene = None

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._conductor = currentScene.GetSystemByClass(ConductorSystem)
        self._conductor.onPulse.append(self.OnPulse)
        self._effects = currentScene.GetSystemByClass(EffectSystem)

    def GetWave(self, index):
        """What's in a wave, or None if there aren't that many."""
        stage = self._scene.stage
        if stage.endless:
            return EndlessWave(index)
        return stage.movement.waves[index] if index < len(stage.movement.waves) else None

    def CanStart(self):
        stage = self._scene.stage
        return stage.running and not stage.spawns and self.GetWave(stage.wave) is not None

    def StartWave(self):
        """The next wave can be started before the last is beaten, for a little extra ink."""
        stage = self._scene.stage
        if not self.CanStart():
            SoundSystem.Sound("no")
            return
        if stage.phase == PLAYING:
            stage.ink += EARLY_BONUS
            self._effects.Words([0, 0], f"Bravo! +{EARLY_BONUS} ink", GOLD, 26)
        wave = self.GetWave(stage.wave)
        stage.wave += 1
        stage.phase = PLAYING
        start = (self._conductor.pulse // 4 + 2) * 4 + 1  # Come in on a beat
        for kind, count, gap, delay, path in wave:
            for i in range(count):
                stage.spawns.append((start + delay + i * gap, kind, path % len(stage.movement.paths)))
        stage.spawns.sort()
        SoundSystem.Sound("wave", 0.8)
        if any(RESTS[kind].boss for kind, *_ in wave):
            boss = next(RESTS[kind] for kind, *_ in wave if RESTS[kind].boss)
            SoundSystem.Sound("boss")
            self._effects.Shake(14)
            self._effects.Words([0, -SCREEN_SIZE[1] * 0.1], boss.name, RED, 54)

    def OnPulse(self, pulse):
        stage = self._scene.stage
        if stage.phase != PLAYING:
            return
        while stage.spawns and stage.spawns[0][0] <= pulse:
            _, kind, path = stage.spawns.pop(0)
            scale = EndlessHealth(stage.wave - 1) if stage.endless else 1
            self._scene.GetSystemByClass(RestSystem).Spawn(kind, stage.movement.paths[path], scale)

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        if Input.ActionDown("next wave") and stage.running:
            self.StartWave()
        if stage.phase == PLAYING and not stage.paused and not stage.spawns and not currentScene.AnyRests():
            self.EndWave(stage)

    def EndWave(self, stage):
        if self.GetWave(stage.wave) is None:
            stage.phase = WON
            stage.fortissimo = 0
            SoundSystem.Sound("applause")
            save.stars[stage.movementIndex] = max(save.stars[stage.movementIndex], stage.stars)
            save.pieces[str(stage.movementIndex)] = [[note.kind, note.column, note.row, note.level]
                                                     for note in self._scene.GetNotes()]
            save.Store()
            return
        stage.phase = COMPOSING
        bonus = 20 + stage.wave * 5
        stage.ink += bonus
        SoundSystem.Sound("clear")
        self._effects.Words([0, -40], f"Wave cleared! +{bonus} ink", GOLD, 32)
        if stage.endless and stage.wave > save.bestEndless:
            save.bestEndless = stage.wave
            save.Store()
