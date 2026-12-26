from engine.constants import CURSOR_NONE
from engine.ecs import Component


class ClickComponent(Component):
    """Calls a function when the button on the same entity is clicked. Only the highest layer on screen can be used."""
    def __init__(self, onClick, layer=0, quiet=False):
        super().__init__()
        self.onClick = onClick
        self.layer = layer
        self.quiet = quiet
        self.lastState = CURSOR_NONE
