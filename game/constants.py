# Game constants. (0, 0) is the middle of the screen, and the whole sea fits on one screen.

SCREEN_SIZE = (400, 240)  # In game pixels
SCREEN_SCALE = 3
HALF_WIDTH = SCREEN_SIZE[0] // 2
HALF_HEIGHT = SCREEN_SIZE[1] // 2

# The sea is seen at an angle, so circles on the water are this much shorter than they are wide.
SQUASH = 0.72

# ---------------------------------------- Draw order. World sprites are sorted by y between the two WORLD values.
ORDER_SEA = 0
ORDER_WORLD = 10
ORDER_WORLD_END = 18
ORDER_PARTICLES = 20
ORDER_DARKNESS = 50
ORDER_GLOW = 60  # Everything from here up ignores the darkness
ORDER_HUD = 90
ORDER_TEXT = 100
ORDER_OVERLAY = 150
ORDER_BUTTON = 200
ORDER_BUTTON_TEXT = 210
ORDER_CURSOR = 400
ORDER_FADE = 1000

# ---------------------------------------- Palette
INK = (13, 14, 28)
NAVY = (27, 35, 64)
SLATE = (44, 62, 102)
TEAL = (63, 107, 125)
FOAM = (127, 166, 163)
BONE = (242, 234, 208)
DUST = (150, 146, 150)
LAMP = (255, 211, 122)
EMBER = (232, 137, 74)
BLOOD = (222, 72, 70)
SICK = (143, 209, 106)
LILAC = (199, 182, 232)

# ---------------------------------------- Rules
MAX_NIGHT = 6
STARTING_HOPE = 5
CONVOY_WINDOW = 5.0  # Seconds between arrivals for them to count as one convoy
