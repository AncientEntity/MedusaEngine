"""Layout, colours and draw orders. Everything is in window pixels, as the game renders at a scale of 1."""

SCREEN_SIZE = (1280, 720)
FONT = "georgia,constantia,dejavuserif,timesnewroman"

# The staff: 16 steps wide, and the 9 positions of a five line staff tall
COLUMNS = 16
ROWS = 9
CELL = 56
GRID_LEFT = 192
GRID_TOP = 84
GRID_WIDTH = COLUMNS * CELL
GRID_HEIGHT = ROWS * CELL
STEPS_PER_BEAT = 4

INK = (38, 30, 44)
INK_SOFT = (104, 88, 98)
PAPER = (244, 232, 208)
PAPER_DARK = (222, 204, 172)
GOLD = (232, 170, 60)
RED = (214, 66, 66)
WHITE = (255, 252, 244)

ORDER_PAGE = -1000
ORDER_GRID = -900
ORDER_GROUND = -500
ORDER_STACKS = 0        # Plus the y position, so nearer stacks cover farther ones
ORDER_EFFECTS = 2000
ORDER_UI = 5000
ORDER_OVERLAY = 7000    # Pause, results
ORDER_FADE = 9000


def FromTopLeft(x, y):
    """The engine's origin is the centre of the screen. Everything here is laid out from the top left."""
    return [x - SCREEN_SIZE[0] / 2, y - SCREEN_SIZE[1] / 2]


def CellCentre(column, row):
    return FromTopLeft(GRID_LEFT + (column + 0.5) * CELL, GRID_TOP + (row + 0.5) * CELL)


def CellAt(position):
    """The (column, row) under a position, or None if it's off the staff."""
    column = (position[0] + SCREEN_SIZE[0] / 2 - GRID_LEFT) // CELL
    row = (position[1] + SCREEN_SIZE[1] / 2 - GRID_TOP) // CELL
    if 0 <= column < COLUMNS and 0 <= row < ROWS:
        return int(column), int(row)
    return None
