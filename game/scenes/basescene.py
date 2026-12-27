from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem

import pygame

from game.components.panel import Panel
from game.core.ghostart import Image
from game.core.gfx import *
from game.core.run import Run
from game.core.save import Save, PATIENCE
from game.core.sound import MusicSystem
from game.data.shop import LAYOUTS
from game.systems.effectssystem import EffectsSystem
from game.systems.fadesystem import FadeSystem
from game.systems.menusystem import MenuSystem, Menu, MenuItem
from game.systems.panelsystem import PanelSystem


class BaseScene(Scene):
    """What every screen of the game shares: a backdrop, menus, music and scene changes."""
    music = "music_title"
    background = None
    canPause = False

    def __init__(self):
        super().__init__()
        self.name = type(self).__name__
        self.paused = False
        self.menu = MenuSystem()
        self.fade = FadeSystem()
        self.effects = EffectsSystem()
        self.renderer = RenderingSystem()
        self.renderer.overrideRenderScale = 1
        self.renderer.backgroundColor = INK
        # Menus are first so they can swallow key presses, and rendering last so it draws what this frame changed.
        self.systems = [self.menu, *self.GameSystems(), self.effects, self.fade, PanelSystem(), MusicSystem(self.music), self.renderer]

    def GameSystems(self):
        return []

    def Build(self):
        """Create entities here."""

    def Init(self):
        if self.background:
            backdrop = SpriteRenderer(None, -100, screenSpace=True)
            backdrop.sprite = Image(self.background)
            self.CreateEntity("Backdrop", [0, 0], [backdrop])
        self.Build()
        super().Init()
        self.Ready()

    def Ready(self):
        """Called once every system is enabled. Open menus here."""

    def Disable(self):
        super().Disable()
        # The engine keeps every RenderingSystem in this dict, and with it the whole old scene.
        Input.onWindowResized.pop(self.renderer, None)

    def AddPanel(self, name, rect, draw, key=None, order=10, screenSpace=True):
        panel = Panel(rect[2:], draw, key, order, screenSpace)
        self.CreateEntity(name, Place(*rect), [panel])
        return panel

    def GoTo(self, scene):
        self.fade.GoTo(scene)

    # -------- Menus used on more than one screen

    def OpenPause(self):
        from game.scenes.titlescene import TitleScene
        self.menu.Open(Menu([
            MenuItem("Resume", self.menu.CloseAll),
            MenuItem("Restart this night", self.RestartNight),
            MenuItem("How to play", self.OpenHowTo),
            MenuItem("Settings", self.OpenSettings),
            MenuItem("Main menu", lambda: self.GoTo(TitleScene)),
        ], "PAUSED", y=140, onBack=self.menu.CloseAll))

    def RestartNight(self):
        """Back to how things were when this night's planning began."""
        from game.scenes.foundryscene import FoundryScene
        from game.scenes.shiftscene import ShiftScene
        Run.current = Run.FromDict(Save.Get("run"))
        self.GoTo(ShiftScene if Run.current.night == 1 else FoundryScene)

    def OpenSettings(self):
        def Setting(key):
            return lambda: Save.Get(key), lambda value: Save.Set(key, value)

        def SetFullscreen(value):
            Save.Set("fullscreen", value)
            try:
                pygame.display.toggle_fullscreen()
                self.game.display = pygame.display.get_surface()
            except pygame.error:
                Save.Set("fullscreen", not value)

        def Back():
            Save.Store()
            self.menu.Close()

        self.menu.Open(Menu([
            MenuItem("Music", slider=Setting("music")),
            MenuItem("Sounds", slider=Setting("sfx")),
            MenuItem("Guests wait", choice=(*Setting("patience"), list(PATIENCE))),
            MenuItem("Type case order", choice=(*Setting("layout"), list(LAYOUTS))),
            MenuItem("Screen shake", choice=(*Setting("shake"), [True, False])),
            MenuItem("Fullscreen", choice=(lambda: Save.Get("fullscreen"), SetFullscreen, [True, False])),
            MenuItem("Back", Back),
        ], "SETTINGS", y=120, width=250, onBack=Back))

    def OpenHowTo(self):
        from game.scenes.howto import PAGES
        page = {"index": 0}
        menu = Menu([], "HOW TO PLAY", y=258, width=120, body=lambda surface, top: PAGES[page["index"]](surface, top), bodyHeight=164,
                    onBack=self.menu.Close)

        def Next():
            page["index"] += 1
            if page["index"] == len(PAGES):
                self.menu.Close()
                return
            menu.title = f"HOW TO PLAY  {page['index'] + 1}-{len(PAGES)}"
            menu.items[0].label = "Next" if page["index"] < len(PAGES) - 1 else "Done"
            menu.index = 0
            self.menu.age += 1
        menu.title = f"HOW TO PLAY  1-{len(PAGES)}"
        menu.items = [MenuItem("Next", Next), MenuItem("Close", self.menu.Close)]
        self.menu.Open(menu)
