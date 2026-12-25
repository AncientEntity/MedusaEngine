from engine.ecs import Component


class MenuItemComponent(Component):
    """A line in a menu. `label` is a function, so the text can change, and `onAdjust` receives -1 or 1 from left and right."""
    def __init__(self, label, onSelect=None, onAdjust=None, width=150, enabled=None):
        super().__init__()
        self.label = label
        self.onSelect = onSelect
        self.onAdjust = onAdjust
        self.width = width
        self.isEnabled = enabled or (lambda: True)
        self.selected = False
        self.press = 0.0
