import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Scene
from game.noisecomplaint import assets
from game.noisecomplaint.systems.conductorsystem import ConductorSystem
from game.noisecomplaint.systems.effects import EffectsSystem
from game.noisecomplaint.systems.menusystem import MenuSystem
from game.noisecomplaint.systems.rendering import CanvasComponent, CanvasRenderingSystem
from game.noisecomplaint.systems.transition import TransitionSystem
from game.noisecomplaint.windowmode import ApplySaved


class BaseScene(Scene):
    """The systems every screen shares. Subclasses pass their own logic systems and build entities in Build()."""
    def __init__(self, name, track, systems=(), restart=False):
        super().__init__()
        self.name = name
        self.transition = TransitionSystem()
        self.effects = EffectsSystem()
        self.renderer = CanvasRenderingSystem()
        self.systems = [ConductorSystem(track, restart), *systems, MenuSystem(), self.effects, self.transition, self.renderer]

    def Init(self):
        ApplySaved(self.game)
        # Sprites need the display and the renderer keeps its size from the last scene, so nothing earlier than this.
        pygame.mixer.set_num_channels(24)
        assets.PreloadSfx()
        self.Build()
        super().Init()

    def Build(self):
        pass

    def Canvas(self, name, draw, order=0):
        return self.CreateEntity(name, [0, 0], [CanvasComponent(draw, order)])

    def Backdrop(self, room, position=(0, 0)):
        return self.CreateEntity("Room", list(position), [SpriteRenderer(assets.Room(room), -10)])
