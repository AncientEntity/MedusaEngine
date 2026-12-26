"""One whole run, from the first launch to the ending. Rooms are swapped inside it by DirectorSystem."""
import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.flipcrawl import assets, pixelfont
from game.flipcrawl.audio import MusicSystem, Sfx
from game.flipcrawl.relics import HEROES
from game.flipcrawl.run import Run
from game.flipcrawl.savedata import save
from game.flipcrawl.scenes.basescene import SafeScene
from game.flipcrawl.settings import *
from game.flipcrawl.systems.camera import CameraSystem
from game.flipcrawl.systems.clock import ClockSystem
from game.flipcrawl.systems.controls import ControlSystem
from game.flipcrawl.systems.director import DirectorSystem
from game.flipcrawl.systems.fx import FxSystem
from game.flipcrawl.systems.hud import HudSystem, TimeText
from game.flipcrawl.systems.menu import MenuSystem, MenuComponent, TransitionSystem, Item, SettingsItems
from game.flipcrawl.systems.painter import PainterSystem
from game.flipcrawl.systems.pinballsystem import PinballSystem
from game.flipcrawl.systems.turnsystem import TurnSystem


class PauseSystem(EntitySystem):
    """Opens the pause menu on Escape. Losing the window's focus pauses too."""
    def Update(self, currentScene):
        if currentScene.menu.stack or currentScene.transition.busy or currentScene.director.phase in ("dead", "won"):
            return
        lostFocus = pygame.display.get_driver() != "dummy" and not pygame.key.get_focused()
        if Input.KeyDown(pygame.K_ESCAPE) or Input.KeyDown(pygame.K_p) or lostFocus:
            currentScene.Pause()


class DungeonScene(SafeScene):
    def __init__(self):
        super().__init__()
        self.name = "Dungeon"
        self.run = Run(save["hero"], save["curse"])
        self.clock = ClockSystem()
        self.fx = FxSystem()
        self.pinball = PinballSystem()
        self.turns = TurnSystem()
        self.controls = ControlSystem()
        self.hud = HudSystem()
        self.painter = PainterSystem()
        self.director = DirectorSystem()
        self.menu = MenuSystem()
        self.transition = TransitionSystem()
        self.rendering = CameraSystem()
        # The director follows the systems it builds the first room with, and fx draws what they all did this frame.
        self.systems = [self.clock, PauseSystem(), self.controls, self.pinball, self.turns, self.director,
                        self.painter, self.fx, self.hud, self.menu, self.transition, MusicSystem(), self.rendering]

    # ------------------------------------------------------------ menus
    def Pause(self):
        self.clock.paused = True
        Sfx("pause")

        def Quit():
            self.menu.Open(MenuComponent("Give up?", [Item("Keep climbing", self.menu.Back),
                                                      Item("Abandon the run", self.ToTitle)],
                                         onBack=self.menu.Back, titleColor=Pal.RED))

        def Restart():
            self.menu.Open(MenuComponent("Start over?", [Item("Keep climbing", self.menu.Back),
                                                         Item("Restart", self.Retry)],
                                         onBack=self.menu.Back, titleColor=Pal.RED))

        self.menu.Open(MenuComponent("Paused", [Item("Resume", self.Resume)] + SettingsItems(self.run.ApplyDifficulty) +
                                     [Item("Restart run", Restart), Item("Main menu", Quit)],
                                     width=196, onBack=self.Resume))

    def Resume(self):
        self.menu.CloseAll()
        self.clock.paused = False
        self.controls.locked = True

    def Retry(self):
        self.transition.Leave(lambda: self.game.LoadScene(DungeonScene))

    def ToTitle(self):
        from game.flipcrawl.scenes.titlescene import TitleScene
        self.transition.Leave(lambda: self.game.LoadScene(TitleScene))

    def ShowEnding(self, won):
        run = self.run
        news = run.Record(won)
        if self.hud.newHero:
            news.append(f"NEW HERO: {HEROES[self.hud.newHero]['name'].upper()}")
        rows = [("Score", f"{run.score:,}"), ("Reached", "The top!" if won else f"Room {run.room.Number()} of 15"),
                ("Time", TimeText(run.time)), ("Turns", str(run.turns)), ("Slain", str(run.kills)),
                ("Best combo", f"x{run.bestCombo}")]
        if won:
            story = "Tiltazar bursts, and you are a hero again. Mostly round, but a hero."
        else:
            article = "" if run.killedBy.startswith("the") else "an " if run.killedBy[:1] in "AEIOU" else "a "
            story = f"Ended by {article}{run.killedBy}."
        lines = pixelfont.Wrap(story, 190)
        relicRows = (len(run.relics) + 9) // 10

        def Paint(surface, menu):
            y = 28
            for line in lines:
                pixelfont.Write(surface, line, menu.width // 2, y, Pal.BONE, 0.5)
                y += 10
            y += 5
            for name, value in rows:
                pixelfont.Write(surface, name, 34, y, Pal.STONE)
                pixelfont.Write(surface, value, menu.width - 34, y, Pal.WHITE, 1)
                y += 11
            y += 3
            for i, relic in enumerate(run.relics):
                surface.blit(assets.Icon(relic).GetSprite(), (18 + i % 10 * 18, y + i // 10 * 18))
            y += relicRows * 18 + 2
            for text in news:
                pixelfont.Write(surface, text, menu.width // 2, y, Pal.TEAL, 0.5)
                y += 11

        top = len(lines) * 10 + 5 + len(rows) * 11 + 5 + relicRows * 18 + len(news) * 11 + 4
        self.clock.paused = not won         # Confetti keeps falling behind a victory
        self.menu.Open(MenuComponent("FREE AT LAST" if won else "THE TOWER WINS",
                                     [Item("Climb again", self.Retry), Item("Main menu", self.ToTitle)],
                                     width=216, top=top, paint=Paint, titleColor=Pal.GOLD if won else Pal.RED))
