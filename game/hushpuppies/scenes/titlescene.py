"""The main menu, and choosing a night."""
import math
import random

from engine.ecs import EntitySystem
from game.hushpuppies import sound
from game.hushpuppies.assets import Art
from game.hushpuppies.constants import AMBER, CREAM, INK, LIME, MIST, NIGHT, SLATE, VIEW_H, VIEW_W
from game.hushpuppies.content.levels import NIGHTS
from game.hushpuppies.savedata import COATS, save
from game.hushpuppies.scenes.jamscene import JamScene
from game.hushpuppies.systems.fxsystem import FxSystem
from game.hushpuppies.systems.menusystem import Button, Choice, Menu
from game.hushpuppies.ui import text
from game.hushpuppies.ui.menus import HelpMenu, SettingsMenu
from game.hushpuppies.ui.nightcards import Clock


class TitleSystem(EntitySystem):
    """The picture behind the menus: a cat, a pan, and a dog that's one good sniff from waking up."""
    def __init__(self):
        super().__init__([])
        self.wispTimer = 0.0

    def Update(self, currentScene):
        time = currentScene.time
        canvas = currentScene.artCanvas
        canvas.blit(Art("title_back"), (0, 0))
        for x, y, phase in currentScene.stars:
            if math.sin(time * 1.5 + phase) > -0.2:
                canvas.fill(CREAM if phase > 4 else SLATE, (x, y, 1, 1))
        canvas.blit(Art(f"title_dog{int(time * 1.1) % 2}"), (330, 158))
        tail = int(time * 2.2) % 4
        canvas.blit(Art(f"title_cat{save.coat}_{[0, 1, 2, 1][tail]}"), (20, 96))
        for i in range(2):
            t = (time * 0.4 + i * 0.5) % 1
            text.Draw(canvas, "Z", (416 + t * 16, 152 - t * 26), MIST, scale=1 + i, alpha=int(255 * (1 - t)))

        self.wispTimer -= currentScene.game.deltaTime
        if self.wispTimer <= 0:
            self.wispTimer = 0.07
            # Drifts from the pan towards the dog's nose
            currentScene.fx.Add(-116 + random.uniform(-22, 22), 8, random.uniform(38, 52), random.uniform(-26, -17), 11,
                                random.uniform(2.5, 5), LIME, random.randint(2, 4), "wisp")

        if len(currentScene.menus.stack) > 1:
            return      # Something is open on top of the logo
        bob = round(math.sin(time * 1.6) * 2)
        logo = Art("title_logo")
        canvas.blit(logo, (VIEW_W // 2 - logo.get_width() // 2, 12 + bob))
        text.Draw(canvas, "A game of stealth and cooking", (VIEW_W // 2, 76), CREAM, outline=INK, align=0.5)
        text.Draw(canvas, f"Paws {save.TotalPaws()}/{len(NIGHTS) * 3}", (8, VIEW_H - 14), AMBER, outline=INK)
        if save.endlessBest:
            text.Draw(canvas, f"All-Nighter best {save.endlessBest}", (VIEW_W - 8, VIEW_H - 14), AMBER, outline=INK, align=1)


class TitleScene(JamScene):
    def __init__(self):
        super().__init__()
        self.name = "Title"
        self.fx = FxSystem()
        self.systems = [self.fx, TitleSystem(), self.menus, self.wipe, self.rendering]
        self.isIntro = False
        pick = random.Random(3)
        self.stars = [(pick.randint(150, 330), pick.randint(4, 120), pick.random() * 6) for _ in range(40)]
        self.night = min(save.unlocked, len(NIGHTS)) - 1

    def Init(self):
        self.artCanvas = self.Canvas("Title Art", -10)
        self.fxCanvas = self.Canvas("Effects", 10)
        super().Init()
        items = [Button("Play", self.OpenNights),
                 Button("The All-Nighter", self.PlayEndless, save.EndlessOpen()),
                 Choice(self.CoatLabel, self.StepCoat, self.CoatNote),
                 Button("How to play", lambda: self.menus.Open(HelpMenu(self.menus))),
                 Button("Volume", lambda: self.menus.Open(SettingsMenu(self.menus)))]
        if not save.EndlessOpen():
            items[1].label = "All-Nighter: after night 3"
        items.append(Button("All games", self.Quit))
        self.menus.Open(Menu(items, centre=(0, 60), width=164))
        self.coatShown = save.coat

    # ---- Coats ----

    def CoatLabel(self):
        name, needed = COATS[self.coatShown]
        return f"Coat: {name}" if save.CoatOpen(self.coatShown) else f"Coat: needs {needed} paws"

    def CoatNote(self):
        return "" if save.CoatOpen(self.coatShown) else "Earn paws to unlock it"

    def StepCoat(self, direction):
        self.coatShown = (self.coatShown + direction) % len(COATS)
        if save.CoatOpen(self.coatShown):
            save.coat = self.coatShown
            save.Save()

    # ---- Nights ----

    def OpenNights(self):
        if not save.paws:       # Nothing to choose from on a first visit
            self.StartNight(0)
            return

        def Step(direction):
            self.night = (self.night + direction) % len(NIGHTS)
        play = Button(lambda: "Sneak in" if self.night < save.unlocked else "Locked", self.PlayNight)
        self.menus.Open(Menu([Choice(lambda: f"Night {self.night + 1}", Step), play, Button("Back", self.menus.Close)],
                             centre=(0, 70), width=130, draw=self.DrawNight, onBack=self.menus.Close, dim=130))

    def DrawNight(self, canvas, menu):
        level = NIGHTS[self.night]
        isOpen = self.night < save.unlocked
        text.Panel(canvas, (110, 38, 260, 124), NIGHT, SLATE)
        for i in range(len(NIGHTS)):    # A row of moons, one per night
            x = 240 - len(NIGHTS) * 9 + i * 18
            canvas.blit(Art("ui_moon" if i < save.unlocked else "ui_moon_dark"), (x + 3, 44))
            if i == self.night:
                canvas.fill(AMBER, (x + 3, 58, 11, 1))
        if not isOpen:
            text.Draw(canvas, "???", (240, 78), SLATE, scale=2, align=0.5)
            text.Draw(canvas, "Finish the night before to open this one.", (240, 112), MIST, align=0.5)
            return
        text.Draw(canvas, level.name, (240, 65), AMBER, scale=2, align=0.5)
        x = 240 - len(level.orders) * 10
        for i, dish in enumerate(level.orders):
            canvas.blit(Art("dish_" + dish), (x + i * 20 + 2, 90))
        paws = save.paws.get(self.night, 0)
        for i in range(3):
            canvas.blit(Art("ui_paw_big" if i < paws else "ui_paw_empty"), (240 - 39 + i * 28, 112))
        if self.night in save.times:
            text.Draw(canvas, f"Best {Clock(save.times[self.night])}   Score {save.scores.get(self.night, 0)}",
                      (240, 142), MIST, align=0.5)
        else:
            text.Draw(canvas, "Not cooked yet", (240, 142), MIST, align=0.5)

    def PlayNight(self):
        if self.night >= save.unlocked:
            sound.Play("deny", 0.5)
            return
        self.StartNight(self.night)

    def PlayEndless(self):
        from game.hushpuppies.scenes.nightscene import ENDLESS_NIGHT
        self.StartNight(ENDLESS_NIGHT)

    def StartNight(self, index):
        from game.hushpuppies.scenes.nightscene import NightScene
        NightScene.nightIndex = index
        NightScene.skipIntro = False
        self.GoTo(NightScene, (-120, 30))

    def UpdateMusic(self):
        sound.SetMusic(bass=0.8, melody=0.7)
