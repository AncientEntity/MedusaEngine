"""Menus that are used by more than one scene."""
import pygame

from engine.tools.platform import IsPlatformWeb
from game.jellylinks import controls, ui
from game.jellylinks.components.menuitem import MenuItem
from game.jellylinks.save import GUIDE_NAMES, save


def Column(entries, top, width=180, height=26, gap=5, x=0):
    """entries are (label, function), or dictionaries of MenuItem arguments."""
    items = []
    for i, entry in enumerate(entries):
        if isinstance(entry, tuple):
            entry = {"label": entry[0], "onSelect": entry[1]}
        items.append(MenuItem(position=(x, top + i * (height + gap)), size=(width, height), **entry))
    return items


def OpenSettings(scene, onBack, selected=0):
    """The scene's drawing should show SettingsTitle behind it."""
    settings = save.settings
    menus = scene.menus

    def Adjuster(name, low=0.0, high=1.0, step=0.05):
        def Adjust(direction):
            settings[name] = round(min(high, max(low, settings[name] + direction * step)), 2)
        return Adjust

    def AdjustGuide(direction):
        settings["guide"] = (settings["guide"] + direction) % len(GUIDE_NAMES)

    def ToggleShake(_):
        settings["shake"] = not settings["shake"]

    def ToggleFullscreen(_):
        settings["fullscreen"] = not settings["fullscreen"]
        pygame.display.toggle_fullscreen()

    def Leave():
        save.Save()
        scene.menuTitle = None
        onBack()

    entries = [
        {"label": "Music", "onAdjust": Adjuster("music"), "getValue": lambda: float(settings["music"])},
        {"label": "Sounds", "onAdjust": Adjuster("sound"), "getValue": lambda: float(settings["sound"])},
        {"label": "Aiming guide", "onAdjust": AdjustGuide, "getValue": lambda: GUIDE_NAMES[settings["guide"]]},
        {"label": "Screen shake", "onAdjust": ToggleShake, "getValue": lambda: "On" if settings["shake"] else "Off"},
    ]
    if not IsPlatformWeb():
        entries.append({"label": "Fullscreen", "onAdjust": ToggleFullscreen, "getValue": lambda: "On" if settings["fullscreen"] else "Off"})
    entries += [("Controls", lambda: OpenControls(scene, lambda: OpenSettings(scene, onBack, 5))),
                ("Erase progress", lambda: OpenErase(scene, lambda: OpenSettings(scene, onBack, 6))), ("Back", Leave)]
    if IsPlatformWeb():
        selected = max(0, selected - 1) if selected > 4 else selected
    scene.menuTitle = "Settings"
    menus.Open(Column(entries, -88, 260, 24, 4), Leave, selected)


def OpenControls(scene, onBack):
    menus = scene.menus
    waiting = [None]

    def Start(name):
        def Capture(key):
            waiting[0] = None
            if key is not None and not controls.Rebind(name, key):
                scene.menuNote = "That key is already spoken for."
            else:
                scene.menuNote = None
        def Begin():
            waiting[0] = name
            scene.menuNote = "Press a new key, or Escape to cancel."
            menus.CaptureKey(Capture)
        return Begin

    def Value(name):
        return lambda: "..." if waiting[0] == name else controls.KeyName(name)

    def Reset():
        controls.ResetBinds()
        scene.menuNote = "Controls are back to normal."

    def Leave():
        scene.menuNote = None
        onBack()

    entries = [{"label": label, "onSelect": Start(name), "getValue": Value(name)} for name, label in controls.REBINDABLE]
    entries += [("Reset to defaults", Reset), ("Back", Leave)]
    scene.menuTitle = "Controls"
    scene.menuNote = "The arrow keys and Enter always work too."
    menus.Open(Column(entries, -92, 260, 22, 3), Leave)


def OpenErase(scene, onBack):
    def Erase():
        save.ResetProgress()
        save.Save()
        Leave()

    def Leave():
        scene.menuNote = None
        onBack()

    scene.menuTitle = "Erase progress?"
    scene.menuNote = "Your scores and medals will be gone for good."
    scene.menus.Open(Column([("Keep it", Leave), ("Erase", Erase)], 0, 160), Leave)


def DrawMenuBackdrop(canvas, scene):
    """The panel, title and note behind the settings menus."""
    if not scene.menuTitle:
        return
    canvas.blit(ui.Panel(310, 326, ui.PANEL), (165, 17))
    ui.DrawText(canvas, scene.menuTitle, (320, 27), 4 if ui.TextWidth(scene.menuTitle, 4) < 290 else 2, ui.GOLD)
    if scene.menuNote:
        ui.DrawText(canvas, scene.menuNote, (320, 325), 1, ui.CREAM)
