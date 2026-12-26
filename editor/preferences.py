# Settings of the editor itself. They belong to the user instead of the project, so they are kept in /config (not in git).
import json
import os

from engine.logging import Log, LOG_WARNINGS

PREFERENCES_FILE = "config/editor.json"


class Preference:
    # The type of default decides how it is edited. minimum is only for numbers.
    def __init__(self, name, text, default, minimum=None):
        self.name = name
        self.text = text
        self.default = default
        self.minimum = minimum


# {header : preferences}, in the order that they are shown.
PREFERENCES = {
    "Scene view": [
        Preference("showGrid", "Show grid (G)", False),
        Preference("snapToGrid", "Snap to grid (Shift+G)", False),
        Preference("showColliders", "Show colliders (C)", False),
        Preference("gridSize", "Grid size", 16, 1),
        Preference("nudgeDistance", "Arrow key distance", 1, 1),
        Preference("pasteAtMouse", "Paste at the mouse", True),
    ],
    "Saving": [
        Preference("autosaveMinutes", "Autosave (minutes)", 0, 0), # 0 is off
        Preference("saveBeforeBuild", "Save all before build", True),
        Preference("undoSteps", "Undo steps", 200, 1),
    ],
    "Editor": [
        Preference("reopenLastScene", "Reopen last scene", True),
        Preference("rememberWindowSize", "Keep window size", True),
        Preference("reloadCode", "Reload changed code", True),
    ],
}


class Preferences:
    def __init__(self, path=PREFERENCES_FILE):
        self.path = path
        self._all = {preference.name: preference for group in PREFERENCES.values() for preference in group}
        self._values = {}
        self.state = {} # Things to remember that aren't a preference, ie the last opened scene.
        self._Load()

    def _Load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as preferencesFile:
                data = json.load(preferencesFile)
            values, state = data.get("preferences", {}), data.get("state", {})
            if not isinstance(values, dict) or not isinstance(state, dict):
                raise ValueError("it should contain preferences and state")
        except (OSError, ValueError, AttributeError) as error:
            Log(f"Couldn't read {self.path}, using the default preferences: {error}", LOG_WARNINGS)
            return
        self.state = state
        for name, value in values.items():
            if name in self._all and self._IsValid(self._all[name], value):
                self._values[name] = value

    @staticmethod
    def _IsValid(preference, value):
        if isinstance(preference.default, bool):
            return isinstance(value, bool)
        return isinstance(value, (int, float)) and not isinstance(value, bool) and preference.minimum <= value < float("inf")

    def Get(self, name):
        return self._values.get(name, self._all[name].default)

    def IsSet(self, name):
        return name in self._values

    # Raises ValueError if the value can't be used.
    def Set(self, name, value):
        preference = self._all[name]
        if not self._IsValid(preference, value):
            raise ValueError(f"{preference.text} should be {preference.minimum} or higher")
        self._values[name] = value
        self.Save()

    def Toggle(self, name):
        self.Set(name, not self.Get(name))

    def Reset(self, name=None):
        if name:
            self._values.pop(name, None)
        else:
            self._values.clear()
        self.Save()

    def SetState(self, name, value):
        if self.state.get(name) != value:
            self.state[name] = value
            self.Save()

    # Not being able to save preferences shouldn't get in the way of anything.
    def Save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path + ".tmp", "w", encoding="utf-8") as preferencesFile:
                json.dump({"preferences": self._values, "state": self.state}, preferencesFile, indent=2)
            os.replace(self.path + ".tmp", self.path)
        except OSError as error:
            Log(f"Couldn't save {self.path}: {error}", LOG_WARNINGS)
