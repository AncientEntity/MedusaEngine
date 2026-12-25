"""Numbers and colours shared across the game."""

TILE = 16
COLS, ROWS = 30, 15
VIEW_W, VIEW_H = 480, 270
WINDOW_SCALE = 3
HUD_H = 30

# World position of the map's top left corner. World (0, 0) is the middle of the screen.
MAP_X = -VIEW_W // 2
MAP_Y = -VIEW_H // 2 + HUD_H

# Palette
INK = (20, 18, 31)
NIGHT = (30, 31, 58)
NAVY = (42, 45, 84)
INDIGO = (66, 66, 120)
SLATE = (98, 114, 164)
MIST = (164, 186, 214)
CREAM = (250, 240, 214)
AMBER = (255, 200, 87)
ORANGE = (242, 129, 59)
RED = (216, 67, 78)
WINE = (122, 42, 75)
BROWN = (110, 66, 56)
TAN = (196, 138, 90)
PINK = (244, 154, 160)
GREEN = (79, 157, 105)
LIME = (186, 222, 96)
MINT = (165, 224, 160)
SMOKE = (150, 120, 160)

# Draw order. Actors and furniture sort between DEPTH_ACTORS and DEPTH_ACTORS + map height.
DEPTH_FLOOR = -1000
DEPTH_SMELL = -900
DEPTH_WALLS = -800
DEPTH_CONES = -700
DEPTH_ACTORS = 0
DEPTH_SHADE = -750
DEPTH_FX = 500
DEPTH_WORLDUI = 600
DEPTH_HUD = 1000
DEPTH_MENU = 2000
DEPTH_WIPE = 5000


def TileCentre(x, y):
    return [MAP_X + x * TILE + TILE // 2, MAP_Y + y * TILE + TILE // 2]


def TileAt(position):
    return int((position[0] - MAP_X) // TILE), int((position[1] - MAP_Y) // TILE)
