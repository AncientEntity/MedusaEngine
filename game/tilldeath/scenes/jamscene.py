from engine.ecs import Scene
from game.tilldeath.assets import INK, SCREEN_HEIGHT, SCREEN_WIDTH, Art
from game.tilldeath.entities import CreateSprite
from game.tilldeath.systems.effectssystem import EffectsSystem
from game.tilldeath.systems.menusystem import MenuSystem
from game.tilldeath.systems.pixelrenderer import PixelRenderingSystem
from game.tilldeath.systems.transitionsystem import TransitionSystem


class JamScene(Scene):
    """What every scene shares: a crisp 3x view, effects, a menu, and iris transitions. World and screen are the same size, with
    world (0, 0) at the top left."""
    def __init__(self):
        super().__init__()
        self.effects = EffectsSystem()
        self.menu = MenuSystem()
        self.transition = TransitionSystem()
        self.rendering = PixelRenderingSystem()
        self.rendering.overrideRenderScale = 3
        self.rendering.backgroundColor = INK
        self.rendering.cameraPosition = [SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2]

    def FinishSystems(self, systems):
        """Rendering goes last, so what's drawn is always this frame's state."""
        self.systems += systems + [self.menu, self.effects, self.transition, self.rendering]

    def CreateSky(self, season):
        """Returns (entity, parallax depth) pairs."""
        layers = []
        for name, depth, order in (("sky", 0, -100), ("far", 3, -90), ("near", 7, -80)):
            entity, _ = CreateSprite(self, f"Sky {name}", Art(f"{name}{season}"), (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2), order)
            layers.append((entity, depth))
        return layers

    def GoTo(self, sceneClass, center=None):
        self.menu.locked = True
        self.transition.GoTo(sceneClass, center)
