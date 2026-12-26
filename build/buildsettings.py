# Settings of the builds, shared by the build scripts and the editor. They are part of the project, so commit the file.
# Only uses the standard library, as the build scripts import it.
import json
import os
import re

SETTINGS_FILE = "buildsettings.json"

DEFAULTS = {
    "name": "", # Shown in the browser and in the properties of the exe. Empty uses the default of the build tool.
    "version": "0.1",
    "description": "",
    "icon": "favicon.png",
    "windowsExecutable": "main", # Without .exe
    "windowsConsole": False, # Show a console window with the log
    "windowsZip": False, # Also creates build/WindowsOutput.zip
    "webUmeBlock": True, # Wait for a click before starting, browsers don't allow sound before that.
    "webArchive": False, # Creates a zip for itch.io, instead of running the game in a local server.
    "webPort": 8000,
}


# Raises ValueError if the value can't be used.
def Validate(name, value):
    default = DEFAULTS[name]
    if type(value) is not type(default):
        raise ValueError(f"{name} should be a {type(default).__name__}")
    if name == "version" and not re.fullmatch(r"\d+(\.\d+){0,3}", value): # Windows doesn't support anything else.
        raise ValueError("The version should be up to 4 numbers, like 1.0.2")
    if name == "windowsExecutable" and not re.fullmatch(r"[\w\-][\w\- ]*(?<! )", value):
        raise ValueError("The exe name can only have letters, numbers, spaces, _ and -")
    if name == "icon" and not (value.lower().endswith(".png") and os.path.isfile(value)):
        raise ValueError(f"The icon should be a .png file in the project, \"{value}\" isn't")
    if name == "webPort" and not 1024 <= value <= 65535:
        raise ValueError("The port should be from 1024 to 65535")

# Raises ValueError if the file is broken, instead of building with settings that nobody asked for.
def Load(path=SETTINGS_FILE):
    settings = dict(DEFAULTS)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as settingsFile:
            loaded = json.load(settingsFile)
        if not isinstance(loaded, dict):
            raise ValueError(f"{path} should contain an object")
        for name, value in loaded.items():
            if name in DEFAULTS:
                Validate(name, value)
                settings[name] = value
    return settings

# Only writes what differs from the defaults.
def Save(settings, path=SETTINGS_FILE):
    with open(path + ".tmp", "w", encoding="utf-8") as settingsFile:
        json.dump({name: value for name, value in settings.items() if value != DEFAULTS[name]}, settingsFile, indent=2)
        settingsFile.write("\n")
    os.replace(path + ".tmp", path)
