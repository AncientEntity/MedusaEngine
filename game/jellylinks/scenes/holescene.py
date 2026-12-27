from engine.ecs import EntitySystem
from game.jellylinks import menus, ui
from game.jellylinks.components.ballcomponent import BallComponent
from game.jellylinks.course.holeloader import BuildHole
from game.jellylinks.course.holes import COURSES, GetHole
from game.jellylinks.save import CONTINUE_PENALTY, save, session
from game.jellylinks.scenes.basescene import BaseScene
from game.jellylinks.sound import Music
from game.jellylinks.systems.ballsystem import BallSystem
from game.jellylinks.systems.courserendersystem import CourseRenderSystem
from game.jellylinks.systems.holesystem import HoleSystem
from game.jellylinks.systems.hudsystem import HudSystem


class PauseBackdropSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True

    def Update(self, currentScene):
        canvas = currentScene.canvas.surface
        if currentScene.play.paused:
            if currentScene.menuTitle:
                menus.DrawMenuBackdrop(canvas, currentScene)
            else:
                canvas.blit(ui.Panel(240, 74 + 33 * len(currentScene.menus.items), ui.PANEL), (200, 60))
                ui.DrawText(canvas, "Paused", (320, 72), 4, ui.GOLD)


class HoleScene(BaseScene):
    """One hole of the course in game.save.session."""
    def __init__(self):
        self.play = HoleSystem()
        self.view = CourseRenderSystem()
        super().__init__([BallSystem(), self.play, self.view, HudSystem(), PauseBackdropSystem()])
        self.name = "Hole"
        self.hole = GetHole(session.course, session.hole)
        self.course = None
        self.events = []    # What the physics did, as tuples starting with a name
        self.menuTitle = None
        self.menuNote = None

    def Init(self):
        theme = COURSES[session.course]
        self.course, actors = BuildHole(self.hole)
        for actor in actors:
            if actor.kind == "pearl" and (session.hole, actor.homeX, actor.homeY) in session.pearlsTaken:
                continue
            self.CreateEntity(actor.kind, [0, 0], [actor])
        self.CreateEntity("Bloop", [0, 0], [BallComponent(self.course.start)])
        super().Init()
        self.view.SetCourse(self.course, theme["theme"])
        Music.Play(theme["music"])

    # ---- Menus ----
    def Pause(self):
        self.play.paused = True
        self.view.dim = 110
        entries = [("Resume", self.Resume), ("Settings", lambda: menus.OpenSettings(self, self.Pause))]
        if session.practice:
            entries.insert(1, ("Restart Hole", lambda: self.GoTo(HoleScene)))
        entries.append(("Quit to Map", self.QuitToMap))
        self.menus.Open(menus.Column(entries, -50, 180, 28), self.Resume)

    def Resume(self):
        self.menus.Close()
        self.play.paused = False
        self.play.justResumed = True
        self.view.dim = 0

    def QuitToMap(self):
        from game.jellylinks.scenes.coursescene import CourseScene
        self.GoTo(CourseScene)

    def ShowResult(self):
        self.view.dim = 90
        if session.practice:
            entries = [("Play Again", lambda: self.GoTo(HoleScene)), ("Back to Map", self.QuitToMap)]
        else:
            entries = [("Next Hole", self.NextHole), ("Quit to Map", self.QuitToMap)]
            if session.hole == len(COURSES[session.course]["holes"]) - 1:
                entries[0] = ("See Scorecard", self.NextHole)
        self.menus.Open(menus.Column(entries, 22, 180, 28))

    def NextHole(self):
        if self.transition.IsBusy():
            return
        session.FinishHole(self.play.strokes)
        if session.IsCourseFinished():
            from game.jellylinks.scenes.scorecardscene import ScorecardScene
            self.GoTo(ScorecardScene)
        else:
            self.GoTo(HoleScene)

    def ShowGameOver(self):
        self.view.dim = 130

        def Continue():
            if not self.transition.IsBusy():
                self.play.ContinueAfterGameOver()
                self.GoTo(HoleScene)
        self.menus.Open(menus.Column([(f"Continue (+{CONTINUE_PENALTY} strokes)", Continue), ("Quit to Map", self.QuitToMap)], -10, 260, 28))
