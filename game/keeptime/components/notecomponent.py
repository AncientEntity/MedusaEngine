from engine.ecs import Component


class NoteComponent(Component):
    """An instrument on the staff."""
    def __init__(self, kind, column, row, level=1):
        super().__init__()
        self.kind = kind
        self.column = column
        self.row = row
        self.level = level
        self.silencedUntil = 0      # The pulse step that it can play again on
