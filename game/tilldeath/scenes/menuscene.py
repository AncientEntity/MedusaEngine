import math

import pygame

from engine.ecs import EntitySystem
from game.arcade.launcher import OpenArcade
from game.tilldeath.assets import BONE, RED, SCREEN_HEIGHT, SCREEN_WIDTH, STRAW
from game.tilldeath.components.menuitemcomponent import MenuItemComponent as Item
from game.tilldeath.entities import CreateSprite
from game.tilldeath.logic.demo import DEMO_LEVEL, DEMO_LIVES
from game.tilldeath.pages import ControlsPage, SettingsPage
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import save
from game.tilldeath.scenes.fieldscene import FieldScene
from game.tilldeath.sound import audio
from game.tilldeath.systems.menusystem import MenuPage


class TitleSystem(EntitySystem):
    """Letters that drop in one at a time and then sway. The DEATH half rattles now and then."""
    def __init__(self):
        super().__init__()
        self.time = 0.0
        self.letters = []       # (entity, x, y, order)

    def OnEnable(self, currentScene):
        width = sum(16 if char == " " else RenderText(char, STRAW, 5).get_width() + 4 for char in "TILL DEATH") - 4
        x = -width / 2
        for order, char in enumerate("TILL DEATH"):
            if char == " ":
                x += 16
                continue
            surface = RenderText(char, STRAW if order < 4 else BONE, 5)
            x += surface.get_width() / 2
            entity, _ = CreateSprite(currentScene, "Letter", surface, (x, -300), 120, True)
            self.letters.append((entity, x, -SCREEN_HEIGHT / 2 + 45, order))
            x += surface.get_width() / 2 + 4
        self.subtitle = CreateSprite(currentScene, "Subtitle", RenderText("A farming game where you are the fertiliser", BONE),
                                     (0, -SCREEN_HEIGHT / 2 + 76), 120, True)[1]

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        for entity, x, y, order in self.letters:
            t = self.time - 0.35 - order * 0.07
            if t < 0:
                continue
            drop = max(0.0, 1 - t * 2.6)
            bounce = abs(math.cos(t * 9)) * math.exp(-t * 5) * 34 if drop <= 0 else 0
            rattle = math.sin(self.time * 60 + order) * 1.2 if order > 4 and self.time % 5 < 0.35 and self.time > 3 else 0
            entity.position[0] = round(x + rattle)
            entity.position[1] = round(y - drop * 120 - bounce + math.sin(self.time * 1.8 + order * 0.5) * 1.6)
        self.subtitle.enabled = self.time > 1.4


class MenuScene(FieldScene):
    """The menu's background is the real game, farming itself from a recording."""
    def __init__(self):
        super().__init__(DEMO_LEVEL, DEMO_LIVES)
        self.name = "Till Death Menu"

    def ExtraSystems(self):
        return [TitleSystem()]

    def Init(self):
        super().Init()
        audio.Music("menu")
        audio.Duck(1.0)
        self._OpenMain()

    def Restart(self):
        """Only the farm starts over. The menu on top stays as it is."""
        field = self.field
        for plot in field.plots:
            plot.kind, plot.stage, plot.compost = None, 0, 0
        field.seeds = {kind: self.level["seeds"].get(kind, 0) for kind in field.seeds}
        field.delivered = []
        field.day = 1
        field._Dawn()

    def _OpenMain(self, index=0):
        menu = self.menu
        started = save.Field(0)["stars"][0]
        back = lambda index: (lambda: self._OpenMain(index))
        items = [Item(lambda: "Continue" if started else "Start farming", self._Play),
                 Item(lambda: "Almanac and stall", self.ToAlmanac),
                 Item(lambda: "How to farm", lambda: menu.Open(ControlsPage(menu, back(2)))),
                 Item(lambda: "Settings", lambda: menu.Open(self._Settings(back(3)))),
                 Item(lambda: "All games", self._Quit)]
        menu.Open(MenuPage("", items, width=166, y=2), index)

    def _Settings(self, back):
        page = SettingsPage(self.menu, back)
        confirm = MenuPage("ERASE EVERYTHING?", [Item(lambda: "Keep my farm", back), Item(lambda: "Erase all progress", lambda: self._Erase(back))],
                           width=220, onBack=back, titleColor=RED)
        page.items.insert(3, Item(lambda: "Erase progress", lambda: self.menu.Open(confirm), width=170))
        return page

    def _Erase(self, back):
        save.Reset()
        back()

    def _Play(self):
        FieldScene.levelIndex = save.NextField()
        if save.data["finished"]:
            self.ToAlmanac()
        else:
            self.GoTo(FieldScene)

    def _Quit(self):
        save.Save()
        OpenArcade(self.game)
