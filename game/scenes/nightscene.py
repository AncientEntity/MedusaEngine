from game import save
from game.runstate import RunState
from game.scenes.stitchscene import StitchScene
from game.systems.choicesystem import ChoiceSystem
from game.systems.hoursystem import HourSystem
from game.systems.hudsystem import HudSystem
from game.systems.pausesystem import PauseSystem


class NightScene(StitchScene):
    endless = False

    def __init__(self):
        self.hours = HourSystem()
        self.choices = ChoiceSystem(clickable=False)    # Clicking is for dashing here
        super().__init__(RunState(self.endless), extraSystems=(
            self.choices, self.hours, HudSystem(), PauseSystem(self.Restart, self.GoToMenu)))
        self.name = "Night"
        self.cats.onHurt = self.OnCatHurt

    def Start(self):
        super().Start()
        self.hours.StartHour()

    def OnCatHurt(self):
        if self.run.lives <= 0:
            self.hours.Lose()

    def Restart(self):
        self.game.LoadScene(type(self))

    def GoToMenu(self):
        from game.scenes.menuscene import MenuScene
        self.game.LoadScene(MenuScene)

    def Finish(self):
        self.fade.Close(self._ShowMorning)

    def _ShowMorning(self):
        from game.scenes.morningscene import MorningScene
        run = self.run
        run.quilt = self.quilt.GetPicture()
        run.coverage = self.quilt.GetCoverage()
        record = "bestEndless" if run.endless else "best"
        run.newBest = run.score > save.data[record]
        save.data[record] = max(save.data[record], run.score)
        run.unlockedLieIn = run.won and not save.data["won"]
        save.data["won"] = save.data["won"] or run.won
        save.data["played"] = True
        save.Store()
        save.StoreQuilt(run.quilt)
        MorningScene.lastRun = run      # The engine builds scenes itself, without arguments
        self.game.LoadScene(MorningScene)


class LieInScene(NightScene):
    """Endless, and unlocked by getting to morning once."""
    endless = True
