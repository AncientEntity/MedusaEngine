"""Progress and settings, kept in config/ which git ignores. Anything unreadable falls back to a fresh start."""
import json
import os

from engine.logging import LOG_WARNINGS, Log
from game.tilldeath.logic.levels import LEVELS

SAVE_PATH = "config/tilldeath_save.json"

UPGRADES = {
    "calendar": dict(name="Longer Calendar", costs=(30, 60), text="One more day before the frost, in every field."),
    "marrow": dict(name="Rich Marrow", costs=(50,), text="Your remains compost crops from half as far again."),
    "thumb": dict(name="Green Phalanx", costs=(80,), text="Seeds sprout the moment you plant them."),
    "feather": dict(name="Feather Lining", costs=(90,), text="Hold jump while falling to glide."),
}
HATS = {
    "straw": dict(name="Straw Hat", cost=0, text="Standard issue. Slightly haunted."),
    "crown": dict(name="Funeral Flowers", cost=25, text="Somebody left them at your grave."),
    "top": dict(name="Undertaker's Topper", cost=35, text="Business on top. Also business below."),
    "pumpkin": dict(name="Gourd Helmet", cost=45, text="Smells like work."),
    "gold": dict(name="Harvest Crown", cost=0, stars=30, text="For a farmer with 30 stars."),
}


def _Blank():
    return {
        "fields": [dict(stars=[False, False, False], value=0, days=0, time=0.0) for _ in LEVELS],
        "spent": 0, "upgrades": {}, "hats": ["straw"], "hat": "straw", "finished": False, "deaths": 0, "crops": 0,
        "music": 7, "sound": 8, "shake": True,
    }


def _Number(value, low, high, default):
    return min(high, max(low, value)) if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value else default


class SaveData:
    def __init__(self):
        self.data = _Blank()

    def Load(self):
        self.data = _Blank()
        try:
            with open(SAVE_PATH, encoding="utf-8") as file:
                loaded = json.load(file)
            self._Merge(loaded)
        except FileNotFoundError:
            pass
        except Exception as error:   # A broken save must never stop the game from starting.
            Log(f"Save could not be read, starting fresh: {error}", LOG_WARNINGS)
            self.data = _Blank()

    def _Merge(self, loaded):
        data = self.data
        for mine, theirs in zip(data["fields"], loaded.get("fields", [])):
            stars = theirs.get("stars", [])
            mine["stars"] = [bool(s) for s in stars][:3] if len(stars) == 3 else mine["stars"]
            mine["value"] = int(_Number(theirs.get("value"), 0, 9999, 0))
            mine["days"] = int(_Number(theirs.get("days"), 0, 99, 0))
            mine["time"] = float(_Number(theirs.get("time"), 0, 99999, 0))
        for key, high in (("spent", 99999), ("deaths", 10 ** 9), ("crops", 10 ** 9), ("music", 10), ("sound", 10)):
            data[key] = int(_Number(loaded.get(key), 0, high, data[key]))
        for key, entry in UPGRADES.items():
            data["upgrades"][key] = int(_Number(loaded.get("upgrades", {}).get(key), 0, len(entry["costs"]), 0))
        data["hats"] = ["straw"] + [h for h in HATS if h != "straw" and h in loaded.get("hats", [])]
        data["hat"] = loaded.get("hat") if loaded.get("hat") in data["hats"] else "straw"
        data["finished"] = bool(loaded.get("finished"))
        data["shake"] = bool(loaded.get("shake", True))

    def Save(self):
        try:
            os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
            temporary = SAVE_PATH + ".tmp"
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=1)
            os.replace(temporary, SAVE_PATH)
        except OSError as error:
            Log(f"Could not save: {error}", LOG_WARNINGS)

    def Reset(self):
        kept = {key: self.data[key] for key in ("music", "sound", "shake")}
        self.data = _Blank()
        self.data.update(kept)
        self.Save()

    # Progress
    def Field(self, index):
        return self.data["fields"][index]

    def Unlocked(self, index):
        return index == 0 or self.Field(index - 1)["stars"][0]

    def NextField(self):
        """The first field still without a star, or the last one."""
        return next((i for i in range(len(LEVELS)) if not self.Field(i)["stars"][0]), len(LEVELS) - 1)

    def Stars(self):
        return sum(sum(field["stars"]) for field in self.data["fields"])

    def Coins(self):
        return max(0, sum(field["value"] for field in self.data["fields"]) - self.data["spent"])

    def RecordField(self, index, stars, value, days, time):
        """Returns how many coins this result added. Only beating your best harvest pays."""
        field = self.Field(index)
        gained = max(0, value - field["value"])
        field["value"] = max(field["value"], value)
        field["days"] = min(field["days"] or days, days)
        field["time"] = min(field["time"] or time, time)
        field["stars"] = [a or b for a, b in zip(field["stars"], stars)]
        self.Save()
        return gained

    # The stall
    def Upgrade(self, key):
        return self.data["upgrades"].get(key, 0)

    def UpgradeCost(self, key):
        costs = UPGRADES[key]["costs"]
        return costs[self.Upgrade(key)] if self.Upgrade(key) < len(costs) else None

    def BuyUpgrade(self, key):
        cost = self.UpgradeCost(key)
        if cost is None or cost > self.Coins():
            return False
        self.data["spent"] += cost
        self.data["upgrades"][key] = self.Upgrade(key) + 1
        self.Save()
        return True

    def ChooseHat(self, key):
        if key not in self.data["hats"]:
            hat = HATS[key]
            if hat["cost"] > self.Coins() or hat.get("stars", 0) > self.Stars():
                return False
            self.data["spent"] += hat["cost"]
            self.data["hats"].append(key)
        self.data["hat"] = key
        self.Save()
        return True


save = SaveData()
save.Load()
