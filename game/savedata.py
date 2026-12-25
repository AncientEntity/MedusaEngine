"""Progress and settings. Losing the file only loses progress, never the game."""
import json
import os

from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb

SAVE_PATH = "config/hushpuppies.json"   # config/ is gitignored
WEB_KEY = "hushpuppies_save"

COATS = [("Midnight", 0), ("Marmalade", 4), ("Silver", 8), ("Siamese", 13), ("Golden", 19)]  # name, paws needed


class SaveData:
    def __init__(self):
        self.paws = {}          # night index -> best paws (1-3)
        self.times = {}         # night index -> best time in seconds
        self.scores = {}        # night index -> best score
        self.unlocked = 1       # Nights open to play.
        self.endlessBest = 0
        self.endlessDishes = 0
        self.coat = 0
        self.musicVolume = 0.7
        self.soundVolume = 0.8
        self.Load()

    def TotalPaws(self):
        return sum(self.paws.values())

    def EndlessOpen(self):
        return self.unlocked >= 4

    def CoatOpen(self, index):
        return self.TotalPaws() >= COATS[index][1]

    def RecordNight(self, night, paws, time, score, nightCount):
        """Returns True if the score is a new best."""
        isBest = score > self.scores.get(night, 0)
        self.paws[night] = max(paws, self.paws.get(night, 0))
        self.times[night] = min(time, self.times.get(night, 9999))
        self.scores[night] = max(score, self.scores.get(night, 0))
        self.unlocked = max(self.unlocked, min(night + 2, nightCount))
        self.Save()
        return isBest

    def RecordEndless(self, score, dishes):
        isBest = score > self.endlessBest
        self.endlessBest = max(score, self.endlessBest)
        self.endlessDishes = max(dishes, self.endlessDishes)
        self.Save()
        return isBest

    def Load(self):
        try:
            if IsPlatformWeb():
                from platform import window
                text = window.localStorage.getItem(WEB_KEY)
                if text is None:
                    return
            elif not os.path.exists(SAVE_PATH):
                return
            else:
                with open(SAVE_PATH, "r", encoding="utf-8") as file:
                    text = file.read()
            data = json.loads(text)

            # Build everything before keeping any of it, so a bad file can't half load.
            def Table(name, convert, low, high):
                return {int(k): max(low, min(high, convert(v))) for k, v in data.get(name, {}).items() if 0 <= int(k) < 8}
            loaded = {
                "paws": Table("paws", int, 0, 3),
                "times": Table("times", float, 0, 9999),
                "scores": Table("scores", int, 0, 10 ** 7),
                "unlocked": max(1, min(8, int(data.get("unlocked", 1)))),
                "endlessBest": max(0, int(data.get("endlessBest", 0))),
                "endlessDishes": max(0, int(data.get("endlessDishes", 0))),
                "coat": max(0, min(len(COATS) - 1, int(data.get("coat", 0)))),
                "musicVolume": max(0.0, min(1.0, float(data.get("musicVolume", 0.7)))),
                "soundVolume": max(0.0, min(1.0, float(data.get("soundVolume", 0.8)))),
            }
            self.__dict__.update(loaded)
            if not self.CoatOpen(self.coat):
                self.coat = 0
        except Exception as error:
            Log(f"Couldn't read the save, starting fresh: {error}", LOG_WARNINGS)

    def Save(self):
        try:
            text = json.dumps(self.__dict__)
            if IsPlatformWeb():
                from platform import window
                window.localStorage.setItem(WEB_KEY, text)
                return
            os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
            with open(SAVE_PATH + ".tmp", "w", encoding="utf-8") as file:
                file.write(text)
            os.replace(SAVE_PATH + ".tmp", SAVE_PATH)
        except Exception as error:
            Log(f"Couldn't write the save: {error}", LOG_WARNINGS)


save = SaveData()
