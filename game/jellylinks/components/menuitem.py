from engine.components.ui.uicomponent import UIComponent


class MenuItem(UIComponent):
    """One thing in a menu that can be selected. MenuSystem draws it and calls its functions."""
    def __init__(self, label, position, size, onSelect=None, onAdjust=None, getValue=None, draw=None, enabled=True, onDeny=None):
        super().__init__()
        self.label = label
        self.SetBounds(size)
        self.SetAnchorOffset(position)      # From the middle of the screen
        self.onSelect = onSelect
        self.onAdjust = onAdjust            # Called with -1 or 1
        self.getValue = getValue            # A string, or a number from 0 to 1 that is drawn as a slider
        self.draw = draw                    # draw(surface, item, selected) for a custom look
        self.usable = enabled
        self.onDeny = onDeny
        self.lastLook = None
