"""Tile ids, layout and every balance number."""

WINDOW = (1280, 720)
SCREEN = (640, 360)         # Render target, scaled up to the window
TILE = 16
MAP_W, MAP_H = 32, 112
FIELD_W = MAP_W * TILE      # The map fills the screen left of the side panel

# Tiles
AIR, ROCK, IRON, GLOW, GAS, BOULDER, BEDROCK, SEAL, SCAFFOLD, WATER, POD, CHEST = range(12)
SOLID = frozenset((ROCK, IRON, GLOW, GAS, BOULDER, BEDROCK, SEAL, POD, CHEST))
DIGGABLE = frozenset((ROCK, IRON, GLOW, GAS, BOULDER, CHEST))

# Rows, from the sky down
SURFACE_ROW = 8
SEAL_ROWS = (68, 38, 8)     # Top row of each two row seal, in the order the player meets them
SEAL_HANDS = (12, 24, 36)
DOOR_LEFT, DOOR_RIGHT = 13, 18
START_FLOOR = 94
STRATA_NAMES = ("The Cinder Deeps", "The Slate Dark", "The Ironroot")

# Draw order
DRAW_SKY, DRAW_WORLD, DRAW_BUILDING, DRAW_CITIZEN, DRAW_BOULDER, DRAW_PLAYER = -10, 0, 5, 10, 12, 15
DRAW_MAGMA, DRAW_FX, DRAW_LIGHT, DRAW_OVERLAY, DRAW_HUD, DRAW_MENU, DRAW_FADE = 20, 22, 30, 40, 50, 60, 70

# Player
GRAVITY = 640
RUN_SPEED = 98
CLIMB_SPEED = 118
JUMP_SPEED = 165
JET_ACCEL = 980
JET_MAX = 125
STEAM_TIME = 1.5            # Seconds of flight in a full tank
DIG_REACH = 46
BUILD_REACH = 9.5 * TILE
MAX_HEARTS = 5
DIG_TIME = {ROCK: 0.27, IRON: 0.36, GLOW: 0.40, GAS: 0.12, BOULDER: 0.75, CHEST: 0.2}

# City
FARM_FEEDS, FARM_KITCHEN = 8, 3
HOUSE_BEDS = 4
LIGHT_BUILDING, LIGHT_LANTERN = 6.0, 9.0
GROWTH_TIME = 17.0
HOMELESS_TIME = 24.0
SALVAGE = 0.7

class Blueprint:
    def __init__(self, key, name, size, cost, workers, short, desc, sprites):
        self.key, self.name, self.size, self.cost = key, name, size, cost # cost is (stone, iron, glow)
        self.workers, self.short, self.desc, self.sprites = workers, short, desc, sprites

BLUEPRINTS = {b.key: b for b in (
    Blueprint("scaffold", "Scaffold", (1, 1), (1, 0, 0), 0, "Climb it, build on it", "Holds up buildings over a gap. Hold W to climb it.", ["scaffold"]),
    Blueprint("house", "Burrow", (2, 2), (18, 0, 0), 0, "4 beds", "4 beds, +1 for each Burrow it touches. Rest inside to heal.", ["house0"]),
    Blueprint("farm", "Cap Farm", (2, 2), (12, 2, 0), 1, "Feeds 8", "Feeds 8 hands, or 11 if it touches a Burrow.", ["farm0", "farm1"]),
    Blueprint("forge", "Forge", (2, 2), (18, 8, 0), 2, "+1 drill level", "+1 drill level while staffed. Higher rock is harder.", ["forge0", "forge1"]),
    Blueprint("moles", "Mole Hall", (2, 2), (16, 8, 0), 2, "Digs ore for you", "Moles dig out ore within 7 tiles, then plain stone.", ["moles0", "moles1"]),
    Blueprint("lantern", "Lantern", (1, 1), (3, 0, 2), 0, "Spreads light", "Hangs anywhere. You can only build where it is lit.", ["lantern"]),
    Blueprint("chiller", "Chiller", (2, 2), (12, 6, 6), 2, "Slows the magma", "Slows the magma. The closer to it, the stronger.", ["chiller0", "chiller1"]),
)}
BUILD_ORDER = ("scaffold", "house", "farm", "forge", "moles", "lantern", "chiller")
JOB_PRIORITY = ("farm", "forge", "chiller", "moles")

# Magma, in tiles per second
MAGMA_START_ROW = 106.0
MAGMA_SPEED = (0.045, 0.070, 0.095)
SURGE_PERIOD, SURGE_WARNING, SURGE_TIME = 78.0, 6.0, 4.0
SURGE_TILES = (2.0, 3.0, 4.0)
WATER_STALL, WATER_PUSH, STALL_MAX = 1.1, 1.6, 35.0
DIFFICULTIES = (("Calm", 0.6, 0.7), ("Steady", 1.0, 1.0), ("Fierce", 1.5, 1.6)) # name, magma speed, score multiplier

BOONS = {
    "boiler": ("Big Boiler", "Your steam pack", "lasts 60% longer.", "drill"),
    "reach": ("Long Shaft", "Your drill reaches", "one tile further.", "drill"),
    "bits": ("Diamond Bits", "You dig 30%", "faster.", "drill"),
    "bunks": ("Bunk Beds", "Every Burrow gets", "one more bed.", "bed"),
    "thrift": ("Thrifty Hands", "Buildings cost 25%", "less stone and iron.", "stone"),
    "frost": ("Frost Vein", "The magma rises", "15% slower.", "glow"),
    "hide": ("Thick Hide", "+2 hearts, and you", "heal completely.", "heart"),
    "lucky": ("Lucky Pick", "1 in 3 digs give", "double.", "iron"),
    "wick": ("Wide Wick", "All lights reach", "2 tiles further.", "glow"),
    "strangers": ("Strangers", "3 lost miners join", "you right now.", "hand"),
}
