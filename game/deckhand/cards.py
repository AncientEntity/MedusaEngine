"""Every fish in the game. A fish is a card: it swims in the water under your boat until you hook it."""

# Effects are (kind, amount) or (kind, amount, times), resolved in order:
#   dmg   damage to the monster              block  shield for your hull until next turn
#   venom damage each monster turn, fading   weak   monster hits 25% softer, turns
#   expose monster takes 50% more, turns     cast   extra casts next turn
#   energy muscle right now                  heal   repairs hull
#   school damage per other fish of its kind thrown this turn
#   bellydmg damage per fish in its belly    fed    damage if anything is in its belly
#   strip  breaks the monster's shell        repeat throws the last fish's effects again
#   snack  extra damage for whatever ate it


class Species:
    def __init__(self, name, size, cost, kind, effects, better, text, rare=0, band=None, speed=16, **flags):
        self.name, self.size, self.cost, self.kind = name, size, cost, kind
        self.effects, self.better = effects, better
        self.text = text                # With {0}, {1}... filled from the effect amounts
        self.rare = rare                # 0 common, 1 uncommon, 2 rare. None is never offered.
        self.band = band or {0: (222, 236), 1: (116, 158), 2: (136, 194), 3: (164, 222), 4: (186, 224)}[size]
        self.speed = speed
        self.betterCost = flags.get("betterCost", cost)
        self.junk = flags.get("junk", False)
        self.eatsJunk = flags.get("eatsJunk", False)
        self.greedy = flags.get("greedy", False)
        self.once = flags.get("once", False)
        self.lure = flags.get("lure", False)
        self.dart = flags.get("dart", False)
        self.pack = flags.get("pack", 1)      # How many you get when you pick it


BOTTOM = (224, 236)

SPECIES = {
    # Size 1. Free, weak, and exactly what bigger fish want to eat.
    "sprat": Species("Sprat", 1, 0, "hit", [("dmg", 4)], [("dmg", 6)], "{dmg}{0}", None),
    "guppy": Species("Guppy", 1, 0, "guard", [("block", 4)], [("block", 6)], "{block}{0}", None),
    "shrimp": Species("Shrimp", 1, 0, "hit", [("dmg", 1), ("snack", 7)], [("dmg", 2), ("snack", 11)], "{dmg}{0}. If eaten, its eater hits for +{1}.", 0, speed=11),
    "goby": Species("Goby", 1, 0, "trick", [("energy", 1)], [("energy", 1), ("dmg", 5)], "+{0}{energy}", 1),
    "anchovy": Species("Anchovy", 1, 0, "hit", [("dmg", 2), ("school", 2)], [("dmg", 3), ("school", 3)], "{dmg}{0}, +{1} for each other anchovy thrown this turn.", 0, speed=20, pack=2),
    "urchin": Species("Urchin", 1, 0, "venom", [("venom", 3)], [("venom", 5)], "{venom}{0}", 0, band=BOTTOM, speed=3),
    "seahorse": Species("Seahorse", 1, 0, "trick", [("heal", 5)], [("heal", 8)], "{heal}{0}. Swims off for the rest of the fight.", 1, speed=6, once=True),
    # Size 2. The workhorses.
    "mackerel": Species("Mackerel", 2, 1, "hit", [("dmg", 9)], [("dmg", 13)], "{dmg}{0}", 0, speed=21),
    "flounder": Species("Flounder", 2, 1, "guard", [("block", 9)], [("block", 13)], "{block}{0}", 0, band=(208, 234), speed=9),
    "puffer": Species("Puffer", 2, 1, "guard", [("block", 6), ("venom", 3)], [("block", 8), ("venom", 5)], "{block}{0} {venom}{1}", 0, speed=8),
    "squid": Species("Squidlet", 2, 1, "trick", [("block", 5), ("weak", 2)], [("block", 8), ("weak", 3)], "{block}{0} {weak}{1}", 0, speed=17, dart=True),
    "flying": Species("Flying Fish", 2, 1, "hit", [("dmg", 6), ("cast", 1)], [("dmg", 9), ("cast", 1)], "{dmg}{0}, +{1}{cast} next turn", 1, band=(110, 128), speed=34, dart=True),
    "eel": Species("Electric Eel", 2, 1, "hit", [("dmg", 4, 3)], [("dmg", 4, 4)], "{dmg}{0}, {t} times", 1, speed=18),
    "catfish": Species("Catfish", 2, 1, "hit", [("dmg", 6), ("bellydmg", 5)], [("dmg", 8), ("bellydmg", 8)], "{dmg}{0}, +{1} per fish in belly. Eats junk too.", 0, band=(206, 234), speed=12, eatsJunk=True),
    "koi": Species("Golden Koi", 2, 0, "trick", [("energy", 2)], [("energy", 3)], "+{0}{energy}", 2, speed=30, dart=True),
    # Size 3. Wary of a bare hook. Bring bait.
    "barracuda": Species("Barracuda", 3, 1, "hit", [("dmg", 9), ("fed", 9)], [("dmg", 12), ("fed", 12)], "{dmg}{0}, +{1} if its belly isn't empty.", 0, speed=27),
    "tuna": Species("Tuna", 3, 2, "hit", [("dmg", 18)], [("dmg", 25)], "{dmg}{0}", 0, speed=24),
    "turtle": Species("Old Turtle", 3, 2, "guard", [("block", 18)], [("block", 25)], "{block}{0}", 0, speed=8),
    "octopus": Species("Octopus", 3, 2, "trick", [("dmg", 6), ("repeat", 1)], [("dmg", 9), ("repeat", 1)], "{dmg}{0}, then repeats the last fish thrown before it.", 1, betterCost=1, speed=12),
    "ray": Species("Stingray", 3, 2, "venom", [("venom", 8)], [("venom", 12)], "{venom}{0}", 0, band=(204, 232), speed=13),
    "angler": Species("Anglerfish", 3, 1, "hit", [("dmg", 10)], [("dmg", 15)], "{dmg}{0}. Small fish swim to its light.", 1, speed=8, lure=True),
    "swordfish": Species("Swordfish", 3, 2, "hit", [("strip", 1), ("dmg", 13), ("expose", 2)], [("strip", 1), ("dmg", 18), ("expose", 3)], "Breaks shell. {dmg}{1} {expose}{2}", 1, speed=36),
    # Size 4. Won't touch a bare hook at all.
    "shark": Species("Shark", 4, 3, "hit", [("dmg", 32)], [("dmg", 44)], "{dmg}{0}", 1, speed=22),
    "whale": Species("Baby Whale", 4, 3, "guard", [("block", 16), ("bellydmg", 8)], [("block", 22), ("bellydmg", 11)], "{block}{0} and {dmg}{1} per fish in belly. Swallows ALL it touches.", 2, speed=10, greedy=True),
    "sunfish": Species("Sunfish", 4, 2, "guard", [("block", 14), ("heal", 5)], [("block", 19), ("heal", 8)], "{block}{0} {heal}{1}", 1, speed=6),
    # Never offered.
    "boot": Species("Old Boot", 0, 1, "junk", [("bin", 1)], [("bin", 1)], "Junk. Throw it to be rid of it for this fight.", None, band=(214, 236), speed=2, junk=True),
    "hunter": Species("Hunter", 3, 0, "hit", [("dmg", 15)], [("dmg", 15)], "{dmg}{0}", None, speed=32),
}

KIND_COLORS = {     # fill, light
    "hit": ((148, 48, 68), (217, 72, 74)),
    "guard": ((29, 74, 107), (31, 122, 140)),
    "venom": ((52, 92, 70), (95, 168, 79)),
    "trick": ((107, 58, 110), (155, 95, 168)),
    "junk": ((74, 42, 53), (122, 74, 58)),
}
SIZE_NAMES = {0: "junk", 1: "small", 2: "medium", 3: "big", 4: "huge"}


class Card:
    def __init__(self, id, up=False):
        self.id = id
        self.up = up
        self.rest = 0           # Turns left to sit out on the seabed
        self.gone = False       # Out for the rest of this fight
        self.temporary = False  # Put in the water by a monster
        self.belly = []         # Cards swallowed on this cast, first eaten first

    @property
    def species(self):
        return SPECIES[self.id]

    @property
    def name(self):
        return self.species.name + ("+" if self.up else "")

    @property
    def size(self):
        return self.species.size

    @property
    def cost(self):
        return self.species.betterCost if self.up else self.species.cost

    @property
    def effects(self):
        return self.species.better if self.up else self.species.effects

    def Text(self):
        text = self.species.text
        for i, effect in enumerate(self.effects):
            text = text.replace("{%d}" % i, str(effect[1]))
            if len(effect) > 2:
                text = text.replace("{t}", str(effect[2]))
        if self.up and self.id == "goby":
            text += " {dmg}5"
        return text

    def CanEat(self, other):
        if other.species.junk:
            return self.species.eatsJunk or self.species.greedy
        return self.size > other.size

    def Face(self):
        """The short effect line for the card's front: icon and number pairs."""
        out = []
        for e in self.effects:
            kind = e[0]
            if kind in ("dmg", "block", "venom", "weak", "expose", "cast", "energy", "heal"):
                out.append("{%s}%s%s" % (kind, e[1], f"×{e[2]}" if len(e) > 2 else ""))
            elif kind in ("school", "bellydmg", "fed"):
                out.append("{#y}+%d{#}" % e[1])
            elif kind == "snack":
                out.append("{belly}+%d" % e[1])
            elif kind == "repeat":
                out.append("{#v}×2{#}")
            elif kind == "bin":
                out.append("{junk}")
        return out
