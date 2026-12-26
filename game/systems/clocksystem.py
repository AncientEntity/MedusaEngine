from engine.ecs import EntitySystem, Scene


class ClockSystem(EntitySystem):
    """Sets scene.dt, which everything on the quilt moves by. It stops for pauses and hits, and slows for big moments.
    Goes first in the scene. Menus and fades use the engine's deltaTime instead."""
    def __init__(self):
        super().__init__([])
        self.paused = False
        self.freezeTime = 0.0
        self.slowTime = 0.0

    def Freeze(self, seconds):
        self.freezeTime = max(self.freezeTime, seconds)

    def Slow(self, seconds):
        self.slowTime = max(self.slowTime, seconds)

    def Update(self, currentScene : Scene):
        delta = self.game.deltaTime
        if self.paused:
            currentScene.dt = 0
        elif self.freezeTime > 0:
            self.freezeTime -= delta
            currentScene.dt = 0
        elif self.slowTime > 0:
            self.slowTime -= delta
            currentScene.dt = delta * 0.35
        else:
            currentScene.dt = delta
        currentScene.time += currentScene.dt
