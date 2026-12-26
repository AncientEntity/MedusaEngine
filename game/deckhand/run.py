"""One voyage: the captain, the deck, the hull and the running totals."""
import random

from game.deckhand.cards import SPECIES, Card
from game.deckhand.monsters import EARLY, FIGHTS, MONSTERS
from game.deckhand.save import Save
from game.deckhand.tackle import TACKLE


class Captain:
    def __init__(self, name, hull, deck, tackle, text, unlock):
        self.name, self.hull, self.deck, self.tackle, self.text, self.unlock = name, hull, deck, tackle, text, unlock


CAPTAINS = {
    "skip": Captain("Skip", 60, {"sprat": 4, "guppy": 4, "mackerel": 2, "flounder": 2, "tuna": 1}, [],
                    "A bit of everything. A good place to start.", None),
    "marge": Captain("Marge", 54, {"shrimp": 3, "sprat": 3, "guppy": 3, "flounder": 2, "eel": 1, "barracuda": 1}, ["baitbox"],
                     "Starts with a Bait Box. Feed the big ones.", "Defeat Gnash to unlock."),
    "bones": Captain("Bones", 50, {"boot": 3, "urchin": 2, "guppy": 3, "sprat": 1, "catfish": 2, "puffer": 2}, ["magnet"],
                     "Starts with a Magnet and three old boots.", "Defeat the Leviathan to unlock."),
}

TIDES = ["Calm seas.", "Monsters have 12% more health.", "...and hit for 1 more.", "...and you mend less at the dock.",
         "...and have another 12% more health.", "...and hit for 2 more. Good luck."]


class Run:
    current = None

    def __init__(self, captain="skip", tide=0, seed=None):
        self.random = random.Random(seed)
        self.captain, self.tide = captain, tide
        spec = CAPTAINS[captain]
        self.deck = [Card(id) for id, n in spec.deck.items() for _ in range(n)]
        self.maxHull = self.hull = spec.hull
        self.tackle = list(spec.tackle)
        self.fight = 0
        self.monsters = []
        for fight in FIGHTS:
            pool = [m for m in fight["pool"] if m not in self.monsters]
            self.monsters.append(self.random.choice(pool))
        # Totals for the results screen
        self.turns = self.casts = self.landed = self.damage = 0
        self.bestChain = self.bestTurn = 0
        self.bestChainNames = []
        self.time = 0.0
        self.won = False
        self.killer = None
        self.unlocked = []
        self.newBest = False
        self.finished = False
        for card in self.deck:
            Save.See(card.id)

    # ---- the current fight
    @property
    def fightInfo(self):
        return FIGHTS[min(self.fight, len(FIGHTS) - 1)]

    @property
    def monsterId(self):
        return self.monsters[min(self.fight, len(FIGHTS) - 1)]

    def MonsterHp(self):
        info = self.fightInfo
        hp = MONSTERS[self.monsterId].hp * info["hp"]
        if self.fight >= 5 and self.monsterId in EARLY:
            hp *= 2.05
        hp *= 1 + .12 * (self.tide >= 1) + .12 * (self.tide >= 4)
        return round(hp)

    def MonsterAtk(self):
        return self.fightInfo["atk"] + (2 if self.fight >= 5 and self.monsterId in EARLY else 0) + (self.tide >= 2) + 2 * (self.tide >= 5)

    def Has(self, tackle):
        return tackle in self.tackle

    # ---- rewards
    def OfferFish(self, count, rare):
        weights = {0: 10, 1: 5, 2: 1.5} if not rare else {0: 3, 1: 8, 2: 5}
        pool = {id: weights[s.rare] for id, s in SPECIES.items() if s.rare is not None}
        out = []
        while len(out) < count:
            # One of each three is always a predator, so chains stay possible.
            choices = {k: w for k, w in pool.items() if k not in out and (out or SPECIES[k].size >= 3)}
            pick = self.random.choices(list(choices), list(choices.values()))[0]
            out.append(pick)
        self.random.shuffle(out)
        upChance = .08 * self.fight if not rare else .3
        return [Card(id, self.random.random() < upChance) for id in out]

    def OfferTackle(self, count):
        pool = [t for t in TACKLE if t not in self.tackle and t != "magnet"]     # Only any use to Bones, who starts with it
        return self.random.sample(pool, min(count, len(pool)))

    def GainTackle(self, id):
        self.tackle.append(id)
        if id == "planks":
            self.maxHull += 15
            self.hull += 15

    def MendAmount(self):
        return min(self.maxHull - self.hull, round(self.maxHull * (.25 if self.tide >= 3 else .35)))

    # ---- the end
    def Score(self):
        base = self.fight * 200 + self.bestChain * 40 + self.bestTurn * 2 + (500 + self.hull * 5 + max(0, 60 - self.turns) * 5 if self.won else 0)
        return int(base * (1 + .25 * self.tide))

    def Finish(self, won, killer=None):
        if self.finished:
            return
        self.finished, self.won, self.killer = True, won, killer
        data = Save.data
        data["runs"] += 1
        score = self.Score()
        self.newBest = score > data["best"].get(self.captain, 0)
        if self.newBest:
            data["best"][self.captain] = score
        data["bestChain"] = max(data["bestChain"], self.bestChain)
        if self.fight >= 4 or won:
            self._Unlock("marge")
        if won:
            data["wins"] += 1
            self._Unlock("bones")
            if self.tide == data["tide"] and data["tide"] < len(TIDES) - 1:
                data["tide"] += 1
                self.unlocked.append(f"Tide {data['tide']}")
            if not data["fastest"] or self.turns < data["fastest"]:
                data["fastest"] = self.turns
        Save.Write()

    def _Unlock(self, captain):
        if captain not in Save.data["captains"]:
            Save.data["captains"].append(captain)
            self.unlocked.append(f"Captain {CAPTAINS[captain].name}")
