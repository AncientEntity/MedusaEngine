"""Prices, upgrades and what happens on each night."""
from dataclasses import dataclass, field

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

VALUE = {c: 1 for c in "EATINORS"}
VALUE.update({c: 2 for c in "LDHCUMGPBFWY"})
VALUE.update({c: 3 for c in "KV"})
VALUE.update({c: 4 for c in "JXQZ"})

PACK = 3                                    # Sorts in one purchase
PACK_PRICE = {1: 3, 2: 4, 3: 5, 4: 6}       # By letter value

STARTING_STOCK = dict(E=9, A=7, T=7, I=6, N=6, O=6, R=6, S=6, L=5, D=4, H=4, C=3, U=4, M=3, G=3, P=3, B=3, F=3,
                      W=3, Y=2, K=2, V=2, J=1, X=1, Q=1, Z=1)
STARTING_MONEY = 15
MAX_CANDLES = 5
TRUE_WORDS_PER_CANDLE = 4
TAB_LIMIT = -30      # The rush caster can be put "on the tab", down to this much debt
RUSH_MULTIPLIER = 2
LATE_RENT_FLOAT = 15   # What the landlord leaves in the till, the one time he lets the rent slide
STREAK_STEP = 0.1    # Extra pay for each clean word in a row
STREAK_MAX = 5

LAYOUTS = {
    "QWERTY": ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"),
    "AZERTY": ("AZERTYUIOP", "QSDFGHJKLM", "WXCVBN"),
    "QWERTZ": ("QWERTZUIOP", "ASDFGHJKL", "YXCVBNM"),
    "DVORAK": ("PYFGCRL", "AOEUIDHTNS", "QJKXBMWVZ"),
    "A TO Z": ("ABCDEFGHIJ", "KLMNOPQRS", "TUVWXYZ"),
}


@dataclass(frozen=True)
class Upgrade:
    key: str
    name: str
    price: int
    text: str


UPGRADES = [
    Upgrade("cat", "Serif the Cat", 35, "Fetches back every sort you drop"),
    Upgrade("stool", "Third Stool", 45, "3 guests at once, 2 more a night"),
    Upgrade("tea", "Pot of Tea", 50, "A guest never leaves mid-word"),
    Upgrade("blanks", "Blank Sorts", 55, "3 a night stand in for any letter"),
    Upgrade("lamp", "Warm Lamp", 60, "All guests wait 30% longer"),
    Upgrade("caster", "Better Caster", 65, "Rush casts 5, at the normal price"),
    Upgrade("pairs", "Paired Type", 80, "Of a double letter, one is free"),
    Upgrade("gilt", "Gilt Ink", 110, "Every word pays 25% more"),
]


@dataclass(frozen=True)
class Night:
    title: str
    blurb: str           # Shown in the foundry and as the night opens
    guests: int
    tiers: tuple
    kinds: dict = field(default_factory=dict)   # How many of the guests must be of a kind
    rent: int = 0
    pace: float = 1.0    # Below 1, guests arrive faster and wait less
    priceMultiplier: dict = field(default_factory=dict)
    smudged: bool = False
    note: str = ""       # Nell's note, in the foundry


NIGHTS = [
    Night("Opening Night", "Read what they say. Type the word that fits.", 5, (1,), {"child": 1}, 20, 1.35),
    Night("In a Hurry", "Some guests are late for something. Serve them first.", 6, (1, 2), {"hasty": 2, "child": 1}, 50, 1.15,
          note="So you kept the lamps lit. Good.\n\nThe guests take their letters with them, so you must buy more. "
               "RED numbers are what tonight's bookings need. Walk-ins never book.\n\n- Nell"),
    Night("Things That Knock", "Rattling guests throw your type about. Calm them quickly.", 7, (1, 2), {"polter": 2, "noble": 1}, 90, 1.0,
          note="The loud ones knock a sort out of the case every few seconds. They only want to be heard. See to them "
               "first.\n\nI used to talk to the cat about it.\n\n- Nell"),
    Night("The E Strike", "The foundry men want more pay for the letter E.", 8, (1, 2, 3), {"polter": 1, "noble": 1, "hasty": 1}, 130, 0.92,
          {"E": 3},
          note="E costs three times as much today. A word that nearly fits still pays, and it may need fewer of them. "
               "The true word pays double, though.\n\n- Nell"),
    Night("Visiting Nobility", "Guests with crowns and tall hats pay double.", 8, (2, 3), {"noble": 4, "hasty": 1}, 175, 0.76,
          note="Titles! They pay twice and they wait, but they do love a long word.\n\nI printed for this whole town, you know. "
               "Everyone's last line but one.\n\n- Nell"),
    Night("The Ink Spill", "Some letters are blotted out. You know the words.", 9, (2, 3), {"polter": 2, "hasty": 2}, 215, 0.7,
          smudged=True,
          note="I knocked a bottle over the order book. That was me. I'm sorry. My hands go through things now.\n\n"
               "Read around the blots.\n\n- Nell"),
    Night("Last Orders", "Someone you know is at the back of the queue.", 7, (2, 3), {"noble": 1, "polter": 1, "hasty": 1}, 200, 0.7,
          note="I would like to book, please. After the others. It's a long line and it wants every letter there is, "
               "A to Z. The case is marked for it.\n\n- Nell"),
]


def GetNight(number, rng=None):
    """number starts at 1. Past the story, nights are made up from the ones before."""
    if number <= len(NIGHTS):
        return NIGHTS[number - 1]
    import random
    rng = rng or random.Random(number)
    base = NIGHTS[rng.randrange(1, 6)]
    extra = number - len(NIGHTS)
    return Night(base.title, base.blurb, min(9 + extra // 2, 14), (1, 2, 3), base.kinds, round(200 * 1.13 ** extra / 5) * 5,
                 max(0.35, 0.68 - extra * 0.03), base.priceMultiplier, base.smudged,
                 "The sign stays lit. The queue goes round the corner now.\n\nRent goes up every night. "
                 "See how long you can keep the candles burning.")
