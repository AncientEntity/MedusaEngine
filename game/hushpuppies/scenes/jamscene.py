"""Base for every scene in the game: pausing, hit stops, menus, and the wipe between scenes."""
import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Scene
from engine.systems.renderer import RenderingSystem
from game.arcade.launcher import OpenArcade
from game.hushpuppies import sound
from game.hushpuppies.constants import DEPTH_MENU, DEPTH_WIPE, VIEW_H, VIEW_W, WINDOW_SCALE
from game.hushpuppies.systems.menusystem import MenuSystem
from game.hushpuppies.systems.wipesystem import WipeSystem


class JamScene(Scene):
    def __init__(self):
        super().__init__()
        self.rendering = RenderingSystem()
        self.rendering.overrideRenderScale = WINDOW_SCALE
        self.rendering.backgroundColor = (13, 12, 24)
        self.menus = MenuSystem()
        self.wipe = WipeSystem()

        # Systems run in this order. Those in pausable are skipped while the game is paused.
        self.systems = []
        self.pausable = []

        self.canvasRenderers = {}
        self.isPaused = False
        self.realDelta = 0.0    # The frame's real length. deltaTime is 0 while paused or in a hit stop.
        self.time = 0.0         # Seconds of unpaused play
        self.hitStop = 0.0

    def Canvas(self, name, drawOrder, screenSpace=True, size=(VIEW_W, VIEW_H), position=(0, 0)):
        """A see-through surface that systems draw on every frame."""
        surface = pygame.Surface(size, pygame.SRCALPHA).convert_alpha()
        renderer = SpriteRenderer(None, drawOrder, screenSpace)
        renderer.sprite = surface   # A bare surface, so drawing on it shows without rebuilding a Sprite.
        self.CreateEntity(name, list(position), [renderer])
        self.canvasRenderers[name] = renderer
        return surface

    def ShowCanvas(self, name, isShown):
        """Hide a canvas while it's empty. Blending a whole screen of nothing isn't free."""
        self.canvasRenderers[name].enabled = isShown

    def Init(self):
        sound.Start()
        self.menuCanvas = self.Canvas("Menu Canvas", DEPTH_MENU)
        self.wipeCanvas = self.Canvas("Wipe Canvas", DEPTH_WIPE)
        super().Init()

    def HitStop(self, seconds):
        self.hitStop = max(self.hitStop, seconds)

    def Update(self):
        engine = self.game
        delta = engine.deltaTime
        self.realDelta = delta
        if self.isPaused:
            engine.deltaTime = 0.0
        elif self.hitStop > 0:
            self.hitStop -= delta
            engine.deltaTime = 0.0
        self.time += engine.deltaTime

        self.HandleNewComponents()
        for system in self.systems:
            if self.isPaused and system in self.pausable:
                continue
            system.Update(self)
        self.UpdateMusic()
        sound.Tick(delta)
        engine.deltaTime = delta

    def UpdateMusic(self):
        pass

    def GoTo(self, sceneClass, focus=(0, 0)):
        """Close the wipe, swap the scene, and open it again on the other side."""
        self.wipe.Close(focus, lambda: self.game.LoadScene(sceneClass))

    def Quit(self):
        self.wipe.Close((0, 0), lambda: OpenArcade(self.game))

    def IsBusy(self):
        """True while a wipe is covering the screen, when input should be ignored."""
        return self.wipe.IsClosing()
