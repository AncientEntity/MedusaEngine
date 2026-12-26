from engine.constants import CURSOR_NONE
from engine.ecs import Component


class ClickComponent(Component):
    """Goes next to a ButtonComponent, which can't report clicks by itself."""
    def __init__(self, onClick, sound="click"):
        super().__init__()
        self.onClick = onClick
        self.sound = sound
        self.lastState = CURSOR_NONE


class SliderComponent(Component):
    """Goes next to a ButtonComponent. onChange gets a value from 0 to 1 while the mouse is held on it."""
    def __init__(self, value, onChange):
        super().__init__()
        self.value = value
        self.onChange = onChange
        self.dragging = False
