from engine.datatypes.sprites import Sprite
from engine.ecs import Component


class PlayerComponent(Component):
    def __init__(self, idleAnim : Sprite = None, runAnim : Sprite = None):
        super().__init__()
        self.useArrowKeys = False # Otherwise WASD
        self.speed = 500

        self._tintEvent = None

        self.idleAnim = idleAnim
        self.runAnim = runAnim
