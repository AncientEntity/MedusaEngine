"""Rules for crops: what each stage looks like to the player's feet, and how nights and compost grow them."""
from game.tilldeath.logic.movement import BOUNCE_SPEEDS, HALF_WIDTH, HEIGHT, TILE

RIPE = 3
COMPOST_RADIUS = 44
PRIZE_COMPOST = 2       # Composted this many times, a crop turns golden.

PUMPKIN, BEAN, PUFFCAP, CHILLI = "P", "B", "M", "H"
KINDS = (PUMPKIN, BEAN, PUFFCAP, CHILLI)
NAMES = {PUMPKIN: "Pumpkin", BEAN: "Beanstalk", PUFFCAP: "Puffcap", CHILLI: "Chilli"}
VALUES = {PUMPKIN: 10, BEAN: 12, PUFFCAP: 14, CHILLI: 16}

PUMPKIN_TOPS = (0, 8, 20, 32)
PUMPKIN_HALF_WIDTHS = (0, 6, 10, 15)
LEAF_HEIGHTS = (40, 80, 120)
LEAF_OFFSETS = (7, -7, 7)
LEAF_HALF_WIDTH = 12
PUFFCAP_TOPS = (0, 8, 13, 18)
PUFFCAP_HALF_WIDTHS = (0, 7, 10, 14)


def CropShape(kind, stage, plot):
    """The platforms and bouncers for one crop, as (platforms, bouncers) without the plot index."""
    x, ground = plot[0] * TILE + 8, plot[1] * TILE
    if stage <= 0:
        return [], []
    if kind == PUMPKIN:
        half = PUMPKIN_HALF_WIDTHS[stage]
        return [(x - half, x + half, ground - PUMPKIN_TOPS[stage])], []
    if kind == BEAN:
        return [(x + LEAF_OFFSETS[i] - LEAF_HALF_WIDTH, x + LEAF_OFFSETS[i] + LEAF_HALF_WIDTH, ground - LEAF_HEIGHTS[i])
                for i in range(stage)], []
    if kind == PUFFCAP:
        half = PUFFCAP_HALF_WIDTHS[stage]
        return [], [(x - half, x + half, ground - PUFFCAP_TOPS[stage], BOUNCE_SPEEDS[stage])]
    return [], []


def ApplyCrops(terrain, crops):
    """crops maps a plot index to (kind, stage)."""
    terrain.platforms = []
    terrain.bouncers = []
    for index, (kind, stage) in crops.items():
        platforms, bouncers = CropShape(kind, stage, terrain.plots[index])
        terrain.platforms += [p + (index,) for p in platforms]
        terrain.bouncers += [b + (index,) for b in bouncers]


def PickRect(kind, stage, plot):
    """Where the player can reach a crop from (left, top, right, bottom)."""
    x, ground = plot[0] * TILE + 8, plot[1] * TILE
    height = {PUMPKIN: PUMPKIN_TOPS[stage] + 8, BEAN: (LEAF_HEIGHTS[stage - 1] if stage else 0) + 14,
              PUFFCAP: PUFFCAP_TOPS[stage] + 38, CHILLI: 14 + stage * 6}[kind]
    half = 14 if kind != PUMPKIN else 17
    return x - half, ground - height, x + half, ground


def PlantRect(plot):
    x, ground = plot[0] * TILE + 8, plot[1] * TILE
    return x - 11, ground - 20, x + 11, ground


def Touches(body, rect):
    return (body.x + HALF_WIDTH > rect[0] and body.x - HALF_WIDTH < rect[2]
            and body.y > rect[1] and body.y - HEIGHT < rect[3])


def NightGrowth(plot, deathPosition, radius=COMPOST_RADIUS):
    """Stages gained overnight: one for the night, and one more if the farmer died close by."""
    return 2 if Composts(plot, deathPosition, radius) else 1


def Composts(plot, deathPosition, radius=COMPOST_RADIUS):
    if deathPosition is None:
        return False
    x, y = plot[0] * TILE + 8, plot[1] * TILE - 4
    return (x - deathPosition[0]) ** 2 + (y - (deathPosition[1] - HEIGHT / 2)) ** 2 <= radius * radius
