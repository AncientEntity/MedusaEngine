from engine.constants import CURSOR_NONE
from engine.ecs import Component


# Calls onClick when the ButtonComponent on the same entity gets clicked.
class ClickComponent(Component):
    def __init__(self, onClick):
        super().__init__()
        self.onClick = onClick
        self.lastState = CURSOR_NONE
