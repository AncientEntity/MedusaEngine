"""Menus that more than one scene uses."""
from game.hushpuppies.assets import Art
from game.hushpuppies.constants import AMBER, CREAM, INK, LIME, MIST, NIGHT, SLATE, VIEW_W
from game.hushpuppies.savedata import save
from game.hushpuppies.systems.menusystem import Button, Menu, Slider
from game.hushpuppies.ui import text


def VolumeSliders():
    def SetMusic(value):
        save.musicVolume = value
        save.Save()

    def SetSound(value):
        save.soundVolume = value
        save.Save()
    return [Slider("Music", lambda: save.musicVolume, SetMusic), Slider("Sound", lambda: save.soundVolume, SetSound)]


CONTROL_LINES = [
    ("WASD", "Move  (or arrows)"),
    ("E", "Use, cook, hide  (or Space)"),
    ("Q", "Throw what you hold"),
    ("SHIFT", "Sprint. Fast, but dogs hear it"),
    ("ESC", "Pause"),
]
RULE_LINES = [
    ("ui_nose", "Hot food smells. Dogs follow it to the source."),
    ("ui_lid", "Lids and shut doors hold smell in."),
    ("dog_guard_nap0", "A dog that eats, sleeps. Even if it's your dish."),
    ("dish_hushpuppy", "So cook one for them, and throw it."),
    ("box", "Hide in a box, if they didn't see you get in."),
]


def DrawHelp(canvas, menu):
    text.Panel(canvas, (60, 18, 360, 212), NIGHT, SLATE)
    text.Draw(canvas, "HOW TO BE A CAT BURGLAR", (VIEW_W // 2, 24), AMBER, align=0.5)
    for i, (key, words) in enumerate(CONTROL_LINES):
        y = 42 + i * 14
        width = text.Width(key) + 6
        text.Panel(canvas, (122 - width, y - 1, width, 12), CREAM, CREAM)
        text.Draw(canvas, key, (125 - width, y), INK)
        text.Draw(canvas, words, (132, y), CREAM)
    for i, (sprite, words) in enumerate(RULE_LINES):
        y = 116 + i * 19
        art = Art(sprite)
        canvas.blit(art, (108 - art.get_width() // 2, y + 6 - art.get_height() // 2))
        text.Draw(canvas, words, (132, y), LIME if i == 0 else MIST)


def HelpMenu(menus):
    return Menu([Button("Got it", menus.Close)], centre=(0, 108), width=90, draw=DrawHelp, onBack=menus.Close,
                panel=False, dim=170)


def SettingsMenu(menus):
    return Menu(VolumeSliders() + [Button("Back", menus.Close)], title="VOLUME", onBack=menus.Close, dim=120)
