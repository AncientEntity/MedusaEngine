import pygame

from engine.ecs import EntitySystem
from game.core.keys import Keys, LETTER_KEYS
from game.core.sound import Play
from game.data.shop import PACK, UPGRADES


class FoundrySystem(EntitySystem):
    """Buying, by day. Letters buy themselves, numbers buy upgrades."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.bought = []        # For undo: ("letter", letter, price) or ("upgrade", key, price)
        self.hover = None
        self.scene = None

    def OnEnable(self, currentScene):
        self.scene = currentScene

    def Update(self, currentScene):
        if currentScene.paused:
            return
        self.hover = currentScene.ItemAt(pygame.mouse.get_pos())
        for key in Keys.down:
            if key in LETTER_KEYS:
                self.BuyLetter(LETTER_KEYS[key])
            elif pygame.K_1 <= key < pygame.K_1 + len(UPGRADES):
                self.BuyUpgrade(UPGRADES[key - pygame.K_1])
            elif pygame.K_KP1 <= key < pygame.K_KP1 + len(UPGRADES):
                self.BuyUpgrade(UPGRADES[key - pygame.K_KP1])
            elif key == pygame.K_BACKSPACE:
                self.Undo()
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                currentScene.OpenShop()
                return
        if Keys.clicked and self.hover:
            kind, item = self.hover
            if kind == "letter":
                self.BuyLetter(item)
            elif kind == "upgrade":
                self.BuyUpgrade(item)
            else:
                currentScene.OpenShop()

    def _Pay(self, price):
        run = self.scene.run
        if run.money < price:
            Play("denied")
            self.scene.effects.Float("Not enough money", 200, 40, (255, 150, 120))
            return False
        run.money -= price
        run.version += 1
        self.scene.warned = False
        return True

    def BuyLetter(self, letter):
        run = self.scene.run
        price = run.PackPrice(letter)
        if not self._Pay(price):
            return
        run.stock[letter] += PACK
        self.bought.append(("letter", letter, price))
        Play("buy")
        self.scene.BoughtLetter(letter, price)

    def BuyUpgrade(self, upgrade):
        run = self.scene.run
        if run.Has(upgrade.key) or not self._Pay(upgrade.price):
            return
        run.upgrades.append(upgrade.key)
        if upgrade.key == "stool":
            run.AddStoolGuests(True)
        self.bought.append(("upgrade", upgrade.key, upgrade.price))
        Play("upgrade")
        self.scene.BoughtUpgrade(upgrade)

    def Undo(self):
        if not self.bought:
            Play("empty", 0.5)
            return
        run = self.scene.run
        kind, item, price = self.bought.pop()
        run.money += price
        run.version += 1
        if kind == "letter":
            run.stock[item] -= PACK
        else:
            run.upgrades.remove(item)
            if item == "stool":
                run.AddStoolGuests(False)
        Play("print")
