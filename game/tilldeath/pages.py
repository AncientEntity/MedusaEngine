"""Menu pages used by more than one scene."""
import pygame

from game.tilldeath.assets import BONE, STRAW, WHITE, Art, Frames
from game.tilldeath.components.menuitemcomponent import MenuItemComponent as Item
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import save
from game.tilldeath.sound import audio
from game.tilldeath.systems.hudsystem import KeyName
from game.tilldeath.systems.menusystem import MenuPage


def Slider(name, key):
    def Label():
        level = save.data[key]
        return f"{name}  \u2190 {'|' * level}{'.' * (10 - level)} \u2192"

    def Adjust(direction):
        save.data[key] = max(0, min(10, save.data[key] + direction))
        save.Save()
    return Item(Label, onAdjust=Adjust, width=170)


def SettingsPage(menu, back):
    def ToggleShake(direction=0):
        save.data["shake"] = not save.data["shake"]
        save.Save()
    return MenuPage("SETTINGS", [
        Slider("Music", "music"), Slider("Sound", "sound"),
        Item(lambda: f"Screen shake  {'On' if save.data['shake'] else 'Off'}", ToggleShake, ToggleShake, width=170),
        Item(lambda: "Back", back)], width=220, onBack=back)


def ControlsPage(menu, back):
    rows = [("\u2190 \u2192 or A D", "Run"),
            (f"{KeyName('jump')}, Z or \u2191", "Jump. Hold to go higher"),
            (f"{KeyName('act')} or E", "Plant, pick, finish at the cart"),
            (f"{KeyName('swap')} or Q", "Swap seeds"),
            (f"{KeyName('rest')}", "Die here and end the day"),
            ("\u2193 + jump", "Drop down through a crop"),
            (f"\u2193 + {KeyName('act')}", "Dig an unripe seed back up"),
            ("ESC", "Pause")]
    body = pygame.Surface((290, 148), pygame.SRCALPHA)
    for i, (key, use) in enumerate(rows):
        surface = RenderText(key, STRAW)
        body.blit(surface, (100 - surface.get_width(), i * 12))
        body.blit(RenderText(use, WHITE), (112, i * 12))
    rules = RenderText("Crops grow only when you die: one stage a night, or two near your corpse. Three stages is ripe. Crops you "
                       "die carrying go back to their plots. Fill the quota before the days run out.", BONE, wrap=286)
    body.blit(rules, (145 - rules.get_width() // 2, 102))
    return MenuPage("HOW TO FARM", [Item(lambda: "Back", back)], width=310, body=body.convert_alpha(), bodyHeight=150, onBack=back)


def ReaperFace(talking, time):
    frames = Frames("reaper", 3)
    if talking and int(time * 9) % 2:
        return frames[2]
    return frames[1] if time % 3.4 < 0.13 else frames[0]
