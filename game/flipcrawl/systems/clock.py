"""Game time. Gameplay systems use scene.clock.dt rather than the engine's deltaTime, so pausing, hit stops and slow
motion affect all of them alike. Nothing in the dungeon uses the wall clock or TimedEvents, which would ignore them."""
from engine.ecs import EntitySystem, Scene
from game.flipcrawl.settings import Clamp


class ClockSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.dt = 0.0           # Game seconds this frame
        self.realDt = 0.0       # Real seconds this frame, for menus
        self.time = 0.0
        self.paused = False
        self.scale = 1.0        # Eases towards targetScale
        self.targetScale = 1.0
        self._stop = 0.0

    def HitStop(self, seconds):
        self._stop = max(self._stop, seconds)

    def Update(self, currentScene : Scene):
        self.realDt = min(self.game.deltaTime, 0.05)
        if self.paused:
            self.dt = 0.0
            return
        if self._stop > 0:
            self._stop -= self.realDt
            self.dt = 0.0
            return
        self.scale += (self.targetScale - self.scale) * Clamp(self.realDt * 10, 0, 1)
        self.dt = self.realDt * self.scale
        self.time += self.dt
