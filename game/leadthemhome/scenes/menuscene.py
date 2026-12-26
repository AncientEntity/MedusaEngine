import math
import random


from engine.systems.renderer import RenderingSystem
from engine.tools.platform import IsPlatformWeb
from game.arcade.launcher import OpenArcade
from game.leadthemhome.assets import Image, PlaySound
from game.leadthemhome.components.seacomponents import ShipComponent
from game.leadthemhome.constants import DUST, FOAM, HALF_HEIGHT, HALF_WIDTH, LAMP, ORDER_GLOW, ORDER_WORLD
from game.leadthemhome.datatypes.pixelfont import WrapText
from game.leadthemhome.prefabs.seaprefabs import SpawnShip
from game.leadthemhome.prefabs.uiprefabs import CreateButton, CreateCanvas, CreateText, DeleteUI
from game.leadthemhome.runstate import StartRun
from game.leadthemhome.save import save
from game.leadthemhome.scenes.logscene import LogScene
from game.leadthemhome.scenes.seascene import SeaScene
from game.leadthemhome.systems.clocksystem import GameClock
from game.leadthemhome.systems.pausesystem import CreateVolumeSliders

LEFT = -118
HOW_TO = ("Aim the lamp with the mouse. Ships steer for your pool of light. Look away, and they hold their last course.\n\n"
          "Bring them to the rock, and keep them off the reefs.\n\n"
          "Hold LEFT MOUSE to focus the beam. It burns monsters, and it burns oil. Ships can't follow it.\n\n"
          "Every ship you lose costs hope. Last six nights.")


class MenuScene(SeaScene):
    """The title. The lamp works, and passing boats follow it."""
    def __init__(self):
        super().__init__()
        self.name = "Menu"
        self.home = [104, 62]
        self._menu = []
        self._shipTimer = 0.5
        self._idle = 0.0
        self._lastMouse = None

    def Build(self):
        super().Build()
        self.soundtrack.Set(music_base=0.8, music_melody=0.8, sea=0.45)
        self.lamp.aim = [-60, -60]
        CreateCanvas(self, self.DrawTitle, ORDER_WORLD - 1)
        CreateCanvas(self, self.DrawTitleGlow, ORDER_GLOW - 1)
        self._ghost = Image("title").copy()  # So that it can be read before the light finds it
        self._ghost.set_alpha(110)
        self.ShowMain()

    def TitlePosition(self):
        ox, oy = self.atmosphere.Offset()
        return int(ox - Image("title").get_width() / 2 - 44), int(oy - 108 + math.sin(GameClock.time * 0.8) * 1.5)

    def DrawTitle(self, target):
        target.blit(Image("title"), self.TitlePosition())

    def DrawTitleGlow(self, target):
        target.blit(self._ghost, self.TitlePosition())

    # ---------------------------------------- Pages
    def Show(self, entities):
        DeleteUI(self, self._menu)
        self._menu = entities

    def ShowMain(self):
        page = [CreateButton(self, "Light the lamp", (LEFT, 6), self.Play, color=LAMP)]
        if save.won:
            page.append(CreateButton(self, "The Long Night", (LEFT, 26), self.PlayLongNight))
        else:
            page.append(CreateButton(self, "The Long Night", (LEFT, 26), self.Locked, sound="empty", color=DUST))
        page += [CreateButton(self, "How to play", (LEFT, 46), self.ShowHowTo),
                 CreateButton(self, "Settings", (LEFT, 66), self.ShowSettings)]
        page.append(CreateButton(self, "All games", (LEFT, 86), lambda: OpenArcade(self.game)))
        if save.bestScore:
            record = f"Best watch: {save.bestScore}"
            if save.bestLongNight:
                record += f"     Longest night: {save.bestLongNight // 60}:{save.bestLongNight % 60:02}"
            page.append(CreateText(self, record, (LEFT + 24, 110), FOAM))
        self.Show(page)

    def Locked(self):
        page = [e for e in self._menu if e.name != "Locked"]
        for entity in self._menu:
            if entity.name == "Locked":
                DeleteUI(self, [entity])
        note = CreateText(self, "See the dawn first.", (LEFT + 104, 27), DUST)
        note.name = "Locked"
        self._menu = page + [note]

    def ShowHowTo(self):
        from engine.constants import ALIGN_TOPLEFT
        self.Show([CreateText(self, WrapText(HOW_TO, 222), (-172, -14), align=ALIGN_TOPLEFT),
                   CreateButton(self, "Back", (LEFT, 102), self.ShowMain)])

    def ShowSettings(self):
        def Back():
            save.Store()
            self.ShowMain()
        page = CreateVolumeSliders(self, LEFT, 6)
        if not IsPlatformWeb():  # The browser handles fullscreen
            page.append(CreateButton(self, "Fullscreen (F11)", (LEFT, 46), self.fade.ToggleFullscreen))
        page.append(CreateButton(self, "Back", (LEFT, 66 if IsPlatformWeb() else 86), Back))
        self.Show(page)

    def Play(self):
        StartRun()
        self.fade.GoTo(LogScene)

    def PlayLongNight(self):
        StartRun(True)
        self.fade.GoTo(LogScene)

    # ---------------------------------------- Life behind the menu
    def Update(self):
        super().Update()
        dt = GameClock.rawDt
        mouse = RenderingSystem.instance.rawMousePosition
        self._idle = 0 if self._lastMouse is not None and mouse != self._lastMouse else self._idle + dt
        self._lastMouse = mouse
        t = GameClock.time * 0.45
        # Left alone, the beam wanders over the title by itself.
        self.lamp.autoAim = (-40 + math.sin(t) * 115, -58 + math.sin(t * 2.3) * 22) if self._idle > 2 else None

        self._shipTimer -= dt
        if self._shipTimer <= 0 and len(self.components[ShipComponent]) < 4:
            self._shipTimer = random.uniform(5, 9)
            y = random.uniform(-20, 100)
            SpawnShip(self, random.choice(("skiff", "skiff", "steamer", "clipper")), [HALF_WIDTH + 14, y],
                      [self.home[0], random.uniform(-10, HALF_HEIGHT)])

    def ShipHome(self, ship):
        PlaySound(self, "dock_0", 0.3)
        self.effects.Ring(self.home, 30, 60, LAMP, 0.7)
        super().ShipHome(ship)
