"""Player settings and best results, saved in config/undermost.json."""
import json
from pathlib import Path

from engine.logging import Log, LOG_WARNINGS

SAVE_FILE = Path("config/undermost.json")


class Settings:
    values = {"music": 0.7, "sfx": 0.8, "shake": True, "fullscreen": False, "difficulty": 1}
    best = {"score": 0, "saved": 0, "time": 0, "wins": 0, "runs": 0}
    _loaded = False

    @staticmethod
    def Load():
        if Settings._loaded:
            return
        Settings._loaded = True
        try:
            data = json.loads(SAVE_FILE.read_text())
            for target, name in ((Settings.values, "settings"), (Settings.best, "best")):
                for key, value in data.get(name, {}).items():
                    if key in target and isinstance(value, (int, float)):
                        target[key] = value
            Settings.values["difficulty"] = min(2, max(0, int(Settings.values["difficulty"])))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as error:
            Log(f"Could not read {SAVE_FILE}: {error}", LOG_WARNINGS)

    @staticmethod
    def Save():
        try:
            SAVE_FILE.parent.mkdir(parents=True, exist_ok=True)
            SAVE_FILE.write_text(json.dumps({"settings": Settings.values, "best": Settings.best}))
        except OSError as error:
            Log(f"Could not write {SAVE_FILE}: {error}", LOG_WARNINGS)
