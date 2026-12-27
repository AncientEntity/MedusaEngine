"""Settings and progress, kept in config/noise_complaint.json (gitignored)."""
import json
from pathlib import Path

from engine.logging import Log, LOG_WARNINGS

SAVE_FILE = Path("config/noise_complaint.json")
DEFAULTS = {
    "music": 7, "sfx": 8, "offset": 40, "difficulty": 1, "shake": True, "fullscreen": False,
    "lessonDone": False, "beaten": 0, "grades": {}, "finished": False,
}


class SaveData:
    def __init__(self):
        self.values = json.loads(json.dumps(DEFAULTS))
        try:
            if SAVE_FILE.exists():
                stored = json.loads(SAVE_FILE.read_text())
                self.values.update({k: v for k, v in stored.items() if k in DEFAULTS and type(v) is type(DEFAULTS[k])})
        except (OSError, ValueError, AttributeError) as error:
            Log(f"Ignoring unreadable save file: {error}", LOG_WARNINGS)

    def __getitem__(self, key):
        return self.values[key]

    def __setitem__(self, key, value):
        self.values[key] = value

    def Write(self):
        try:
            SAVE_FILE.parent.mkdir(parents=True, exist_ok=True)
            SAVE_FILE.write_text(json.dumps(self.values, indent=1))
        except OSError as error:
            Log(f"Could not save: {error}", LOG_WARNINGS)

    def ResetProgress(self):
        for key in ("lessonDone", "beaten", "grades", "finished"):
            self.values[key] = json.loads(json.dumps(DEFAULTS[key]))
        self.Write()


save = SaveData()


class Session:
    """What the next scene needs to know. Scenes are built by the engine with no arguments."""
    opponent = 1            # Index into OPPONENTS
    result = None           # Stats from the last fight
    rematch = False         # Skip the talking


session = Session()
