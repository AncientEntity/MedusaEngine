from engine.ecs import Scene
from game.undermost.constants import DRAW_FADE
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.settings import Settings
from game.undermost.systems.rendering import JamRenderingSystem

FADE_TIME = 0.3


class BaseScene(Scene):
    """Adds what every scene here needs: the custom renderer, a clock that can be paused, and fades."""
    def __init__(self):
        super().__init__()
        self.rendering = JamRenderingSystem()
        self.dt = 0.0           # Seconds of game time this frame. 0 while paused.
        self.frozen = False
        self.fade = 1.0         # 1 is black
        self._nextScene = None

    # The engine compares exact types, but our renderer is a subclass.
    def GetSystemByClass(self, systemType):
        for system in self.systems:
            if isinstance(system, systemType):
                return system
        return None

    def Init(self):
        Settings.Load()
        self.CreateEntity("Fade", [0, 0], [CanvasRenderer(self._DrawFade, DRAW_FADE)])
        super().Init()

    def Update(self):
        delta = self.game.deltaTime
        self.dt = 0.0 if self.frozen else min(delta, 1 / 30)
        if self._nextScene:
            self.fade = min(1.0, self.fade + delta / FADE_TIME)
            if self.fade >= 1.0:
                scene, self._nextScene = self._nextScene, None
                self.game.LoadScene(scene)
        elif self.fade > 0:
            self.fade = max(0.0, self.fade - min(delta, 0.05) / FADE_TIME)
        super().Update()

    def FadeTo(self, scene):
        if not self._nextScene:
            self._nextScene = scene

    def IsFading(self):
        return self._nextScene is not None

    def _DrawFade(self, target, rendering):
        if self.fade > 0: # Closing shutters
            w, h = target.get_size()
            band = int(h / 2 * self.fade + 0.5)
            target.fill((12, 9, 18), (0, 0, w, band))
            target.fill((12, 9, 18), (0, h - band, w, band))
