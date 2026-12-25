"""Progress and settings, kept in config/ (which git ignores). A missing or damaged file just means a fresh start."""
import json
import os

PATH = "config/deadheat.json"


class Save:
    stars = {}        # case key -> stars earned, 0 to 3
    best = {}         # case key -> best lap margin in seconds
    nightBest = 0     # most cases closed in one Night Shift
    nightScore = 0
    music = 7         # 0 to 10
    sound = 8
    seenHelp = False
    _loaded = False

    @staticmethod
    def Load():
        if Save._loaded:
            return
        Save._loaded = True
        try:
            with open(PATH) as file:
                data = json.load(file)
            Save.stars = {str(k): max(0, min(3, int(v))) for k, v in dict(data.get("stars", {})).items()}
            Save.best = {str(k): float(v) for k, v in dict(data.get("best", {})).items()}
            Save.nightBest = max(0, int(data.get("nightBest", 0)))
            Save.nightScore = max(0, int(data.get("nightScore", 0)))
            Save.music = max(0, min(10, int(data.get("music", 7))))
            Save.sound = max(0, min(10, int(data.get("sound", 8))))
            Save.seenHelp = bool(data.get("seenHelp", False))
        except (OSError, ValueError, TypeError, AttributeError):
            Save.stars, Save.best, Save.nightBest, Save.nightScore, Save.music, Save.sound = {}, {}, 0, 0, 7, 8

    @staticmethod
    def Write():
        data = {k: getattr(Save, k) for k in ("stars", "best", "nightBest", "nightScore", "music", "sound", "seenHelp")}
        try:
            os.makedirs(os.path.dirname(PATH), exist_ok=True)
            with open(PATH + ".tmp", "w") as file:
                json.dump(data, file)
            os.replace(PATH + ".tmp", PATH)
        except OSError:
            pass  # Read-only folder: play on without saving.
