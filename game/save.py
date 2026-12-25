"""Progress and settings, kept in config/deckhand.json. A missing or damaged file just means starting fresh."""
import copy
import json
import os

PATH = "config/deckhand.json"

DEFAULTS = {
    "music": 7, "sound": 8, "shake": True,
    "runs": 0, "wins": 0, "tide": 0, "bestChain": 0, "fastest": 0,
    "best": {}, "captains": ["skip"], "seen": [], "hints": [],
}


class Save:
    data = copy.deepcopy(DEFAULTS)

    @staticmethod
    def Load():
        Save.data = copy.deepcopy(DEFAULTS)
        try:
            with open(PATH, encoding="utf8") as f:
                loaded = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(loaded, dict):
            return
        for key, default in DEFAULTS.items():
            value = loaded.get(key)
            if type(value) is not type(default):
                continue
            if isinstance(value, list):
                value = [v for v in value if isinstance(v, str)]
            elif isinstance(value, dict):
                value = {k: v for k, v in value.items() if type(v) is int}
            elif type(value) is int:
                value = max(0, value)
            Save.data[key] = value
        Save.data["music"], Save.data["sound"] = min(10, Save.data["music"]), min(10, Save.data["sound"])
        Save.data["tide"] = min(5, Save.data["tide"])
        if "skip" not in Save.data["captains"]:
            Save.data["captains"].append("skip")

    @staticmethod
    def Write():
        try:
            os.makedirs(os.path.dirname(PATH), exist_ok=True)
            with open(PATH + ".tmp", "w", encoding="utf8") as f:
                json.dump(Save.data, f, indent=1)
            os.replace(PATH + ".tmp", PATH)
        except OSError:
            pass    # A read-only folder shouldn't stop the game.

    @staticmethod
    def See(id):
        if id not in Save.data["seen"]:
            Save.data["seen"].append(id)

    @staticmethod
    def Hint(name):
        """True the first time it is asked about each hint."""
        if name in Save.data["hints"]:
            return False
        Save.data["hints"].append(name)
        return True


Save.Load()
