"""Numbers shared by the whole game. Table space: (0, 0) is the top left corner of the 224x320 table, y points down."""

VIEW_W, VIEW_H = 400, 320
PIXEL_SCALE = 3
TABLE_W, TABLE_H = 224, 320
PANEL_W = (VIEW_W - TABLE_W) // 2

# Dungeon grid that monsters walk on.
CELL = 16
COLS, ROWS = 13, 12
GRID_X, GRID_Y = 8, 26
DANGER_Y = GRID_Y + ROWS * CELL     # Monsters stepping past the last row strike the hero.

DOOR_X = (48, 112, 176)
DOOR_HALF = 13

# Ball and flippers.
PHYSICS_DT = 1 / 240
GRAVITY = 300.0
BALL_RADIUS = 5.0
MAX_SPEED = 470.0
FLIPPER_LENGTH = 40.0
FLIPPER_LONG = 43.0
FLIPPER_LEFT = (64, 276)
FLIPPER_RIGHT = (160, 276)
FLIPPER_REST = 0.48                 # Radians below horizontal
FLIPPER_UP = 0.50                   # Radians above horizontal
LAUNCH_POS = (112, 258)
DRAIN_Y = 326

# Draw orders
ORDER_FLOOR = 0
ORDER_UNDER = 5
ORDER_STATIC = 10
ORDER_MONSTER = 20
ORDER_FLIPPER = 30
ORDER_BALL = 40
ORDER_OVER = 70
ORDER_WALLS = 60
ORDER_PANEL = 100
ORDER_HUD = 110
ORDER_OVERLAY = 190
ORDER_MENU = 200
ORDER_FADE = 300


class Pal:
    """The whole game is drawn from these colours."""
    BLACK = (13, 11, 20)
    INK = (26, 22, 40)
    DUSK = (45, 38, 66)
    SLATE = (74, 68, 102)
    STONE = (118, 114, 146)
    FOG = (172, 172, 192)
    BONE = (236, 228, 206)
    WHITE = (255, 252, 240)
    RED = (214, 58, 72)
    WINE = (118, 28, 58)
    ORANGE = (240, 128, 52)
    GOLD = (252, 200, 72)
    BROWN = (124, 74, 54)
    GREEN = (96, 184, 88)
    PINE = (34, 88, 80)
    TEAL = (64, 200, 184)
    BLUE = (74, 122, 220)
    SKY = (140, 208, 248)
    VIOLET = (146, 82, 200)
    PINK = (240, 130, 180)


def CellCenter(col, row):
    return [GRID_X + col * CELL + CELL / 2, GRID_Y + row * CELL + CELL / 2]


def Clamp(value, low, high):
    return low if value < low else high if value > high else value
