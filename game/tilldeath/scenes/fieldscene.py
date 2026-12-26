import math

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.tilldeath.assets import (BONE, GREEN_LIGHT, MAUVE, RED, SCREEN_HEIGHT, SCREEN_WIDTH, STRAW, WHITE, YELLOW, Art, Scaled)
from game.tilldeath.components.fieldcomponents import CrumbleComponent, FarmerComponent, MoverComponent, PlotComponent
from game.tilldeath.components.menuitemcomponent import MenuItemComponent as Item
from game.tilldeath.controls import DemoControls, PlayerControls
from game.tilldeath.entities import CreateSprite
from game.tilldeath.logic.farming import KINDS, VALUES
from game.tilldeath.logic.levels import LEVELS
from game.tilldeath.logic.movement import COLUMNS, ROWS, TILE, Body
from game.tilldeath.pages import ControlsPage, SettingsPage
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import save
from game.tilldeath.scenes.jamscene import JamScene
from game.tilldeath.sound import audio
from game.tilldeath.systems.farmersystem import FarmerSystem
from game.tilldeath.systems.fieldsystem import DAY_BONUS, LOST, PLAY, WON, FieldSystem
from game.tilldeath.systems.hudsystem import HudSystem
from game.tilldeath.systems.menusystem import MenuPage
from game.tilldeath.systems.scenerysystem import CropSystem, HazardSystem, WeatherSystem
from game.tilldeath.terrainart import DrawTerrain, TileImage


class FieldFlowSystem(EntitySystem):
    """Pausing, and the panels that appear when a field ends."""
    def __init__(self, field):
        super().__init__()
        self.field = field
        self._stars = []        # (renderer, time it lands, earned)
        self._time = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.field.onEnd = self._Ended

    def Update(self, currentScene):
        self._time += self.game.deltaTime
        field, menu = self.field, currentScene.menu
        if not menu.isOpen and not menu.locked and Input.KeyDown(pygame.K_ESCAPE) and field.state not in (WON, LOST):
            audio.Play("back")
            field.paused = True
            audio.Duck(0.3)
            self._OpenPause()
        for renderer, lands, earned in self._stars:
            t = self._time - lands
            if t >= 0 and not renderer.enabled:
                renderer.enabled = True
                if earned:
                    audio.Play("star")
            pop = 3 + max(0.0, 1 - t * 4) * 2.5
            renderer.sprite = Scaled(Art("star" if earned else "star_empty"), pop, pop) if t >= 0 else None

    # Pausing
    def _OpenPause(self, index=0):
        menu = self.scene.menu
        back = lambda index: (lambda: self._OpenPause(index))
        menu.Open(MenuPage("PAUSED", [
            Item(lambda: "Resume", self._Resume),
            Item(lambda: "Restart field", self.scene.Restart),
            Item(lambda: "How to farm", lambda: menu.Open(ControlsPage(menu, back(2)))),
            Item(lambda: "Settings", lambda: menu.Open(SettingsPage(menu, back(3)))),
            Item(lambda: "Almanac", self.scene.ToAlmanac),
            Item(lambda: "Main menu", self.scene.ToMenu)], onBack=self._Resume), index)

    def _Resume(self):
        self.scene.menu.Close()
        self.field.paused = False
        audio.Duck(1.0)

    # Endings
    def _Ended(self, won):
        self._Won() if won else self._Lost()

    def _Won(self):
        field, scene = self.field, self.scene
        results = field.results
        body = pygame.Surface((240, 104), pygame.SRCALPHA)
        x = 120 - (len(field.delivered) * 14) // 2
        for kind, prize in field.delivered:
            body.blit(Art(f"icon_{kind}{'g' if prize else ''}"), (x, 44))
            x += 14
        lines = [(f"Harvest {results['harvest']}   Days spared {results['spared']} x {DAY_BONUS}   Total {results['value']}", WHITE)]
        if results["gained"]:
            lines.append((f"+{results['gained']} coins", YELLOW))
        else:
            lines.append((f"Your best here is {save.Field(field.levelIndex)['value']}", MAUVE))
        note = f"{field.totalTime:.1f} seconds" + ("  New best time!" if results["record"] else "")
        lines.append((note, GREEN_LIGHT if results["record"] else BONE))
        for i, (text, color) in enumerate(lines):
            surface = RenderText(text, color)
            body.blit(surface, (120 - surface.get_width() // 2, 58 + i * 12))
        goals = ("Quota", "Every crop", f"In {field.level['par']} days")
        for i, goal in enumerate(goals):
            surface = RenderText(goal, WHITE if results["stars"][i] else MAUVE)
            body.blit(surface, (44 + i * 76 - surface.get_width() // 2, 32))
        last = field.levelIndex == len(LEVELS) - 1
        items = [Item(lambda: "Settle the debt" if last else "Next field", scene.Finale if last else scene.NextField),
                 Item(lambda: "Farm it again", scene.Restart), Item(lambda: "Almanac and stall", scene.ToAlmanac)]
        page = MenuPage("FIELD CLEARED", items, width=256, y=4, body=body.convert_alpha(), bodyHeight=98, onBack=scene.ToAlmanac, guard=0.45)
        scene.menu.Open(page)
        top = page.y - (24 + page.bodyHeight + len(items) * 16 + 8) / 2
        for i, earned in enumerate(results["stars"]):
            renderer = CreateSprite(scene, "Star", None, (-76 + i * 76, top + 34), 210, True)[1]
            renderer.enabled = False
            self._stars.append((renderer, self._time + 0.2 + i * 0.28, earned))

    def _Lost(self):
        scene, field = self.scene, self.field
        short = field.quota - len(field.delivered)
        body = RenderText(f"The frost took the field, {short} crop{'s' if short > 1 else ''} short.\n"
                          "Every death is a day. Spend each one near something that needs it.", BONE, wrap=230)
        scene.menu.Open(MenuPage("OUT OF DAYS", [
            Item(lambda: "Try again", scene.Restart), Item(lambda: "Almanac and stall", scene.ToAlmanac),
            Item(lambda: "Main menu", scene.ToMenu)], width=256, body=body, bodyHeight=52, onBack=scene.ToAlmanac, titleColor=RED, guard=0.45))


class FieldScene(JamScene):
    levelIndex = 0      # Set before loading, since the engine builds scenes with no arguments.

    def __init__(self, level=None, demo=None):
        super().__init__()
        self.level = level or LEVELS[FieldScene.levelIndex]
        self.index = None if demo else FieldScene.levelIndex
        self.demo = DemoControls(demo) if demo else None
        self.controls = self.demo or PlayerControls()
        self.name = "Till Death: " + self.level["name"]
        self.season = self.level["season"]
        self.field = FieldSystem(self.level, self.index, self.demo)
        self.weather = WeatherSystem(self.field, self.season)
        systems = [self.field, FarmerSystem(self.field, self.controls), CropSystem(self.field), HazardSystem(self.field), self.weather]
        if not demo:
            self.flow = FieldFlowSystem(self.field)
            systems += [HudSystem(self.field), self.flow]
        self.FinishSystems(systems + self.ExtraSystems())
        if demo:
            self.demo.NewLife(1)

    def ExtraSystems(self):
        return []

    def Init(self):
        terrain = self.field.terrain
        self.weather.layers = self.CreateSky(self.season)
        CreateSprite(self, "Terrain", DrawTerrain(terrain, self.season), (COLUMNS * TILE / 2, ROWS * TILE / 2), 0)
        graveX, graveY = terrain.grave
        CreateSprite(self, "Grave", Art("grave"), (graveX - 12, graveY - 11), -2)
        cartX, cartY = terrain.cart
        CreateSprite(self, "Cart", Art("cart"), (cartX, cartY - 15), 6)
        for index, tile in enumerate(terrain.plots):
            CreateSprite(self, "Plot", None, (tile[0] * TILE + 8, tile[1] * TILE), 5, components=(PlotComponent(index, tile),))
        for mover in terrain.movers:
            CreateSprite(self, mover.kind.title(), None, mover.PositionAt(0), 8, components=(MoverComponent(mover),))
        for r in range(ROWS):
            for c in range(COLUMNS):
                if terrain.TileAt(c, r) == "~":
                    CreateSprite(self, "Clod", TileImage(self.season, "crumble"), (c * TILE + 8, r * TILE + 5), 1,
                                 components=(CrumbleComponent((c, r)),))
        body = Body(*terrain.grave)
        body.grounded = True
        CreateSprite(self, "Farmer", None, terrain.grave, 10, components=(FarmerComponent(body, save.data["hat"]),))
        audio.Preload()
        if not self.demo:
            audio.Music("field1" if self.season < 2 else "field2", (1.0, 1.0, 0.0))
            audio.Duck(1.0)
        super().Init()
        self.transition.center = (int(graveX), int(graveY - 8))

    # Leaving
    def _Center(self):
        body = self.field.farmer.body
        return int(body.x), int(max(0, min(SCREEN_HEIGHT, body.y - 8)))

    def Restart(self):
        self.GoTo(type(self), self._Center())

    def NextField(self):
        FieldScene.levelIndex = min(len(LEVELS) - 1, FieldScene.levelIndex + 1)
        self.GoTo(FieldScene, self._Center())

    def ToAlmanac(self):
        from game.tilldeath.scenes.almanacscene import AlmanacScene
        save.Save()
        self.GoTo(AlmanacScene)

    def ToMenu(self):
        from game.tilldeath.scenes.menuscene import MenuScene
        save.Save()
        self.GoTo(MenuScene)

    def Finale(self):
        from game.tilldeath.scenes.endingscene import EndingScene
        self.GoTo(EndingScene)
