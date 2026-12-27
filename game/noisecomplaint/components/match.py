from engine.ecs import Component

HIGH, LOW, GRAB = "high", "low", "grab"
KINDS = {"H": (HIGH, False), "L": (LOW, False), "G": (GRAB, False), "h": (HIGH, True), "l": (LOW, True)}


class Attack:
    """One mark on the staff: lands on a fixed eighth note, whatever else happens."""
    def __init__(self, tick, letter, windup=2):
        self.tick = tick
        self.kind, self.thrown = KINDS[letter]
        self.windup = windup            # Eighths of warning
        self.sounded = False
        self.result = None              # parry, dodge, block, miss, counter, hit, cancelled
        self.phrase = None


class Opening:
    def __init__(self, start, end, dizzy=False):
        self.start, self.end, self.dizzy = start, end, dizzy
        self.phrase = None
        self.checked = False
        self.ghosts = []                # [(tick, "P" or "K")] a riff to sight-read


class Phrase:
    def __init__(self):
        self.attacks = []

    @property
    def flawless(self):
        return bool(self.attacks) and all(a.result in ("parry", "dodge", "counter", "miss") for a in self.attacks)


class Super:
    """Shave and a haircut, two bits."""
    NOTES = (0, 2, 3, 4, 6, 10, 12)
    WORDS = ("SHAVE", "AND", "A", "HAIR", "CUT", "TWO", "BITS!")

    def __init__(self, start, end):
        self.start, self.end = start, end
        self.hits = [None] * len(self.NOTES)
        self.finished = False


class Stats:
    def __init__(self):
        self.presses = self.onBeat = self.perfect = 0
        self.faced = self.answered = self.parries = self.dodges = self.counters = self.taken = 0
        self.riffs = self.bestFlow = self.score = 0
        self.hpLeft = 0.0

    @property
    def accuracy(self):
        return self.onBeat / self.presses if self.presses else 0.0

    @property
    def defence(self):
        return self.answered / self.faced if self.faced else 1.0

    def Grade(self):
        total = self.accuracy * 0.4 + self.defence * 0.35 + min(1, self.hpLeft / 0.7) * 0.15 + min(1, self.riffs / 6) * 0.1
        for grade, need in (("S", 0.91), ("A", 0.8), ("B", 0.68), ("C", 0.52)):
            if total >= need:
                return grade
        return "D"


class MatchComponent(Component):
    def __init__(self, opponent, riffs):
        super().__init__()
        self.opponent = opponent
        self.riffs = riffs
        self.round = 0
        self.wins = [0, 0]                  # Player, opponent
        self.phase = "intro"                # intro, count, fight, ko, over
        self.fightTick = 0                  # When the current round's count-in ends
        self.phaseTick = 0
        self.overTime = 0.0
        self.paused = False
        self.scripted = False               # The lesson plans the attacks itself

        self.attacks = []
        self.openings = []
        self.plannedTo = 0
        self.super = None

        self.flow = 0
        self.nerve = 0.0                    # 0-100, spends itself on the super
        self.stats = Stats()

    @property
    def fighting(self):
        return self.phase == "fight" and not self.paused

    @property
    def multiplier(self):
        return 1 + min(self.flow, 20) * 0.05

    def OpeningAt(self, tick):
        return next((o for o in self.openings if o.start - 0.4 <= tick < o.end - 0.4), None)

    def ClearFrom(self, tick):
        """Forget everything planned from this tick on."""
        for attack in self.attacks:
            if attack.tick >= tick and attack.result is None:
                attack.result = "cancelled"
        self.openings = [o for o in self.openings if o.start < tick]
        for opening in self.openings:
            opening.end = min(opening.end, tick)
