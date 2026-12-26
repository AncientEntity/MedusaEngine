from engine.datatypes.sprites import Sprite
from engine.ecs import Component


# Walks back and forth, and turns around at walls.
class NPCComponent(Component):
    def __init__(self, idleAnim : Sprite = None, runAnim : Sprite = None):
        super().__init__()
        self.idleAnim = idleAnim
        self.runAnim = runAnim
        self.speed = 50 # Negative to start walking left
