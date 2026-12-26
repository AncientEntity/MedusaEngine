# Game constants: screen layout, palette and draw order.

VIEW_W, VIEW_H = 480, 270   # The game is drawn at this size, then scaled up to the window.
WINDOW_SCALE = 3
SURFACE_Y = 96              # Where the sky meets the water.
SEABED_Y = 240

# Palette. Shared with game/deckhand/tools/pixelkit.py.
INK = (20, 19, 43)
NAVY = (31, 42, 77)
BLUE = (47, 93, 140)
DEEP = (29, 74, 107)
TEAL = (31, 122, 140)
AQUA = (63, 181, 168)
FOAM = (168, 230, 207)
CREAM = (255, 243, 214)
SAND = (232, 196, 138)
OCHRE = (201, 138, 75)
BROWN = (122, 74, 58)
UMBER = (74, 42, 53)
RED = (217, 72, 74)
CORAL = (244, 120, 92)
PEACH = (255, 176, 138)
YELLOW = (255, 211, 92)
GOLD = (232, 154, 44)
PLUM = (107, 58, 110)
VIOLET = (155, 95, 168)
PINK = (238, 154, 192)
SLATE = (90, 101, 128)
GREY = (147, 163, 181)
SILVER = (207, 219, 224)
GREEN = (95, 168, 79)
LIME = (168, 207, 90)

# Draw order
ORDER_SKY = 0
ORDER_MONSTER = 10
ORDER_BOAT = 12
ORDER_WATER = 20
ORDER_FISH = 30
ORDER_LINE = 38
ORDER_CATCH = 40
ORDER_DARK = 44
ORDER_FX = 50
ORDER_HUD = 60
ORDER_HAND = 64
ORDER_AIR = 68
ORDER_TOP = 72
ORDER_PANEL = 80
ORDER_BUTTON = 82
ORDER_PAUSE = 90
ORDER_WIPE = 100

# Button layers. Only the buttons on the highest layer present can be used.
LAYER_GAME = 0
LAYER_POPUP = 5
LAYER_PAUSE = 10
