"""What each monster is, and what it does on its turn. A turn passes each time the player flips.

An Act function gets the monster and the TurnSystem, which offers MoveTo, IsFree, Strike, Spawn and so on."""
import random

from game.flipcrawl.settings import ROWS, COLS

FLIGHT = {"bolt": 1, "orb": 2}      # Rows a turn


class Kind:
    def __init__(self, name, hp, every, score, gold, act, text, strike=1, radius=7.0, cost=1, sprite=None):
        self.name = name
        self.hp = hp
        self.every = every          # Acts once every this many turns
        self.score = score
        self.gold = gold
        self.act = act
        self.text = text
        self.strike = strike        # Hearts lost if it gets past the flippers
        self.radius = radius
        self.cost = cost            # Share of a wave's budget
        self.sprite = sprite


def _StepDown(monster, turns):
    """Down if possible, else diagonally, else sideways round an obstacle."""
    col, row = monster.col, monster.row
    if row + 1 >= ROWS:
        turns.Strike(monster)
        return True
    sides = [-1, 1]
    random.shuffle(sides)
    for dCol, dRow in ((0, 1), (sides[0], 1), (sides[1], 1), (sides[0], 0), (sides[1], 0)):
        if turns.IsFree(col + dCol, row + dRow):
            turns.MoveTo(monster, col + dCol, row + dRow)
            return True
    return False


def _Bat(monster, turns):
    if monster.row + 1 >= ROWS:
        turns.Strike(monster)
        return
    side = 2 if monster.turnsAlive % 2 else -2
    if not 0 <= monster.col + side < COLS:
        side = -side
    for dCol, dRow in ((side, 1), (side // 2, 1), (-side // 2, 1), (0, 1), (-side, 1), (side, 0)):
        if turns.IsFree(monster.col + dCol, monster.row + dRow):
            turns.MoveTo(monster, monster.col + dCol, monster.row + dRow)
            return


def _Archer(monster, turns):
    turns.Shoot(monster, "bolt", monster.col, monster.row + 1)


def _Projectile(monster, turns):
    """Flies straight down, passing over anything in the way."""
    row = monster.row + FLIGHT[monster.kindName]
    while row < ROWS and not turns.IsFree(monster.col, row):
        row += 1
    if row >= ROWS:
        turns.Strike(monster)
    else:
        turns.MoveTo(monster, monster.col, row)


def _Spider(monster, turns):
    if monster.turnsAlive % 4 == 3:
        turns.Web(monster)
    elif monster.turnsAlive % 2 == 0:
        _StepDown(monster, turns)


def _Shroom(monster, turns):
    if monster.hp < monster.maxHp:
        turns.Mend(monster, 1)
    if monster.turnsAlive % 2 == 0:
        _StepDown(monster, turns)


def _Ghost(monster, turns):
    monster.ethereal = not monster.ethereal
    _StepDown(monster, turns)


def _Necro(monster, turns):
    turns.Summon(monster, "skeleton")


def _Egg(monster, turns):
    if monster.turnsAlive >= 3:
        turns.Transform(monster, "spider")


KINDS = {
    "skeleton": Kind("Skeleton", 2, 1, 50, 2, _StepDown, "Steps down every turn."),
    "bat": Kind("Bat", 1, 1, 60, 2, _Bat, "Fragile. Zigzags down every turn."),
    "slime": Kind("Slime", 3, 2, 80, 2, _StepDown, "Slow. Splits in two when slain.", cost=2),
    "slimelet": Kind("Slimelet", 1, 2, 20, 1, _StepDown, "Half a slime.", radius=6.0),
    "archer": Kind("Archer", 2, 3, 90, 3, _Archer, "Stands still. Fires a bolt every 3 turns.", cost=2),
    "bolt": Kind("Bolt", 1, 1, 10, 0, _Projectile, "Flies down a row a turn. Any hit breaks it.", radius=5.0),
    "spider": Kind("Spider", 2, 1, 90, 3, _Spider, "Webs a flipper. The next press only cuts it free.", cost=2),
    "shielder": Kind("Shieldbearer", 2, 2, 110, 4, _StepDown,
                     "Blocks hits from below. Hit from above, or with charge.", cost=2),
    "shroom": Kind("Fungus", 4, 1, 110, 4, _Shroom, "Heals 1 every turn. Hit it hard.", cost=2),
    "ghost": Kind("Ghost", 2, 1, 120, 4, _Ghost, "Solid only every other turn.", cost=2),
    "necro": Kind("Cultist", 3, 3, 160, 6, _Necro, "Raises a skeleton every 3 turns.", cost=3),
    "brute": Kind("Brute", 6, 2, 180, 6, _StepDown, "Tough and slow. Strikes for 2 hearts.", strike=2, cost=3),
    "egg": Kind("Egg", 1, 1, 30, 1, _Egg, "Hatches a spider after 3 turns."),
    "orb": Kind("Hex Orb", 1, 1, 15, 0, _Projectile, "Flies 2 rows a turn. Smash it!", radius=5.0),
}


# ---------------------------------------------------------------- bosses
# Each boss repeats a list of moves, one a turn. The next one is shown to the player.
BOSS_MOVES = {
    "slide": "PACES",
    "summon": "CALLS GUARDS",
    "bolts": "FIRES BOLTS",
    "guard": "RAISES GUARD",
    "eggs": "LAYS EGGS",
    "web": "SPINS WEBS",
    "bats": "CALLS BATS",
    "blink": "BLINKS",
    "orbs": "HURLS ORBS",
    "ghosts": "CALLS GHOSTS",
    "tilt": "TILTS THE TABLE!",
    "rest": "GLOATS",
}


class Boss:
    def __init__(self, name, title, hp, moves, rage, score):
        self.name, self.title, self.hp, self.moves, self.rage, self.score = name, title, hp, moves, rage, score


BOSSES = {
    1: Boss("gaoler", "THE GAOLER", 20,
            ["slide", "summon", "slide", "bolts", "slide", "guard", "rest"],
            ["summon", "bolts", "slide", "guard", "bolts"], 1500),
    2: Boss("brood", "THE BROOD MOTHER", 34,
            ["slide", "eggs", "slide", "web", "bats", "slide", "rest"],
            ["eggs", "slide", "web", "bats", "slide"], 2500),
    3: Boss("wizard", "TILTAZAR, PINBALL WIZARD", 56,
            ["blink", "orbs", "tilt", "slide", "ghosts", "blink", "rest"],
            ["blink", "orbs", "tilt", "orbs", "ghosts", "slide"], 5000),
}
