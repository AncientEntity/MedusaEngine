from engine.ecs import Component


class MenuItem:
    def __init__(self, label, action=None, value=None, change=None, enabled=True, note=""):
        self.label = label
        self.action = action    # Called when it is picked
        self.value = value      # Returns what to show on the right: a number 0 to 10 is a slider, a bool is a tick box
        self.change = change    # Called with the new value
        self.enabled = enabled
        self.note = note        # One line about it, shown at the bottom


class MenuComponent(Component):
    """A list of choices for the keyboard and the mouse. MenuSystem runs it and draws it."""
    def __init__(self, items, x, y, width, title=None, onBack=None, panel=True, spacing=18):
        super().__init__()
        self.items = items
        self.x, self.y, self.width = x, y, width    # Centre top, in stage pixels
        self.title = title
        self.onBack = onBack
        self.panel = panel
        self.spacing = spacing
        self.selected = next((i for i, item in enumerate(items) if item.enabled), 0)
        self.age = 0.0
