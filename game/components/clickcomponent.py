from engine.constants import CURSOR_NONE
from engine.ecs import Component


class ClickComponent(Component):
    """Goes next to a ButtonComponent, to call a function when it is clicked."""
    def __init__(self, onClick):
        super().__init__()
        self.onClick = onClick
        self.lastState = CURSOR_NONE
