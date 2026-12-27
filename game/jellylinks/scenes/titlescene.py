import math

from engine.ecs import EntitySystem
from game.arcade.launcher import OpenArcade
from game.jellylinks import controls, menus, ui
from game.jellylinks.assets import Frames, Image
from game.jellylinks.components.actorcomponent import ActorComponent
from game.jellylinks.course.holeloader import BuildHole
from game.jellylinks.course.holes import COURSES
from game.jellylinks.save import save
from game.jellylinks.scenes.basescene import BaseScene
from game.jellylinks.sound import Music
from game.jellylinks.systems.courserendersystem import CourseRenderSystem

HELP_PAGES = [
    ("The Goal", ["Putt Bloop into every critter on the course.", "The last critter left turns into the hole.", "Sink Bloop in as few strokes as you can!"], ("enemy_clam", "enemy_crab", "enemy_puffer")),
    ("Taking a Shot", ["LEFT and RIGHT turn. UP and DOWN pick Roll, Chip or Lob.", "{shoot} starts the power bar, and {shoot} again shoots.", "Arrows while the bar moves add spin. ESC cancels."], ("shot0", "shot1", "shot2")),
    ("Energy", ["Every shot uses a bubble, and every critter gives one back.", "Water, lava and falling cost one more.", "Run out and you lose a life. 8 pearls make a new one."], ("bubble", "life", "pearl")),
    ("Powers", ["Some critters give you a power. Press {power} while moving.", "It works once per shot, and you keep it until the next one.", "Spikes stop, Puff floats, Zap dashes, Anchor drops, Whirl steers."], ("spike", "puff", "dash", "anchor", "whirl")),
    ("Showing Off", ["Tap {shoot} just as you land for a perfect bounce.", "Hold {look} and use the arrows to look around.", "Match par for a whole course to win gold!"], ("star", "gold", "check")),
]


class TitleSystem(EntitySystem):
    def __init__(self):
        super().__init__([ActorComponent])
        self.removeOnHeadless = True
        self.time = 0.0

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        view = currentScene.view
        for actor in currentScene.components[ActorComponent]:
            actor.UpdatePatrol(self.time, currentScene.course)
        view.cameraTarget = (4 + 2 * math.sin(self.time * 0.13), 4 + 2 * math.cos(self.time * 0.17), 0.5)

    def Draw(self, currentScene):
        canvas = currentScene.canvas.surface
        if currentScene.menuTitle:
            menus.DrawMenuBackdrop(canvas, currentScene)
            return
        if currentScene.helpPage is not None:
            self._DrawHelp(canvas, currentScene.helpPage)
            return
        bob = math.sin(self.time * 1.8) * 4
        ui.DrawCentered(canvas, Image("logo"), (320, 66 + bob))
        ui.DrawText(canvas, "Mini golf under the deep blue sea", (320, 116), 1, ui.CREAM)
        blink = self.time % 3.4 < 0.15
        pose = 2 if blink else int(self.time * 2) % 2
        ui.DrawCentered(canvas, Frames("bloop_big", 144, 128)[pose], (120, 236 + math.sin(self.time * 2.4) * 5))
        if save.finished:
            ui.DrawCentered(canvas, ui.Icon("star"), (120, 158 + bob))

    def _DrawHelp(self, canvas, page):
        title, lines, icons = HELP_PAGES[page]
        canvas.blit(ui.Panel(480, 250, ui.PANEL), (80, 40))
        ui.DrawText(canvas, title, (320, 52), 4, ui.GOLD)
        for i, name in enumerate(icons):
            x = 320 + (i - (len(icons) - 1) / 2) * 64
            if name.startswith("enemy_"):
                ui.DrawCentered(canvas, Frames(name, 48, 48)[int(self.time * 8) % 6], (x, 128))
            else:
                ui.DrawCentered(canvas, ui.Panel(34, 34, ui.SLOT), (x, 128))
                ui.DrawCentered(canvas, ui.Icon(name), (x, 128))
        for i, line in enumerate(lines):
            ui.DrawText(canvas, controls.NameKeys(line), (320, 172 + i * 20), 1)
        ui.DrawText(canvas, f"{page + 1} / {len(HELP_PAGES)}", (320, 240), 1, ui.GREY)


class TitleDrawSystem(EntitySystem):
    """Draws over the course that the CourseRenderSystem just drew."""
    def __init__(self, title):
        super().__init__([])
        self.removeOnHeadless = True
        self.title = title

    def Update(self, currentScene):
        self.title.Draw(currentScene)


class TitleScene(BaseScene):
    def __init__(self):
        self.view = CourseRenderSystem()
        title = TitleSystem()
        super().__init__([title, self.view, TitleDrawSystem(title)])
        self.name = "Title"
        self.menuTitle = None
        self.menuNote = None
        self.helpPage = None
        self.course = None

    def Init(self):
        self.course, actors = BuildHole(COURSES[0]["holes"][5])
        for actor in actors:
            self.CreateEntity(actor.kind, [0, 0], [actor])
        super().Init()
        self.view.SetCourse(self.course, "coral")
        self.view.SnapCamera((4, 6, 0.5))
        self.view.dim = 70
        Music.Play("title")
        self.MainMenu()

    def MainMenu(self, selected=0):
        self.helpPage = None
        entries = [("Play", self.Play), ("How to Play", lambda: self.ShowHelp(0)),
                   ("Settings", lambda: menus.OpenSettings(self, lambda: self.MainMenu(2))), ("Credits", self.Credits),
                   ("All games", lambda: OpenArcade(self.game))]
        self.menus.Open(menus.Column(entries, -28, 190, 30, 5), selected=selected)

    def Play(self):
        if not save.seenHelp:       # Everyone gets the basics once
            save.seenHelp = True
            save.Save()
            self.ShowHelp(0, thenPlay=True)
            return
        from game.jellylinks.scenes.coursescene import CourseScene
        self.GoTo(CourseScene)

    def Credits(self):
        from game.jellylinks.scenes.creditsscene import CreditsScene
        self.GoTo(CreditsScene)

    def ShowHelp(self, page, thenPlay=False):
        self.helpPage = page
        isLast = page == len(HELP_PAGES) - 1
        leave = self.Play if thenPlay else (lambda: self.MainMenu(1))
        entries = [("Back", lambda: self.ShowHelp(page - 1, thenPlay) if page else self.MainMenu(1)),
                   ("Let's go!" if isLast and thenPlay else "Done" if isLast else "Next", leave if isLast else lambda: self.ShowHelp(page + 1, thenPlay))]
        items = menus.Column(entries, 142, 120, 28)
        items[0].SetAnchorOffset((-70, 142))
        items[1].SetAnchorOffset((70, 142))
        self.menus.Open(items, lambda: self.MainMenu(1), 1)
