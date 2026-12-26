"""Room layouts, waves of monsters, and which doors a cleared room offers."""
import random

from game.flipcrawl.monsters import KINDS

ACT_NAMES = {1: "The Oubliette", 2: "The Rootworks", 3: "The Observatory"}
ROOMS_PER_ACT = 5

# B bumper, o pillar, K keg, C chest, \ / deflectors. Rows 2 to 9 of the grid. Pillars keep a two cell gap from walls
# and each other, so the ball can't lodge between them.
LAYOUTS = [
    ["", "...B.....B...", "", "......B......", "", "..o.......o..", "", ""],
    ["......C......", "", "..B...o...B..", "", "", ".....B.B.....", "", ""],
    ["", "..B.......B..", "", "....K...K....", "", "......B......", "", ""],
    ["", ".....B.B.....", "", "..o.......o..", "", "...K..C..K...", "", ""],
    ["...o.....o...", "", "......B......", "", "..B.......B..", "", "......o......", ""],
    ["", "......B......", "...B.....B...", "", "", "..K...o...K..", "", ""],
    ["..B..........", "", ".....B.......", "", "........B....", "", "..o........C.", ""],
    ["", "..o...B...o..", "", "", "....B...B....", "", "..K.......K..", ""],
    ["......o......", "", "...B.....B...", "......K......", "", "...o.....o...", "", ""],
    ["", ".B...B.......", "", "", ".......B...B.", "", "..C...K...o..", ""],
]
FIRST_LAYOUT = ["", "", "...B.....B...", "", "......B......", "", "", ""]
BOSS_LAYOUTS = {
    1: ["", "", "", "..B.......B..", "", "", "..o.......o..", ""],
    2: ["", "", "", "...B.....B...", "", "..o.......o..", "", ""],
    3: ["", "", "", "..B.......B..", "", "......B......", "", ""],
}

POOLS = {
    (1, 0): ["skeleton"],
    (1, 1): ["skeleton", "skeleton", "bat", "slime"],
    (1, 2): ["skeleton", "bat", "slime", "archer"],
    (1, 3): ["skeleton", "bat", "slime", "archer", "archer"],
    (2, 0): ["skeleton", "bat", "spider", "slime"],
    (2, 1): ["spider", "shroom", "bat", "archer"],
    (2, 2): ["shielder", "spider", "shroom", "bat", "slime"],
    (2, 3): ["shielder", "spider", "shroom", "archer", "slime"],
    (3, 0): ["ghost", "bat", "shielder", "archer"],
    (3, 1): ["ghost", "necro", "skeleton", "shielder"],
    (3, 2): ["brute", "ghost", "necro", "bat", "archer"],
    (3, 3): ["brute", "ghost", "necro", "shielder", "spider"],
}
BUDGETS = {
    (1, 0): [3, 4], (1, 1): [4, 5], (1, 2): [5, 6], (1, 3): [6, 6],
    (2, 0): [6, 7], (2, 1): [7, 7], (2, 2): [7, 8], (2, 3): [8, 8],
    (3, 0): [9, 10], (3, 1): [10, 10], (3, 2): [10, 11], (3, 3): [11, 11],
}

# Room kind: (label over the door, icon, description)
DOORS = {
    "fight": ("FIGHT", "berserk"),
    "gold": ("GOLD", "gold"),
    "relic": ("RELIC", "relic"),
    "heal": ("HEAL", "potion"),
    "elite": ("ELITE", "elite"),
    "shop": ("SHOP", "shop"),
    "rest": ("REST", "rest"),
    "boss": ("BOSS", "boss"),
    "up": ("CLIMB", "up"),
}
FIGHTS = ("fight", "gold", "relic", "heal", "elite")


class Room:
    def __init__(self, act=1, step=0, kind="fight"):
        self.act, self.step, self.kind = act, step, kind

    def Number(self):
        return (self.act - 1) * ROOMS_PER_ACT + self.step + 1

    def IsFight(self):
        return self.kind in FIGHTS

    def Next(self):
        """The three doorways, left to right. None is a blank wall."""
        if self.kind == "boss":
            return [None, Room(self.act + 1, 0, "relic"), None] if self.act < 3 else [None, None, None]
        if self.step == 3:
            return [None, Room(self.act, 4, "boss"), None]
        if self.step == 2:
            return [Room(self.act, 3, "shop"), Room(self.act, 3, "elite"), Room(self.act, 3, "rest")]
        kinds = random.sample(["gold", "heal"] + (["elite"] if self.act > 1 or self.step > 0 else []), 2)
        kinds.append("relic")
        random.shuffle(kinds)
        return [Room(self.act, self.step + 1, kind) for kind in kinds]

    def Layout(self):
        if self.kind == "boss":
            return BOSS_LAYOUTS[self.act]
        if self.act == 1 and self.step == 0:
            return FIRST_LAYOUT
        if not self.IsFight():
            return ["", "", "", "", "", "", "", ""]
        layout = random.choice(LAYOUTS)
        if random.random() < 0.5:
            swap = {"/": "\\", "\\": "/"}
            layout = ["".join(swap.get(c, c) for c in row.ljust(13, ".")[::-1]) for row in layout]
        return layout

    def Waves(self, curse, size=1.0):
        """size scales how many monsters come."""
        if not self.IsFight():
            return []
        if self.act == 1 and self.step == 0:
            waves = [["skeleton"] * 3, ["skeleton", "bat", "skeleton", "bat"]]
            return [wave[:round(len(wave) * size)] for wave in waves]
        budgets = [b + (1 if curse >= 1 else 0) for b in BUDGETS[(self.act, self.step)]]
        if self.kind == "elite":
            budgets = [b + 1 + self.act for b in budgets]
        budgets = [round(b * size) for b in budgets]
        waves = []
        pool = POOLS[(self.act, self.step)]
        newest = pool[-1] if self.step else pool[2]
        for index, budget in enumerate(budgets):
            wave = []
            if index == 0 and KINDS[newest].cost <= budget:
                wave.append(newest)                     # Every room shows off something
                budget -= KINDS[newest].cost
            while budget > 0:
                kind = random.choice([k for k in pool if KINDS[k].cost <= budget] or ["skeleton"])
                if kind in ("necro", "archer") and wave.count(kind) >= 2:
                    kind = "skeleton"
                wave.append(kind)
                budget -= KINDS[kind].cost
            waves.append(wave)
        return waves
