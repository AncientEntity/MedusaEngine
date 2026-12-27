from game.components.wanderer import WandererComponent
from game.core.run import Run
from game.scenes.basescene import *
from game.systems.titlesystem import TitleSystem


class TitleScene(BaseScene):
    music = "music_title"
    background = "bg_title"

    def __init__(self):
        super().__init__()
        self.systems.insert(0, self.title)

    def GameSystems(self):
        self.title = TitleSystem()
        return []

    def Build(self):
        self.AddPanel("Sign", (66, 42, 508, 62), self.title.Draw, self.title.Key)
        for kind, hat, x, speed in (("plain", "bonnet", 60, 11), ("child", "bow", 560, -15), ("noble", "tophat", 480, -8)):
            renderer = SpriteRenderer(None, 20, screenSpace=True)
            self.CreateEntity("Wanderer", [-400, 0], [renderer, WandererComponent(kind, hat, x, speed)])
        self.AddPanel("Footer", (0, 340, W, 20), self.DrawFooter, order=25)

    def Ready(self):
        items = []
        if Save.Get("run"):
            items.append(MenuItem(f"Continue (night {Save.Get('run')['night']})", self.Continue))
        items += [
            MenuItem("New game", self.NewGame if not Save.Get("run") else self.ConfirmNew),
            MenuItem("How to play", self.OpenHowTo),
            MenuItem("Settings", self.OpenSettings),
            MenuItem("Quit", self.game.Quit),
        ]
        self.menu.Open(Menu(items, y=168 if len(items) == 5 else 180, width=122, dim=False))

    def Continue(self):
        self.RestartNight()

    def ConfirmNew(self):
        self.menu.Open(Menu([MenuItem("Keep my shop", self.menu.Close), MenuItem("Start over", self.NewGame)],
                            "START OVER?", y=170, onBack=self.menu.Close))

    def NewGame(self):
        from game.scenes.letterscene import LetterScene
        run = Run.current = Run()
        run.BookGuests()
        Save.Set("run", run.ToDict())
        Save.Store()
        self.GoTo(LetterScene)

    def DrawFooter(self, surface):
        surface.fill((*INK, 170))
        Text(surface, "A print shop for the recently departed", 8, 6, PAPER)
        if Save.Get("bestScore"):
            Text(surface, f"Best score {Save.Get('bestScore')}   Best night {Save.Get('bestNight')}", W - 8, 6, GOLD, align=1)
        else:
            Text(surface, "Arrow keys and ENTER, or the mouse", W - 8, 6, GHOST_MID, align=1)
