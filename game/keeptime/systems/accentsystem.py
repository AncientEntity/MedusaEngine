from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.keeptime.constants import GOLD
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.notesystem import NoteSystem
from game.keeptime.systems.soundsystem import SoundSystem

WINDOW = 0.11               # Seconds either side of a note
GROOVE_PER_ACCENT = 1 / 24
FORTISSIMO_STEPS = 32


class AccentSystem(EntitySystem):
    """Playing along: pressing the key in time with the notes hits harder, and earns a second playhead."""
    def __init__(self):
        super().__init__([])

    def OnEnable(self, currentScene: Scene):
        self._conductor = currentScene.GetSystemByClass(ConductorSystem)
        self._effects = currentScene.GetSystemByClass(EffectSystem)
        self._notes = currentScene.GetSystemByClass(NoteSystem)

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        if not stage.running:
            return
        if Input.ActionDown("accent"):
            self.TryAccent(stage)
        if Input.ActionDown("fortissimo"):
            self.TryFortissimo(stage)

    def TryAccent(self, stage):
        notes = self._notes
        untilNext = (1 - self._conductor.fraction) * self._conductor.StepSeconds(stage)
        if notes.lastPlayed and notes.clock - notes.lastTime <= WINDOW:
            position = notes.lastPlayed[0][0].parentEntity.position
            notes.Accent()
        elif not notes.pendingAccent and untilNext <= WINDOW and self._conductor.heldSteps == 0 and \
                notes.NotesIn(self._conductor.column + 1):
            position = notes.NotesIn(self._conductor.column + 1)[0].parentEntity.position
            notes.pendingAccent = True
        else:
            SoundSystem.Sound("miss", 0.7)
            stage.groove = max(0, stage.groove - 0.05) if stage.groove < 1 else 1
            return
        stage.accents += 1
        SoundSystem.Sound("accent")
        self._effects.Words([position[0], position[1] - 50], "!", GOLD, 28)
        if stage.fighting and stage.groove < 1:
            stage.groove = min(1, stage.groove + GROOVE_PER_ACCENT)
            if stage.groove > 0.999:
                stage.groove = 1
                SoundSystem.Sound("ready")

    def TryFortissimo(self, stage):
        if stage.groove < 1 or not stage.fighting:
            SoundSystem.Sound("no")
            return
        stage.groove = 0
        stage.fortissimo = FORTISSIMO_STEPS
        SoundSystem.Sound("fortissimo")
        self._effects.Shake(8)
        self._effects.Words([0, -60], "FORTISSIMO!", GOLD, 56)
