"""Settings, records and unlocks, kept in config/ (which git ignores). A missing or damaged file means a fresh start."""
import json
import os

from engine.logging import Log, LOG_WARNINGS

SAVE_FILE = "config/flipcrawl_save.json"

DEFAULTS = {
    "music": 7, "sfx": 8, "shake": True, "difficulty": "medium",
    "bestScore": 0, "bestRoom": 0, "wins": 0, "runs": 0, "bestTime": 0, "kills": 0,
    "unlocked": ["knight"], "maxCurse": 0,
    "hero": "knight", "curse": 0, "tutorialDone": False,
}


class SaveData:
    def __init__(self):
        self.values = dict(DEFAULTS, unlocked=["knight"])
        self.Load()

    def Load(self):
        try:
            with open(SAVE_FILE, encoding="utf-8") as file:
                loaded = json.load(file)
            for key, default in DEFAULTS.items():
                value = loaded.get(key)
                if type(value) is type(default) or (isinstance(value, float) and isinstance(default, int)
                                                    and not isinstance(default, bool)):
                    self.values[key] = value
        except FileNotFoundError:
            pass
        except Exception as error:   # Unreadable, not JSON, or not a dictionary
            Log(f"Save file ignored: {error}", LOG_WARNINGS)
        v = self.values
        v["music"], v["sfx"] = max(0, min(10, int(v["music"]))), max(0, min(10, int(v["sfx"])))
        if v["difficulty"] not in ("easy", "medium", "hard"):
            v["difficulty"] = DEFAULTS["difficulty"]
        v["unlocked"] = [name for name in v["unlocked"] if isinstance(name, str)]
        if "knight" not in v["unlocked"]:
            v["unlocked"].append("knight")
        if v["hero"] not in v["unlocked"]:
            v["hero"] = "knight"
        v["maxCurse"] = max(0, min(5, int(v["maxCurse"])))
        v["curse"] = max(0, min(v["maxCurse"], int(v["curse"])))

    def Save(self):
        try:
            os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
            with open(SAVE_FILE + ".tmp", "w", encoding="utf-8") as file:
                json.dump(self.values, file, indent=1)
            os.replace(SAVE_FILE + ".tmp", SAVE_FILE)
        except OSError as error:
            Log(f"Could not save: {error}", LOG_WARNINGS)

    def __getitem__(self, key):
        return self.values[key]

    def __setitem__(self, key, value):
        self.values[key] = value


save = SaveData()
