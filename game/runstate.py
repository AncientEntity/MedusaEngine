from game.constants import MAX_LIVES

HOUR_NAMES = ["9 PM", "10 PM", "11 PM", "MIDNIGHT", "1 AM", "2 AM", "3 AM", "4 AM", "5 AM"]


class RunState:
    """Everything about one attempt. Handed from the night to the morning after."""
    def __init__(self, endless=False):
        self.endless = endless
        self.hour = 1
        self.lives = MAX_LIVES
        self.score = 0
        self.notions = {"thread": 1} if endless else {}
        self.yarnTime = 0

        self.caught = 0
        self.bestLoop = 0
        self.savedNine = False
        self.won = False
        self.newBest = False
        self.unlockedLieIn = False
        self.quilt = None       # pygame.Surface, once it is over
        self.coverage = 0

    def Has(self, notion):
        return self.notions.get(notion, 0)

    @property
    def threadLength(self):
        return 195 * (1 + 0.33 * self.Has("thread")) * (1.8 if self.yarnTime > 0 else 1)

    @property
    def needleSpeed(self):
        return 122 * (1 + 0.15 * self.Has("wax"))

    @property
    def dashCooldown(self):
        return 0.65 if self.Has("dash") else 1.3

    @property
    def loopReach(self):
        return 2 + 9 * self.Has("tight")

    @property
    def nightmareSpeed(self):
        late = max(0, self.hour - 1) * (0.06 if self.endless else 0.02)
        return (1 + late) * (1 - 0.12 * self.Has("slow"))

    @property
    def maxBlankets(self):
        return 2 if self.Has("blanket") else 1

    @property
    def hourName(self):
        if self.endless:
            hour = (self.hour + 5) % 24
            return f"{(hour - 1) % 12 + 1} {'AM' if hour < 12 else 'PM'}"
        return HOUR_NAMES[self.hour - 1]
