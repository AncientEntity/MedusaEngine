"""Settings, records and the run in progress. Lives in config/, which is not committed."""
import json
from pathlib import Path

from engine.logging import Log, LOG_WARNINGS

SAVE_FILE = "config/outofsorts.json"

DEFAULTS = {
    "music": 6, "sfx": 8,           # 0 to 10
    "patience": "Follows my pace",
    "layout": "QWERTY",
    "shake": True,
    "fullscreen": False,
    "secondsPerLetter": 0.45,       # Learned from how the player types
    "secondsToRead": 5.0,           # Learned from how long they take to choose a word
    "bestScore": 0, "bestNight": 0, "won": False,
    "run": None,                    # Run.ToDict() as it was when the current night began
}

PATIENCE = {"Follows my pace": 1.0, "Brisk": 0.7, "Relaxed": 1.7, "They never leave": None}


class Save:
    data = dict(DEFAULTS)

    @staticmethod
    def Load():
        try:
            loaded = json.loads(Path(SAVE_FILE).read_text())
            Save.data = {k: loaded.get(k, v) for k, v in DEFAULTS.items()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as error:
            Log(f"Could not read {SAVE_FILE}, using defaults: {error}", LOG_WARNINGS)
        if Save.data["patience"] not in PATIENCE:
            Save.data["patience"] = DEFAULTS["patience"]

    @staticmethod
    def Store():
        try:
            Path(SAVE_FILE).parent.mkdir(exist_ok=True, parents=True)
            Path(SAVE_FILE).write_text(json.dumps(Save.data))
        except OSError as error:
            Log(f"Could not write {SAVE_FILE}: {error}", LOG_WARNINGS)

    @staticmethod
    def Get(key):
        return Save.data[key]

    @staticmethod
    def Set(key, value):
        Save.data[key] = value
