"""The state of one playthrough. No drawing in here."""
import random
from collections import Counter

from game.data.guests import GUESTS, NELL_LINE
from game.data.shop import *


class Run:
    current = None      # The playthrough being played

    def __init__(self):
        self.night = 1
        self.money = STARTING_MONEY
        self.candles = MAX_CANDLES
        self.stock = {c: STARTING_STOCK.get(c, 0) for c in LETTERS}
        self.upgrades = []
        self.trueTotal = 0          # Counts towards relighting candles
        self.score = 0
        self.served = 0
        self.missed = 0
        self.letters = 0            # Correct letters typed
        self.typos = 0
        self.bestStreak = 0
        self.seen = []              # Guests who have already visited
        self.guests = []            # Tonight's queue, as indexes into GUESTS
        self.booked = 0             # How many of them are in the appointment book
        self.endless = False
        self.lateRent = False       # The landlord only lets it slide once
        self.version = 0            # Changes whenever something on screen might need redrawing
        self.streak = 0
        self.ResetNight()

    def ResetNight(self):
        self.earned = 0
        self.tips = 0
        self.spentRush = 0
        self.trueTonight = 0
        self.servedTonight = 0
        self.missedTonight = 0
        self.typosTonight = 0
        self.lettersTonight = 0
        self.hellbox = 0
        self.blanks = 3 if "blanks" in self.upgrades else 0

    def Has(self, upgrade):
        return upgrade in self.upgrades

    def NightInfo(self):
        return GetNight(self.night)

    def HasNell(self):
        return self.night == len(NIGHTS) and not self.endless

    # -------- Planning the night

    def BookGuests(self):
        """Pick tonight's queue. Avoids repeats until everybody has been in."""
        info = self.NightInfo()
        count = info.guests + (2 if self.Has("stool") else 0)
        self.guests = []

        def Pick(kind=None):
            for allowSeen in (False, True):
                options = [g for g in GUESTS if g.tier in info.tiers and g.id not in self.guests and
                           (allowSeen or g.id not in self.seen) and (kind is None or g.kind == kind) and
                           (kind is not None or g.kind in ("plain", "child"))]
                if options:
                    self.guests.append(random.choice(options).id)
                    return

        for kind, amount in info.kinds.items():
            for _ in range(amount):
                Pick(kind)
        while len(self.guests) < count:
            before = len(self.guests)
            Pick()
            if len(self.guests) == before:
                break
        random.shuffle(self.guests)
        if self.night == 1:     # Marge is the lesson, and Pip is an easy second
            self.guests = [0] + [g for g in self.guests if g != 0][:count - 1]
        self.booked = max(1, round(len(self.guests) * 0.6))

    def AddStoolGuests(self, added):
        """The stool brings walk-ins on the day it is bought."""
        if added:
            info = self.NightInfo()
            pool = [g.id for g in GUESTS if g.tier in info.tiers and g.kind in ("plain", "child") and g.id not in self.guests]
            pool.sort(key=lambda g: (g in self.seen, random.random()))
            self.guests += pool[:2]
        else:
            self.guests = self.guests[:-2]

    def BookedLetters(self):
        need = Counter()
        for guestId in self.guests[:self.booked]:
            need.update(GUESTS[guestId].true)
        if self.HasNell():
            need.update("".join(NELL_LINE))
        return need

    # -------- Money

    def PackPrice(self, letter):
        return PACK_PRICE[VALUE[letter]] * self.NightInfo().priceMultiplier.get(letter, 1)

    def RushAmount(self):
        return 5 if self.Has("caster") else PACK

    def RushPrice(self, letter):
        return self.PackPrice(letter) * (1 if self.Has("caster") else RUSH_MULTIPLIER)

    def WordPrice(self, word, kind="plain"):
        price = 2 + sum(VALUE[c] for c in word)
        if kind == "noble":
            price *= 2
        if self.Has("gilt"):
            price *= 1.25
        return round(price)

    def StreakBonus(self):
        return min(self.streak, STREAK_MAX) * STREAK_STEP

    # -------- Stock

    def Take(self, letter):
        """Returns 'sort', 'blank' or None if there is nothing to set."""
        self.version += 1
        if self.stock[letter] > 0:
            self.stock[letter] -= 1
            return "sort"
        if self.blanks > 0:
            self.blanks -= 1
            return "blank"
        return None

    def Give(self, letter, source="sort"):
        self.version += 1
        if source == "blank":
            self.blanks += 1
        elif source == "sort":
            self.stock[letter] += 1

    def Missing(self, letters):
        """Which positions of the letters can't be set from the case (ignoring blanks)."""
        left = dict(self.stock)
        missing = set()
        for i, letter in enumerate(letters):
            if self.Has("pairs") and i > 0 and letters[i - 1] == letter and (i < 2 or letters[i - 2] != letter):
                continue
            if left[letter] > 0:
                left[letter] -= 1
            else:
                missing.add(i)
        return missing

    # -------- Saving

    def ToDict(self):
        return dict(self.__dict__)

    @staticmethod
    def FromDict(data):
        run = Run()
        run.__dict__.update({k: v for k, v in data.items() if k in run.__dict__})
        return run
