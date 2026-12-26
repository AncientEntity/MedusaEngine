SCREEN_WIDTH = 320      # World units. The window is a whole multiple of this, so pixels stay square.
SCREEN_HEIGHT = 180
HALF_WIDTH = SCREEN_WIDTH // 2
HALF_HEIGHT = SCREEN_HEIGHT // 2
RENDER_SCALE = 4

# Draw orders. Two renderers must not share one where it matters which is on top.
ORDER_QUILT = -1000
ORDER_WINDOW_LIGHT = -900
ORDER_VIGNETTE = -800
ORDER_UNDER = -100      # Thread, shadows, warnings
ORDER_CAT = 0
ORDER_BLANKET = 5
ORDER_PICKUP = 8
ORDER_NIGHTMARE = 10
ORDER_BOSS = 9
ORDER_OVER = 500        # The needle, particles, popups
ORDER_HUD = 600
ORDER_PAUSE = 900
ORDER_FADE = 2000

INK = (38, 26, 58)
CREAM = (255, 243, 214)
CORAL = (255, 112, 104)
MUSTARD = (255, 200, 87)
MINT = (120, 214, 160)
SKY = (110, 180, 255)
LAVENDER = (178, 152, 255)
PINK = (255, 158, 203)
WHITE = (255, 255, 255)

CAT_POSITION = (0, 6)
CAT_RADIUS = 17
MAX_LIVES = 9
FINAL_HOUR = 9
