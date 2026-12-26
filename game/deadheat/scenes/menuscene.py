import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.arcade.launcher import OpenArcade
from game.deadheat import pixelfont as pf
from game.deadheat.cases import CAMPAIGN
from game.deadheat.citymap import *
from game.deadheat.city import City
from game.deadheat.components.car import CarComponent
from game.deadheat.controls import Controls
from game.deadheat.driver import PathDriver
from game.deadheat.palette import *
from game.deadheat.save import Save
from game.deadheat.session import Session
from game.deadheat.sound import Audio, SoundSystem
from game.deadheat.systems.driving import DrivingSystem
from game.deadheat.systems.effects import EffectsSystem
from game.deadheat.systems.panels import HelpPanel, Panel, PanelSystem, VolumeItems
from game.deadheat.systems.rendering import ClockSystem, GameClock, NoirRenderingSystem
from game.deadheat.systems.traffic import TrafficSystem
from game.deadheat.systems.world import WorldSystem
from game.deadheat.ui import *


class TitlePanel(Panel):
    """The menu, over a car driving through the city."""
    def __init__(self, director):
        super().__init__()
        self.director = director
        self.page = None
        self.message = ""
        self.Show("main")

    def Show(self, page):
        self.page = page
        self.message = ""
        d = self.director
        if page == "main":
            solved = [c for c in CAMPAIGN if Save.stars.get(c.key)]
            label = "NEW INVESTIGATION" if not solved else ("CASE FILES" if len(solved) == len(CAMPAIGN) else "CONTINUE")
            items = [(label, self.Play)]
            if solved and len(solved) < len(CAMPAIGN):
                items.append(("CASE FILES", lambda: self.Show("files")))
            items += [("NIGHT SHIFT", self.Night), ("HOW TO PLAY", lambda: self.stack.Push(HelpPanel())), ("OPTIONS", lambda: self.Show("options")), ("ALL GAMES", self.Quit)]
            self.menu = Menu(items, 48, 172)
        elif page == "options":
            self.menu = Menu([*VolumeItems(), ("BACK", lambda: self.Show("main"))], 48, 182)
        else:
            self.index = min(len(CAMPAIGN) - 1, self.Next())

    @staticmethod
    def Next():
        """First unsolved case."""
        for i, case in enumerate(CAMPAIGN):
            if not Save.stars.get(case.key):
                return i
        return len(CAMPAIGN)

    def Play(self):
        if self.Next() >= len(CAMPAIGN):
            self.Show("files")
        else:
            self.Start(self.Next())

    def Start(self, index):
        from game.deadheat.scenes.casescene import CaseScene
        Session.StartCampaign(index)
        Audio.Play("ignition", 0.8)
        self.stack.Cut(lambda: self.director.game.LoadScene(CaseScene))

    def Night(self):
        if not Save.stars.get(CAMPAIGN[0].key):
            self.message = "Close your first case to unlock the Night Shift."
            Audio.Play("deny", 0.6)
            return
        from game.deadheat.scenes.casescene import CaseScene
        Session.StartNight()
        Audio.Play("ignition", 0.8)
        self.stack.Cut(lambda: self.director.game.LoadScene(CaseScene))

    def Quit(self):
        self.stack.Cut(lambda: OpenArcade(self.director.game))

    def Update(self, dt, mouse):
        if self.page != "files":
            if self.page == "options" and Controls.Back():
                self.Show("main")
                return
            self.menu.Update(mouse, dt)
            return
        move = Controls.MoveX() or Controls.MoveY()
        if move:
            self.index = (self.index + move) % len(CAMPAIGN)
            Audio.Play("tick", 0.5)
        chosen = Controls.Confirm()
        if Controls.clicked:
            hit = [i for i in range(len(CAMPAIGN)) if pygame.Rect(20 + i * 122, 130, 114, 150).collidepoint(mouse)]
            if not hit:
                self.Show("main")
                return
            chosen = hit[0] == self.index
            self.index = hit[0]
        if chosen:
            if self.index <= self.Next():
                self.Start(self.index)
            else:
                Audio.Play("deny", 0.6)
        elif Controls.Back():
            self.Show("main")

    def Draw(self, target):
        if "side" not in self.__dict__:
            self.side = pygame.Surface((330, 360), pygame.SRCALPHA)
            for x in range(330):
                pygame.draw.line(self.side, (8, 8, 22, int(235 * (1 - x / 330) ** 0.7)), (x, 0), (x, 360))
        if self.page != "files":
            target.blit(self.side, (0, 0))
        drop = max(0, 1 - self.age * 3)
        y = 40 - int(drop * drop * 120)
        for i in range(4):  # speed lines behind the logo
            length = 60 + (int(self.age * 260) + i * 97) % 200
            pygame.draw.line(target, (RED, AMBER, RED, STEEL)[i], (46, y + 14 + i * 13), (46 + length, y + 14 + i * 13), 1)
        for part, x, colour in (("DEAD", 46, CREAM), ("HEAT", 206, AMBER)):
            for ink, off in (((8, 8, 20), 5), ((150, 32, 56), 2), (colour, 0)):
                image = pf.Render(part, ink, 6)
                for row in range(0, image.get_height(), 6):  # slanted, as if it is doing ninety
                    target.blit(image, (x + off + (image.get_height() - row) // 4, y + off + row), (0, row, image.get_width(), 6))
        if self.age > 0.4:
            pf.Draw(target, "EVERY ALIBI IS A LAP TIME.  BREAK IT.", 50, y + 62, FOG, 1, shadow=INK)
        if self.page == "files":
            self.DrawFiles(target)
            return
        self.menu.Draw(target)
        if self.message:
            pf.Draw(target, self.message, 48, 312, RED, 1, shadow=INK)
        elif self.page == "main" and self.menu.items[self.menu.index][0] == "NIGHT SHIFT":
            best = f"Endless new mysteries. Best: {Save.nightBest} closed, {Save.nightScore} points." if Save.nightBest else "Endless new mysteries, each one harder."
            pf.Draw(target, best, 48, 312, CREAM, 1, shadow=INK)
        KeyRow(target, [("W/S", "choose"), ("ENTER", "select")], 118, 336, FOG)

    def DrawFiles(self, target):
        Dim(target, 90)
        for i, case in enumerate(CAMPAIGN):
            x, y = 20 + i * 122, 130 - (6 if i == self.index else 0)
            open_ = i <= self.Next()
            Paper(target, (x, y, 114, 150), CREAM if i == self.index else PAPER)
            if i == self.index:
                pygame.draw.rect(target, AMBER, (x - 2, y - 2, 118, 154), 2)
            pf.Draw(target, f"FILE {i + 1}", x + 8, y + 8, SEPIA)
            if open_:
                pf.DrawWrapped(target, case.title, x + 8, y + 22, 100, INK)
                victim = PLACES[case.scene][1]
                target.blit(pygame.transform.scale(Icon("skull"), (36, 36)), (x + 39, y + 52))
                pf.Draw(target, victim, x + 57, y + 92, RED_DARK, 1, "center")
                stars = Save.stars.get(case.key, 0)
                for s in range(3):
                    from game.deadheat.systems.panels import SolvedPanel
                    SolvedPanel._Star(target, x + 33 + s * 24, y + 114, AMBER if s < stars else PAPER_DARK, 9)
                if case.key in Save.best:
                    pf.Draw(target, f"best +{Save.best[case.key]:.1f}s", x + 57, y + 132, SEPIA, 1, "center")
            else:
                Stamp(target, "SEALED", x + 57, y + 76, STEEL, 1, 9, -14)
        KeyRow(target, [("A/D", "choose"), ("ENTER", "open the file"), ("ESC", "back")], 320, 304)


class MenuDirector(EntitySystem):
    """Keeps a car driving round behind the title."""
    ROUTE = ["C3", "C4", "B4", "A4", "A3", "B3"]

    def __init__(self, clock):
        super().__init__()
        self.clock = clock

    def OnEnable(self, currentScene : Scene):
        City.Get().SetBridgeRaised(False)
        effects = currentScene.GetSystemByClass(EffectsSystem)
        effects.rain = True
        sound = currentScene.GetSystemByClass(SoundSystem)
        sound.engine = None
        sound.rain = 0.6
        x, y = NODES["C3"]
        self.car = CarComponent("SPECIAL", "YELLOW", 0)
        self.car.topScale = 0.72
        self.entity = currentScene.CreateEntity("Title car", [x + 80, y], [self.car])
        self.effects = effects
        effects.focus = [x + 80, y]
        effects.SnapCamera()
        currentScene.GetSystemByClass(TrafficSystem).centre = self.car
        self.panels = currentScene.GetSystemByClass(PanelSystem)
        self.title = self.panels.Push(TitlePanel(self))
        self.clock.stopped = False
        self.NewLap()
        Audio.Music("menu")

    def NewLap(self):
        self.driver = PathDriver([self.entity.position[:]] + [NODES[n] for n in self.ROUTE[1:] + self.ROUTE[:1]], 0.85)

    def Update(self, currentScene : Scene):
        self.clock.stopped = False  # The city carries on behind the menu.
        if self.driver.done:
            self.NewLap()
        self.driver.Drive(self.car, self.entity.position, self.clock.dt)
        x, y = self.entity.position  # Car sits right of the text
        self.effects.focus = [x - 120 + self.car.velocity[0] * 0.2, y + self.car.velocity[1] * 0.2]


class MenuScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Menu"
        Save.Load()
        clock = GameClock()
        self.systems = [NoirRenderingSystem(), ClockSystem(clock), SoundSystem(), DrivingSystem(clock), WorldSystem(clock), EffectsSystem(clock),
                        TrafficSystem(clock, 12), PanelSystem(clock), MenuDirector(clock)]

    def Update(self):
        Controls.Tick()
        super().Update()
