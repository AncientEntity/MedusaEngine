"""Settings, records, and a picture of the last quilt. Kept in config/, next to the engine's key binds."""
import json
from pathlib import Path

import pygame

from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb
from engine.tools.web import GetLocalStorage, SetLocalStorage

_FILE = Path("config/savesnine.json")
_QUILT_FILE = Path("config/savesnine-quilt.png")
_KEY = "savesnine"
_DEFAULTS = {"music": 7, "sound": 8, "fullscreen": False, "best": 0, "bestEndless": 0, "won": False, "played": False}

data = dict(_DEFAULTS)


def Load():
    try:
        raw = GetLocalStorage(_KEY, None) if IsPlatformWeb() else _FILE.read_text() if _FILE.exists() else None
        loaded = json.loads(raw) if raw else {}
        for key, default in _DEFAULTS.items():
            if type(loaded.get(key)) is type(default):
                data[key] = loaded[key]
    except (OSError, ValueError, AttributeError) as error:
        Log(f"Could not read the save, starting fresh: {error}", LOG_WARNINGS)


def Store():
    try:
        if IsPlatformWeb():
            SetLocalStorage(_KEY, json.dumps(data))
        else:
            _FILE.parent.mkdir(parents=True, exist_ok=True)
            _FILE.write_text(json.dumps(data))
    except OSError as error:
        Log(f"Could not write the save: {error}", LOG_WARNINGS)


def StoreQuilt(surface):
    if IsPlatformWeb():
        return
    try:
        _QUILT_FILE.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surface, str(_QUILT_FILE))
    except (OSError, pygame.error) as error:
        Log(f"Could not save the quilt: {error}", LOG_WARNINGS)


def LoadQuilt():
    try:
        return pygame.image.load(str(_QUILT_FILE)).convert() if _QUILT_FILE.exists() else None
    except (OSError, pygame.error):
        return None
