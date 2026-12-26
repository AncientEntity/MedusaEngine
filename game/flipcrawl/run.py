"""The state of one climb: health, gold, relics and score. Lives as long as its DungeonScene."""
from game.flipcrawl import difficulty
from game.flipcrawl.relics import RELICS, HEROES
from game.flipcrawl.rooms import Room
from game.flipcrawl.savedata import save


class Run:
    def __init__(self, hero, curse):
        info = HEROES[hero]
        self.hero = hero
        self.curse = curse
        self._bonusHearts = difficulty.Current().hearts
        self.maxHearts = info["hearts"] - (1 if curse >= 3 else 0) + self._bonusHearts
        self.hearts = self.maxHearts
        self.power = info["power"]
        self.ballRadius = info["radius"]
        self.relics = []
        self.gold = 0
        self.score = 0
        self.kills = 0
        self.turns = 0
        self.time = 0.0
        self.bestCombo = 0
        self.nudges = 3
        self.room = Room(1, 0, "relic")
        self.phoenixUsed = False
        self.killedBy = ""
        self.newRelic = None
        if info["relic"]:
            self.AddRelic(info["relic"])
        self.newRelic = None

    def Has(self, relic):
        return relic in self.relics

    def AddRelic(self, relic):
        self.relics.append(relic)
        self.newRelic = relic
        if relic == "whetstone":
            self.power += 1
        elif relic == "iron":
            self.maxHearts += 1
            self.Heal(2)

    def Heal(self, amount):
        before = self.hearts
        self.hearts = min(self.maxHearts, self.hearts + amount)
        return self.hearts - before

    def ApplyDifficulty(self):
        """After a change mid-run. Added hearts start empty, so switching back and forth can't heal."""
        bonus = difficulty.Current().hearts
        self.maxHearts += bonus - self._bonusHearts
        self._bonusHearts = bonus
        self.hearts = min(self.hearts, self.maxHearts)

    def MaxCharge(self):
        return 6 if self.Has("overload") else 3

    def MaxNudges(self):
        return 5 if self.Has("boots") else 3

    def Unowned(self):
        return [relic for relic in RELICS if relic not in self.relics]

    def Record(self, won):
        """Saves records and unlocks. Returns what is new, as text."""
        news = []
        save["runs"] += 1
        save["kills"] += self.kills
        if self.score > save["bestScore"]:
            save["bestScore"] = self.score
            news.append("NEW BEST SCORE!")
        save["bestRoom"] = max(save["bestRoom"], self.room.Number())
        if won:
            save["wins"] += 1
            if save["bestTime"] == 0 or self.time < save["bestTime"]:
                save["bestTime"] = int(self.time)
                news.append("NEW BEST TIME!")
            if self.curse == save["maxCurse"] and self.curse < 5:
                save["maxCurse"] = self.curse + 1
                news.append(f"CURSE {self.curse + 1} UNLOCKED")
        save.Save()
        return news

    def Unlock(self, hero):
        if hero in save["unlocked"]:
            return False
        save["unlocked"].append(hero)
        save.Save()
        return True
