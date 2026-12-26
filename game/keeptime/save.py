import json
from pathlib import Path

from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb

SAVE_FILE = "config/keeptime.json"
WEB_KEY = "keeptime"


class Save:
    """Settings, records, and the last piece the player wrote for each movement."""
    def __init__(self):
        self.music = 0.8
        self.sounds = 0.8
        self.stars = [0, 0, 0]
        self.bestEndless = 0
        self.pieces = {}        # Movement index, as a string -> [[kind, column, row, level], ...]
        self.Load()

    def Load(self):
        try:
            if IsPlatformWeb():
                from engine.tools.web import GetLocalStorage
                text = GetLocalStorage(WEB_KEY, "{}")
            else:
                text = Path(SAVE_FILE).read_text() if Path(SAVE_FILE).exists() else "{}"
            for name, value in json.loads(text).items():
                if name in self.__dict__ and isinstance(value, (int, float) if name in ("music", "sounds") else
                                                        type(self.__dict__[name])):
                    setattr(self, name, value)
        except (OSError, ValueError, AttributeError) as error:
            Log(f"Couldn't read the save, starting fresh: {error}", LOG_WARNINGS)

    def Store(self):
        text = json.dumps(self.__dict__)
        try:
            if IsPlatformWeb():
                from engine.tools.web import SetLocalStorage
                SetLocalStorage(WEB_KEY, text)
            else:
                Path(SAVE_FILE).parent.mkdir(parents=True, exist_ok=True)
                Path(SAVE_FILE).write_text(text)
        except OSError as error:
            Log(f"Couldn't write the save: {error}", LOG_WARNINGS)

    def Unlocked(self, movement):
        return movement == 0 or self.stars[movement - 1] > 0


save = Save()
