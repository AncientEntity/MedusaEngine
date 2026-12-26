# Pages that take the place of the inspector: preferences, build settings and the list of shortcuts.
import ast
import os

from build import buildsettings
from editor import builder, clipboard, theme
from editor.preferences import PREFERENCES
from editor.ui import Row

PAGE_PREFERENCES = "preferences"
PAGE_BUILD = "build"
PAGE_SHORTCUTS = "shortcuts"

SHORTCUTS = {
    "Playing": [("F5", "Play / stop"), ("F6", "Pause / resume"), ("F7", "Step one frame")],
    "Files": [("Ctrl+S", "Save"), ("Ctrl+Shift+S", "Save all"), ("Ctrl+N", "New scene"), ("Ctrl+P", "Open scene or prefab"),
              ("Ctrl+R", "Reload the game's code"), ("Ctrl+B", "Build settings"), ("Ctrl+,", "Preferences")],
    "Editing": [("Ctrl+Z", "Undo"), ("Ctrl+Y", "Redo"), ("Ctrl+C / X", "Copy / cut"), ("Ctrl+V", "Paste"),
                ("Ctrl+Shift+V", "Paste in place"), ("Ctrl+D", "Duplicate"), ("Del", "Delete"), ("F2", "Rename"),
                ("Arrows", "Move"), ("Shift+arrows", "Move by the grid size")],
    "Selecting": [("Click", "Select"), ("Double click", "Show, in the list"), ("Ctrl+click", "Add or remove"), ("Shift+click", "Range, in the list"),
                  ("Drag", "Box select, from nothing"), ("Ctrl+A", "Select all"), ("Ctrl+F", "Find entity"),
                  ("Esc", "Close or deselect")],
    "View": [("Right drag", "Move the camera"), ("Middle drag", "Move the camera"), ("Scroll", "Zoom"), ("Ctrl+0", "Reset zoom"), ("F", "Show selected"),
             ("G", "Show grid"), ("Shift+G", "Snap to grid"), ("C", "Show colliders"),
             ("Alt+drag", "Snap the other way"), ("Drag an arrow", "Move along one axis"),
             ("Drag a prefab", "From the list into the scene")],
}

BUILD_FIELDS = {
    "Game": [("name", "Name"), ("version", "Version"), ("description", "Description"), ("icon", "Icon (.png)")],
    builder.TARGET_WINDOWS: [("windowsExecutable", "Exe name"), ("windowsConsole", "Show console"), ("windowsZip", "Create .zip")],
    builder.TARGET_WEB: [("webArchive", "Zip for itch.io"), ("webUmeBlock", "Click to start"), ("webPort", "Local server port")],
}


class Pages:
    # inspector is used for its rows.
    def __init__(self, scene, ui, inspector):
        self.scene = scene
        self.ui = ui
        self.inspector = inspector

    def GetRows(self):
        return {PAGE_PREFERENCES: self.GetPreferenceRows, PAGE_BUILD: self.GetBuildRows,
                PAGE_SHORTCUTS: self.GetShortcutRows}[self.scene.page]()

    def _GetTitle(self, text):
        return Row(text, onRemove=lambda: self.ui.OpenPage(None), color=theme.COLOR_EDIT, background=theme.COLOR_ROW_HEADER)

    def _GetHeader(self, text):
        return Row(text, color=theme.COLOR_TEXT_DIM, background=theme.COLOR_ROW_HEADER)

    # setValue raises ValueError if the value can't be used.
    def _GetValueRow(self, key, text, value, setValue, onReset):
        if isinstance(value, bool):
            row = Row(text, "On" if value else "Off", onClick=lambda: setValue(not value),
                      valueColor=theme.COLOR_PLAY if value else theme.COLOR_TEXT_DIM)
        else:
            def OnTyped(typed):
                if not isinstance(value, str):
                    try:
                        typed = ast.literal_eval(typed.strip())
                    except (ValueError, SyntaxError):
                        raise ValueError(f"\"{typed}\" should be a number")
                setValue(typed)
            row = self.inspector.GetTypingRow(text, str(value), key, OnTyped, True)
        row.color = theme.COLOR_TEXT if onReset else theme.COLOR_TEXT_DIM
        row.onRemove = onReset
        return row

    # ---- Preferences ----

    def GetPreferenceRows(self):
        preferences = self.scene.preferences
        rows = [self._GetTitle("PREFERENCES")]
        for header, group in PREFERENCES.items():
            rows.append(self._GetHeader(header))
            for preference in group:
                name = preference.name
                rows.append(self._GetValueRow(("preference", name), preference.text, preferences.Get(name),
                                              lambda value, name=name: self.scene.SetPreference(name, value),
                                              (lambda name=name: self.scene.ResetPreference(name)) if preferences.IsSet(name) else None))
        return rows + [Row(""), Row("Reset all", onClick=self.scene.ResetPreference, color=theme.COLOR_ERROR)]

    # ---- Build ----

    def GetBuildRows(self):
        scene, activeBuilder = self.scene, self.scene.builder
        rows = [self._GetTitle("BUILD")]
        for header, fields in BUILD_FIELDS.items():
            rows.append(self._GetHeader(header))
            for name, text in fields:
                value = scene.buildSettings[name]
                isSet = value != buildsettings.DEFAULTS[name]
                rows.append(self._GetValueRow(("build", name), text, value,
                                              lambda value, name=name: scene.SetBuildSetting(name, value),
                                              (lambda name=name: scene.SetBuildSetting(name, buildsettings.DEFAULTS[name])) if isSet else None))
            if header != "Game" and not activeBuilder.IsRunning():
                rows.append(Row(f"Build for {header}", onClick=lambda target=header: scene.StartBuild(target), color=theme.COLOR_PLAY))
                rows.append(Row("Build and run", onClick=lambda target=header: scene.StartBuild(target, True), color=theme.COLOR_PLAY))

        rows.append(self._GetHeader("Output"))
        if activeBuilder.isServing:
            rows.append(Row(f"Running at localhost:{activeBuilder.servedPort}", color=theme.COLOR_PLAY))
            rows.append(Row("Stop the web server", onClick=activeBuilder.Cancel, color=theme.COLOR_ERROR))
        elif activeBuilder.IsRunning():
            rows.append(Row(f"Working on {activeBuilder.target}... {activeBuilder.GetSeconds()}s", color=theme.COLOR_PAUSED))
            rows.append(Row(activeBuilder.lastLine, color=theme.COLOR_TEXT_DIM))
            rows.append(Row("Cancel", onClick=activeBuilder.Cancel, color=theme.COLOR_ERROR))
        for target in (builder.TARGET_WINDOWS, builder.TARGET_WEB):
            folder = activeBuilder.GetOutputFolder(target)
            if os.path.isdir(folder):
                rows.append(Row(f"Open {target} folder", onClick=lambda folder=folder: self._Open(folder)))
        if os.path.exists(builder.LOG_FILE):
            rows.append(Row("Copy build log", onClick=self._CopyLog))
        if not activeBuilder.IsRunning():
            rows.append(Row("Delete all builds", onClick=lambda: scene.StartBuild(builder.TARGET_CLEAN), color=theme.COLOR_ERROR))
        return rows

    def _Open(self, path):
        try:
            os.startfile(os.path.abspath(path))
        except (OSError, AttributeError) as error: # Only exists on Windows, like the build scripts.
            self.scene.message = f"Couldn't open {path}: {error}"

    def _CopyLog(self):
        with open(builder.LOG_FILE, "r", encoding="utf-8", errors="replace") as logFile:
            clipboard.SetText(logFile.read())
        self.scene.message = f"Copied {builder.LOG_FILE}"

    # ---- Shortcuts ----

    def GetShortcutRows(self):
        rows = [self._GetTitle("SHORTCUTS")]
        for header, shortcuts in SHORTCUTS.items():
            rows.append(self._GetHeader(header))
            rows += [Row(keys, text) for keys, text in shortcuts]
        return rows
