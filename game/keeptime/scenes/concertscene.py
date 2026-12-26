from game.keeptime.performance import Performance, SHOW
from game.keeptime.prefabs.uiprefabs import CreateTextButton
from game.keeptime.scenes.staffscene import StaffScene
from game.keeptime.systems.concertsystem import ConcertSystem


class ConcertScene(StaffScene):
    """The ending."""
    def __init__(self):
        super().__init__(Performance(0, phase=SHOW), [ConcertSystem()])
        self.name = "Concert"

    def Init(self):
        super().Init()
        self.SetPage(1)
        self.CreateKeep(4)
        CreateTextButton(self, 1160, 35, "Leave", self.pause.GoToMenu, 88, 36, size=17)
