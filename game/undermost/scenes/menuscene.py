import math

import pygame

from engine.input import Input
from game.arcade.launcher import OpenArcade
from game.undermost.assets import Art, CREAM, DIM, GOLD, Text
from game.undermost.constants import *
from game.undermost.scenes.basescene import BaseScene
from game.undermost.settings import Settings
from game.undermost.sound import Sound
from game.undermost.systems.citizensystem import CitizenSystem
from game.undermost.systems.citysystem import CitySystem
from game.undermost.systems.fxsystem import FxSystem
from game.undermost.systems.lightsystem import LightSystem
from game.undermost.systems.magmasystem import MagmaSystem
from game.undermost.systems.menusystem import HelpPage, Item, MenuSystem, Page, SettingsPage
from game.undermost.systems.rendering import PointerSystem
from game.undermost.systems.worldsystem import WorldSystem
from game.undermost.world import World

MENU_X = 22
DEMO_ROW = 52


class MenuScene(BaseScene):
    """The title screen, with a small town pottering along behind it."""
    def __init__(self):
        super().__init__()
        self.name = "Menu"
        self.run = None
        self.world = World(7)
        self.stall = 0.0
        self.magmaY = (DEMO_ROW + 8.2) * TILE
        self.magmaAwake = False
        self.playerSystem = self
        self.pointer = PointerSystem()
        self.menu = MenuSystem()
        self.city = CitySystem()
        self.fx = FxSystem()
        self.worldSystem = WorldSystem()
        self.magma = MagmaSystem()
        self.systems = [self.pointer, self.menu, self.worldSystem, self.magma, self.city, CitizenSystem(), self.fx, LightSystem(), self.rendering]
        self.time = 0.0

    # What systems expect from a game, but the title screen has no use for
    player = None
    def BoulderHit(self, position, speed):
        pass
    def Blast(self, x, y, radius):
        pass
    def Toast(self, text, color=CREAM):
        pass
    def Hint(self, name):
        pass

    def Init(self):
        world = self.world
        for y in range(DEMO_ROW - 12, DEMO_ROW + 11): # Carve the stage
            for x in range(1, MAP_W - 1):
                if world.Get(x, y) in (WATER, GAS, BOULDER, POD, CHEST, SEAL):
                    world.Set(x, y, ROCK)
        world.pods.clear()
        for x0, x1, y0, y1 in ((9, 24, DEMO_ROW, DEMO_ROW + 5), (12, 21, DEMO_ROW - 4, DEMO_ROW - 1), (15, 18, DEMO_ROW - 9, DEMO_ROW - 5), (5, 9, DEMO_ROW + 3, DEMO_ROW + 5), (22, 28, DEMO_ROW + 2, DEMO_ROW + 3)):
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    world.Set(x, y, AIR)
        for y in range(DEMO_ROW - 9, DEMO_ROW):
            world.Set(16, y, SCAFFOLD)
        for x in range(12, 22):
            if world.Get(x, DEMO_ROW) == AIR:
                world.Set(x, DEMO_ROW, SCAFFOLD)
        super().Init()
        city = self.city
        base = DEMO_ROW + 4
        for kind, x, y in (("forge", 10, base), ("house", 12, base), ("house", 14, base), ("farm", 16, base), ("moles", 20, base), ("house", 12, base - 2), ("chiller", 18, base),
                           ("farm", 18, base - 2), ("house", 13, DEMO_ROW - 2), ("house", 18, DEMO_ROW - 2), ("lantern", 17, DEMO_ROW - 6), ("lantern", 10, DEMO_ROW), ("lantern", 23, DEMO_ROW + 1)):
            city.Build(kind, x, y).age = 1.0
        for house in [b for b in city.buildings if b.kind == "house"]:
            for i in range(3):
                citizen = city.AddCitizen(house.x * TILE + 8 + i * 8, (house.y + 2) * TILE - 5, house)
                citizen.at = house
        self.rendering.cameraPosition = [FIELD_W / 2 - 64, DEMO_ROW * TILE + 10]

        self.menu.Open(Page([
            Item("Play", self.Play),
            Item("How to play", lambda: self.menu.Open(HelpPage(self.menu, 320, 150))),
            Item("Settings", lambda: self.menu.Open(SettingsPage(self.menu, 320, 150))),
            Item("All games", self.Quit)], MENU_X + 12, 190, 132, self.DrawTitle))
        Sound.Music("music_menu")

    def Play(self):
        from game.undermost.scenes.gamescene import GameScene
        self.FadeTo(GameScene)

    def Quit(self):
        Settings.Save()
        OpenArcade(self.game)

    def Update(self):
        self.time += self.game.deltaTime
        if Input.KeyDown(pygame.K_ESCAPE) and len(self.menu.pages) > 1:
            self.menu.Back()
        self.rendering.cameraPosition = [FIELD_W / 2 - 64, round(DEMO_ROW * TILE + 10 + math.sin(self.time * 0.3) * 6)]
        super().Update()

    def DrawTitle(self, target, time):
        shade = getattr(self, "shade", None)
        if not shade: # Darkens the left side so the menu reads clearly
            shade = self.shade = pygame.Surface((300, SCREEN[1]), pygame.SRCALPHA)
            for x in range(300):
                shade.fill((12, 9, 18, int(235 * min(1, (300 - x) / 170))), (x, 0, 1, SCREEN[1]))
        target.blit(shade, (0, 0))
        logo = Art.Image("logo")
        target.blit(logo, (MENU_X, 34 + round(math.sin(time * 1.4) * 2)))
        Text.Draw(target, "The lowest town in the world is moving up.", (MENU_X + 5, 90), CREAM)
        best = Settings.best
        if best["runs"]:
            Text.Draw(target, "Best score", (MENU_X + 14, 132), DIM)
            Text.Draw(target, str(int(best["score"])), (MENU_X + 14, 144), GOLD, scale=2)
            line = f"{int(best['wins'])} escape{'s' if best['wins'] != 1 else ''} in {int(best['runs'])} run{'s' if best['runs'] != 1 else ''}"
            Text.Draw(target, line, (MENU_X + 14, 165), DIM)
        Text.Draw(target, f"Magma: {DIFFICULTIES[Settings.values['difficulty']][0]}", (MENU_X + 14, 284), DIM)
        Text.Draw(target, "Mouse, or arrows and Enter", (MENU_X + 14, SCREEN[1] - 18), DIM)
