import random

from engine.ecs import EntitySystem, Scene
from game.keeptime.constants import CellCentre, COLUMNS, GOLD, INK_SOFT
from game.keeptime.instruments import INSTRUMENTS
from game.keeptime.performance import Performance, SHOW
from game.keeptime.prefabs.stageprefabs import CreateNote
from game.keeptime.prefabs.uiprefabs import CreateLabel, CreateTextButton
from game.keeptime.save import save
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.soundsystem import SoundSystem

LOOPS = 4   # Times through each piece, which is once through its chords


class ConcertSystem(EntitySystem):
    """Plays back the music that the player wrote to defend themselves, one movement after another."""
    def __init__(self):
        super().__init__([])
        self.pieces = []
        self.current = -1
        self.finished = False

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._conductor = currentScene.GetSystemByClass(ConductorSystem)
        self._conductor.onPulse.insert(0, self.OnPulse)
        self._effects = currentScene.GetSystemByClass(EffectSystem)
        self.pieces = [index for index in range(3) if save.pieces.get(str(index))]
        self._title = CreateLabel(currentScene, "", 640, 32, 30, bold=True, italic=True)
        self._subtitle = CreateLabel(currentScene, "", 640, 60, 15, INK_SOFT, italic=True)

    def OnPulse(self, pulse):
        if (pulse - 1) % (COLUMNS * LOOPS) == 0 and not self.finished:
            self.NextPiece()

    def NextPiece(self):
        self.current += 1
        if self.current >= len(self.pieces):
            self.Finish()
            return
        for note in self._scene.GetNotes():
            self._scene.Remove(note.parentEntity)
        index = self.pieces[self.current]
        self._scene.stage = Performance(index, phase=SHOW)
        self._scene.SetPage(index + 1)
        for kind, column, row, level in save.pieces[str(index)]:
            if kind in INSTRUMENTS:
                CreateNote(self._scene, kind, column, row, level)
                for _ in range(3):  # Paint, as there would have been by the end of the battle
                    x, y = CellCentre(column, row)
                    self._effects.Splat((x + random.uniform(-110, 110), y + random.uniform(-80, 80)), INSTRUMENTS[kind].color,
                                        random.uniform(0.7, 1.6))
        movement = self._scene.stage.movement
        self._title.SetText(f"{movement.numeral}. {movement.title}")
        self._subtitle.SetText("composed under attack, by you")

    def Finish(self):
        """The last piece carries on underneath."""
        self.finished = True
        self._title.SetText("Fin.")
        self._subtitle.SetText("You kept time. Thank you for playing!")
        SoundSystem.Sound("applause")
        self._effects.Words([0, -40], "Bravo!", GOLD, 64)
        CreateTextButton(self._scene, 640, 672, "Take a bow", self._scene.pause.GoToMenu, 260, fill=(252, 222, 142))

    def Update(self, currentScene: Scene):
        if self.finished and self._conductor.fraction < 0.05 and self._conductor.pulse % 8 == 1:
            for note in currentScene.GetNotes():
                self._effects.Burst(note.parentEntity.position, INSTRUMENTS[note.kind].color, 2)
