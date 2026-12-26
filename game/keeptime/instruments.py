"""The towers. Each fires once every time the playhead crosses its column."""
from game.keeptime.constants import ROWS


class Instrument:
    def __init__(self, name, cost, damage, reach, color, blurb, hold=0):
        self.name = name
        self.cost = cost
        self.damage = damage
        self.reach = reach  # In cells
        self.color = color
        self.blurb = blurb
        self.hold = hold    # Steps that a hit rest is held in place for


INSTRUMENTS = {
    "harp": Instrument("Harp", 40, 10, 2.7, (62, 124, 214), ("Plucks the rest", "nearest your keep")),
    "drum": Instrument("Drum", 60, 7, 1.75, (220, 70, 66), ("Hits every rest", "close around it")),
    "bell": Instrument("Bell", 55, 3, 2.1, (238, 178, 48), ("Holds rests still", "for a moment"), hold=6),
    "horn": Instrument("Horn", 90, 13, 16, (58, 160, 98), ("Blasts all rests", "along its line")),
    "fork": Instrument("Fork", 110, 0, 2.4, (150, 88, 200), ("Echoes the notes", "one step before it")),
}

ORDER = ["harp", "drum", "bell", "horn", "fork"]
MAX_LEVEL = 3
LEVEL_DAMAGE = (1.0, 1.9, 3.3)
LEVEL_REACH = (1.0, 1.1, 1.2)
LEVEL_NAMES = ("mf", "f", "ff")
ECHO_POWER = (0.8, 1.1, 1.5)
MAX_ECHOES = 3

CHORD_BONUS = 0.2       # For each other note in the same column
RUN_BONUS = 0.05        # For each column in a row that has had a note in it
MAX_RUN = 10


def UpgradeCost(kind, level):
    return int(INSTRUMENTS[kind].cost * (1.0, 1.7)[level - 1])


def TotalCost(kind, level):
    return INSTRUMENTS[kind].cost + sum(UpgradeCost(kind, i) for i in range(1, level))


def Pitch(row):
    """0 is the lowest note on the staff, 1 is the highest."""
    return 1 - row / (ROWS - 1)


def Damage(kind, level, row):
    """Low notes hit harder..."""
    return INSTRUMENTS[kind].damage * LEVEL_DAMAGE[level - 1] * (1.25 - 0.4 * Pitch(row))


def Reach(kind, level, row):
    """...and high notes carry further."""
    if kind == "horn":
        return INSTRUMENTS[kind].reach
    return INSTRUMENTS[kind].reach * LEVEL_REACH[level - 1] * (0.88 + 0.3 * Pitch(row))
