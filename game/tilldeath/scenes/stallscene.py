import random

import pygame

from engine.ecs import EntitySystem
from game.tilldeath.assets import BONE, INK, MAUVE, SCREEN_WIDTH, STRAW, WHITE, YELLOW, Art, Frames, Panel
from game.tilldeath.components.menuitemcomponent import MenuItemComponent as Item
from game.tilldeath.entities import CreateSprite
from game.tilldeath.pages import ReaperFace
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import HATS, UPGRADES, save
from game.tilldeath.scenes.jamscene import JamScene
from game.tilldeath.sound import audio
from game.tilldeath.systems.menusystem import MenuPage

GREETINGS = ("Browse all you like. I have got time. You, less so.", "Fresh stock. Previous owner did not need it.",
             "No refunds. No warranties. No survivors.", "You look dead on your feet. Good.")
THANKS = ("Pleasure reaping with you.", "It suits you. Most things do, with that figure.", "Wear it out. You will wear out first.")
REFUSALS = ("Your purse is as empty as your ribcage.", "Come back with more coins. Sell something golden.")


class StallSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.time = 0.0
        self.speech = random.choice(GREETINGS)
        self.said = 0.0             # Letters spoken so far.
        self._shown = None
        self._statusKey = None

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.reaper = CreateSprite(currentScene, "Reaper", None, (76, 128), 10)[1]
        CreateSprite(currentScene, "Counter", Panel(148, 34, (109, 69, 52), (150, 101, 74), 255), (78, 184), 12)
        CreateSprite(currentScene, "Sign", RenderText("THE STALL", STRAW, 2), (78, 184), 13)
        self.farmer = CreateSprite(currentScene, "Customer", None, (132, 154), 13)[1]
        self.bubble = CreateSprite(currentScene, "Speech", None, (78, 48), 14)[1]
        self.coins = CreateSprite(currentScene, "Coins", None, (78, 216), 14)[1]
        self.description = CreateSprite(currentScene, "Description", None, (318, 246), 14)[1]

    def Say(self, text):
        self.speech = text
        self.said = 0.0

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        self.said += self.game.deltaTime * 42
        talking = self.said < len(self.speech)
        self.reaper.sprite = pygame.transform.scale(ReaperFace(talking, self.time), (72, 84))
        image = Frames(f"farmer_{save.data['hat']}", 12)[int(self.time * 3) % 2]
        self.farmer.sprite = pygame.transform.flip(image, True, False)
        count = int(min(self.said, len(self.speech)))
        if count != self._shown:
            self._shown = count
            words = RenderText(self.speech[:count] or " ", INK, outline=None, wrap=130, align="left")
            bubble = Panel(146, 44, BONE, WHITE, 255).copy()
            bubble.blit(words, (8, 8))
            self.bubble.sprite = bubble
        item = currentScene.menu.page.items[currentScene.menu.index] if currentScene.menu.isOpen else None
        key = (save.Coins(), item)
        if key != self._statusKey:
            self._statusKey = key
            purse = RenderText(f"{save.Coins()} coins", YELLOW, 2)
            surface = pygame.Surface((purse.get_width() + 14, 20), pygame.SRCALPHA)
            surface.blit(Art("coin"), (0, 5))
            surface.blit(purse, (13, 1))
            self.coins.sprite = surface
            text = getattr(item, "description", "") if item else ""
            self.description.sprite = RenderText(text, WHITE, wrap=280) if text else None


class StallScene(JamScene):
    def __init__(self):
        super().__init__()
        self.name = "Stall"
        self.stall = StallSystem()
        self.FinishSystems([self.stall])

    def Init(self):
        self.CreateSky(2)
        audio.Music("menu")
        super().Init()
        items = []
        for key, entry in UPGRADES.items():
            items.append(self._Item(lambda key=key: self._UpgradeLabel(key), lambda key=key: self._Buy(save.BuyUpgrade(key)), entry["text"]))
        for key, entry in HATS.items():
            items.append(self._Item(lambda key=key: self._HatLabel(key), lambda key=key: self._Hat(key), entry["text"]))
        items.append(self._Item(lambda: "Back to the almanac", self._Leave, "Coins come from your best harvest of each field, so beating it pays the difference."))
        self.menu.Open(MenuPage("", items, x=78, y=-26, width=290, onBack=self._Leave))

    @staticmethod
    def _Item(label, onSelect, description):
        item = Item(label, onSelect, width=278)
        item.description = description
        return item

    @staticmethod
    def _UpgradeLabel(key):
        cost = save.UpgradeCost(key)
        name = UPGRADES[key]["name"]
        if len(UPGRADES[key]["costs"]) > 1:
            name += f" {save.Upgrade(key)}/{len(UPGRADES[key]['costs'])}"
        return f"{name}  -  {'owned' if cost is None else f'{cost} coins'}"

    @staticmethod
    def _HatLabel(key):
        hat = HATS[key]
        if key == save.data["hat"]:
            state = "wearing"
        elif key in save.data["hats"]:
            state = "put on"
        elif hat.get("stars"):
            state = f"{save.Stars()}/{hat['stars']} stars"
        else:
            state = f"{hat['cost']} coins"
        return f"Hat: {hat['name']}  -  {state}"

    def _Buy(self, bought):
        audio.Play("buy" if bought else "deny")
        if bought:
            self.stall.Say(random.choice(THANKS))
            self.effects.Burst(132, 146, [YELLOW, STRAW, WHITE], 24, 90, 160, 0.7, 2, up=30)
        else:
            self.stall.Say(random.choice(REFUSALS))

    def _Hat(self, key):
        owned = key in save.data["hats"]
        if owned:
            save.ChooseHat(key)
            audio.Play("buy")
        elif HATS[key].get("stars", 0) > save.Stars():
            audio.Play("deny")
            self.stall.Say("That one is not for sale. Earn it.")
        else:
            self._Buy(save.ChooseHat(key))

    def _Leave(self):
        from game.tilldeath.scenes.almanacscene import AlmanacScene
        self.GoTo(AlmanacScene)
