from engine.ecs import EntitySystem
from game.undermost.constants import *
from game.undermost.systems.rendering import PointerSystem


class CameraSystem(EntitySystem):
    """Follows the digger up and down the shaft, leaning towards the mouse. scene.cameraTarget overrides it."""
    def __init__(self):
        super().__init__()
        self.y = None

    def Update(self, currentScene):
        pointer = currentScene.GetSystemByClass(PointerSystem)
        if currentScene.cameraTarget is not None:
            target, speed = currentScene.cameraTarget, 1.6
        else:
            lean = (pointer.position[1] - SCREEN[1] / 2) * 0.22
            target, speed = currentScene.player.position[1] - 14 + lean, 6
        half = SCREEN[1] / 2
        target = max(half - 64, min(MAP_H * TILE - half, target))
        if self.y is None:
            self.y = target
        if not currentScene.frozen or currentScene.run.won:
            self.y += (target - self.y) * min(1, self.game.deltaTime * speed)
        shake = currentScene.fx.GetShake() if not currentScene.frozen else (0, 0)
        # The world stays inside its column, so only the view moves sideways when shaking
        currentScene.rendering.cameraPosition = [SCREEN[0] / 2 + shake[0], round(self.y) + shake[1]]
