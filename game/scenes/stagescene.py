from game.performance import Performance
from game.scenes.staffscene import StaffScene
from game.systems.accentsystem import AccentSystem
from game.systems.composesystem import ComposeSystem
from game.systems.hudsystem import HudSystem
from game.systems.wavesystem import WaveSystem


class StageScene(StaffScene):
    """A level. Set Performance.nextMovement before loading it."""
    def __init__(self):
        super().__init__(Performance(Performance.nextMovement, Performance.nextEndless),
                         [AccentSystem(), WaveSystem(), ComposeSystem(), HudSystem()])
        self.name = "Stage"

    def Init(self):
        super().Init()
        self.SetPage(self.stage.movementIndex + 1)
        self.CreateKeep(self.stage.movement.keepRow)
