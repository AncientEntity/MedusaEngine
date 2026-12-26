import random

from game.leadthemhome.constants import STARTING_HOPE
from game.leadthemhome.story import NIGHTS, LONG_NIGHT

# id: (name, description)
UPGRADES = {
    "lens": ("Wide Lens", "Your pool of light is 25% wider."),
    "wick": ("Hot Wick", "The focused beam burns 45% faster."),
    "tank": ("Deep Tank", "Hold half again as much oil."),
    "oil": ("Whale Oil", "Oil recovers twice as fast."),
    "sail": ("Fair Wind", "Ships in your light sail 35% faster."),
    "hull": ("Iron Hulls", "Every ship survives its first rock."),
    "bell": ("Fog Bell", "SPACE: every ship turns for home, and the drowned freeze."),
    "flare": ("Flares", "RIGHT CLICK: drop a light that burns on its own."),
    "salt": ("Salt Ward", "The rock kills the first thing to reach it. Then it recharges."),
    "ember": ("Embers", "Monsters burst when they burn, and set fire to others."),
    "hope": ("Second Flame", "Hold 2 more hope, and recover 2."),
}


class Run:
    """One playthrough, carried from scene to scene."""
    def __init__(self, longNight=False):
        self.longNight = longNight
        self.night = 1
        self.maxHope = STARTING_HOPE
        self.hope = STARTING_HOPE
        self.score = 0
        self.souls = 0
        self.shipsHome = 0
        self.shipsLost = 0
        self.burned = 0
        self.bestConvoy = 1
        self.timeSurvived = 0
        self.upgrades = []
        self.homeTonight = 0  # Tonight's tally, for the page in between
        self.wrecksTonight = 0
        self.burnedTonight = 0
        self.won = False

    def Config(self):
        return LONG_NIGHT if self.longNight else NIGHTS[self.night]

    def Has(self, upgrade):
        return upgrade in self.upgrades

    def Offer(self, count=3):
        options = [upgrade for upgrade in UPGRADES if upgrade not in self.upgrades]
        return random.sample(options, min(count, len(options)))

    def Take(self, upgrade):
        self.upgrades.append(upgrade)
        if upgrade == "hope":
            self.maxHope += 2
            self.Heal(2)

    def Heal(self, amount):
        self.hope = min(self.maxHope, self.hope + amount)

    # What the upgrades add up to
    poolRadius = property(lambda self: 25 * (1.25 if self.Has("lens") else 1))
    burnPower = property(lambda self: 1.45 if self.Has("wick") else 1)
    maxOil = property(lambda self: 150 if self.Has("tank") else 100)
    oilRegen = property(lambda self: 9 if self.Has("oil") else 4.5)
    litSpeed = property(lambda self: 1.3 * (1.35 if self.Has("sail") else 1))


class RunHolder:
    """Scenes are created by the engine without arguments, so they find the current run here."""
    current = Run()


def StartRun(longNight=False):
    RunHolder.current = Run(longNight)
    return RunHolder.current


def CurrentRun() -> Run:
    return RunHolder.current
