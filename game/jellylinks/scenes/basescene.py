from engine.ecs import Scene
from engine.systems.audio import AudioSystem
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem
from game.jellylinks import ui
from game.jellylinks.components.canvasrenderer import CanvasRenderer
from game.jellylinks.systems.menusystem import MenuSystem
from game.jellylinks.systems.transitionsystem import TransitionSystem


class BaseScene(Scene):
    """What every scene in the game shares: a canvas to draw on, menus, sound and transitions."""
    def __init__(self, gameSystems):
        super().__init__()
        rendering = RenderingSystem()
        rendering.worldPixelsToScreenPixels = 1 / ui.SCREEN_SIZE[0]
        rendering.backgroundColor = ui.INK
        self.menus = MenuSystem()
        self.transition = TransitionSystem()
        self.canvas = None
        # Drawing to the canvas happens after rendering, so it shows up on the next frame
        self.systems = [rendering, UISystem(), self.menus, *gameSystems, AudioSystem(), self.transition]

    def Init(self):
        self.canvas = CanvasRenderer(ui.SCREEN_SIZE, 0, transparent=False)
        self.CreateEntity("Canvas", [0, 0], [self.canvas])
        super().Init()

    def GoTo(self, sceneClass):
        return self.transition.GoTo(sceneClass)
