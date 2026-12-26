"""Keeps saves in web builds. The games save to files in config/, but in a browser those are gone when the page closes. So
this copies them to the browser's local storage whenever they change, and puts them back when the arcade opens."""
import asyncio
import os

from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb

FOLDER = "config"
PREFIX = "medusa-arcade/"
INTERVAL = 1.0     # Seconds between checks

_started = False


def Start():
    """Does nothing outside a browser, or after the first time."""
    global _started
    if _started or not IsPlatformWeb():
        return
    _started = True
    from platform import window
    storage = window.localStorage
    try:
        _Restore(storage)
    except Exception as error:     # Storage can be blocked, such as in a private window. Play on without it.
        Log(f"Saves won't be kept: {error}", LOG_WARNINGS)
        return
    asyncio.get_running_loop().create_task(_Watch(storage))


def _Restore(storage):
    os.makedirs(FOLDER, exist_ok=True)
    keys = [str(storage.key(i)) for i in range(int(storage.length))]
    for key in keys:
        name = key[len(PREFIX):]
        if key.startswith(PREFIX) and name == os.path.basename(name):
            with open(os.path.join(FOLDER, name), "w", encoding="utf-8", newline="") as file:
                file.write(str(storage.getItem(key)))


async def _Watch(storage):
    seen = {}
    while True:
        await asyncio.sleep(INTERVAL)
        try:
            for name in os.listdir(FOLDER):
                if not name.endswith(".json"):
                    continue
                with open(os.path.join(FOLDER, name), encoding="utf-8", newline="") as file:
                    text = file.read()
                if seen.get(name) != text:
                    storage.setItem(PREFIX + name, text)
                    seen[name] = text
        except Exception as error:
            Log(f"Couldn't keep a save: {error}", LOG_WARNINGS)
