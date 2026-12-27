from engine.ecs import EntitySystem, Scene
from game.noisecomplaint.rhythm import conductor


class ConductorSystem(EntitySystem):
    """Winds the clock once per frame. Must be the first system in every scene."""
    def __init__(self, track=None, restart=False):
        super().__init__([])
        self.track, self.restart = track, restart

    def OnEnable(self, currentScene: Scene):
        if self.track:
            conductor.Play(self.track, self.restart)
        elif self.track is None:
            conductor.Resume()

    def Update(self, currentScene: Scene):
        conductor.Tick()
