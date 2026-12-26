import json
from pathlib import Path

from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb

SAVE_FILE = "config/leadthemhome.json"
WEB_KEY = "leadthemhome"


class Save:
    """Settings and records that outlive a run."""
    def __init__(self):
        self.musicVolume = 0.7
        self.sfxVolume = 0.8
        self.bestScore = 0
        self.bestLongNight = 0  # Seconds survived in the endless mode
        self.won = False
        self.Load()

    def Load(self):
        try:
            if IsPlatformWeb():
                from engine.tools.web import GetLocalStorage
                text = GetLocalStorage(WEB_KEY, "{}")
            else:
                text = Path(SAVE_FILE).read_text() if Path(SAVE_FILE).exists() else "{}"
            for name, value in json.loads(text).items():
                if name in self.__dict__ and isinstance(value, (int, float)):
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


save = Save()
