from game.keeptime.performance import Performance
from game.keeptime.scenes.staffscene import StaffScene
from game.keeptime.systems.accentsystem import AccentSystem
from game.keeptime.systems.composesystem import ComposeSystem
from game.keeptime.systems.hudsystem import HudSystem
from game.keeptime.systems.wavesystem import WaveSystem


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
