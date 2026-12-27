"""Daytime: buy type and improve the shop before the next night."""
from game.core.caseview import CaseCells
from game.core.ghostart import Icon
from game.core.run import Run
from game.core.sound import Play
from game.core.topbar import DrawTopBar
from game.data.guests import GUESTS
from game.data.shop import *
from game.scenes.basescene import *
from game.systems.foundrysystem import FoundrySystem

CASE = (6, 26, 414, 146)
CELL_W, CELL_H = 41, 45
NOTE = (6, 178, 226, 176)
BOOK = (238, 178, 182, 176)
SHOP = (426, 26, 208, 292)
ROW = 32
OPEN = (426, 324, 208, 30)


class FoundryScene(BaseScene):
    music = "music_foundry"
    background = "bg_foundry"
    canPause = True

    def GameSystems(self):
        self.foundry = FoundrySystem()
        return [self.foundry]

    def Build(self):
        self.run = run = Run.current
        self.info = run.NightInfo()
        self.need = run.BookedLetters()
        self.warned = False     # Has been told they are opening short of letters
        self.AddPanel("Top Bar", (0, 0, W, 20), lambda s: DrawTopBar(s, run, f"Rent after tonight: ${self.info.rent}"),
                      lambda: (run.version, run.money), 40)
        self.AddPanel("Case", CASE, self.DrawCase, lambda: (run.version, self.foundry.hover, Save.Get("layout")), 20)
        self.AddPanel("Note", NOTE, self.DrawNote, order=20)
        self.AddPanel("Book", BOOK, self.DrawBook, lambda: len(run.guests), 20)
        self.AddPanel("Upgrades", SHOP, self.DrawUpgrades, lambda: (run.version, self.foundry.hover), 20)
        self.AddPanel("Open", OPEN, self.DrawOpen, lambda: (self.foundry.hover, self.warned), 20)

    def Cells(self):
        return CaseCells(CASE[0], CASE[1] + 6, CELL_W, CELL_H, CASE[2])

    def ItemAt(self, mouse):
        for letter, (x, y) in self.Cells().items():
            if pygame.Rect(x, y, CELL_W - 1, CELL_H - 1).collidepoint(mouse):
                return "letter", letter
        for i, upgrade in enumerate(UPGRADES):
            if pygame.Rect(SHOP[0] + 4, SHOP[1] + 30 + i * ROW, SHOP[2] - 8, ROW - 2).collidepoint(mouse):
                return "upgrade", upgrade
        if pygame.Rect(OPEN).collidepoint(mouse):
            return "open", None
        return None

    def OpenShop(self):
        from game.scenes.shiftscene import ShiftScene
        short = [c for c in LETTERS if self.run.stock[c] < self.need[c] and self.run.PackPrice(c) <= self.run.money]
        if short and not self.warned:
            self.warned = True
            Play("denied")
            return
        Play("click")
        self.GoTo(ShiftScene)

    def BoughtLetter(self, letter, price):
        x, y = self.Cells()[letter]
        self.effects.Float(f"+{PACK}", x + 20, y + 4, WHITE, "big", duration=0.7)
        self.effects.Burst(x + 14, y + 14, LEAD_LIGHT, 6, 40)

    def BoughtUpgrade(self, upgrade):
        y = SHOP[1] + 44 + UPGRADES.index(upgrade) * ROW
        self.effects.Burst(SHOP[0] + 40, y, GOLD, 24, 90, 40, 0.8, 8)
        self.effects.Shake(2)

    # -------- Drawing

    def DrawCase(self, surface):
        run = self.run
        WoodPanel(surface, (0, 0, CASE[2], CASE[3]), WOOD_DARK)
        for letter, (cx, cy) in self.Cells().items():
            x, y = cx - CASE[0], cy - CASE[1]
            count, need, price = run.stock[letter], self.need[letter], run.PackPrice(letter)
            hover = self.foundry.hover == ("letter", letter)
            pygame.draw.rect(surface, GOLD if hover else INK, (x, y, CELL_W - 2, CELL_H - 2))
            pygame.draw.rect(surface, (36, 24, 36), (x + 1, y + 1, CELL_W - 4, CELL_H - 4))
            if count:
                Sort(surface, letter, x + 3, y + 4)
            else:
                Text(surface, letter, x + 11, y + 10, (112, 74, 84), "big", 0.5)
            Text(surface, str(count), x + CELL_W - 5, y + 5, (255, 120, 100) if count == 0 else PAPER, align=1)
            Text(surface, f"${price}", x + CELL_W - 5, y + 16,
                 GOLD if run.money >= price else FADED, align=1)
            if need:
                short = count < need
                pygame.draw.rect(surface, RED if short else (44, 84, 62), (x + 1, y + 29, CELL_W - 4, 12))
                Text(surface, f"due {need}", x + CELL_W // 2 - 1, y + 31, WHITE if short else (170, 214, 170), align=0.5)

    def DrawNote(self, surface):
        Paper(surface, (0, 0, NOTE[2] - 4, NOTE[3] - 4))
        Text(surface, f"NIGHT {self.run.night}", 12, 9, FADED)
        Text(surface, self.info.title.upper(), 12, 21, RED_DARK, "big")
        y = TextBlock(surface, self.info.blurb, 12, 37, 200, PAPER_INK, lineHeight=10)
        pygame.draw.line(surface, PAPER_DARK, (12, y + 3), (208, y + 3))
        TextBlock(surface, self.info.note, 12, y + 9, 200, (74, 66, 110), lineHeight=10)

    def DrawBook(self, surface):
        run = self.run
        Paper(surface, (0, 0, BOOK[2] - 4, BOOK[3] - 4), (232, 222, 206))
        pygame.draw.rect(surface, RED_DARK, (0, 1, 7, BOOK[3] - 6))
        Text(surface, "APPOINTMENTS", 15, 9, RED_DARK)
        y = 23
        colors = {"hasty": (190, 92, 40), "polter": (118, 66, 170), "noble": (150, 100, 30)}
        tags = {"hasty": "hurried", "polter": "knocks", "noble": "pays x2"}
        names = [GUESTS[i] for i in run.guests[:run.booked]]
        for guest in names:
            Text(surface, guest.name, 15, y, PAPER_INK)
            Text(surface, tags.get(guest.kind, ""), 170, y, colors.get(guest.kind, FADED), align=1)
            pygame.draw.line(surface, (206, 192, 178), (15, y + 9), (170, y + 9))
            y += 12
        if run.HasNell():
            Text(surface, "Nell Quoin", 15, y, RED)
            Text(surface, "one last line", 170, y, RED, align=1)
            y += 12
        Text(surface, f"...and {len(run.guests) - run.booked} walk-ins", 15, y + 3, FADED)
        Text(surface, "RED = short for these guests", 15, 158, RED_DARK)

    def DrawUpgrades(self, surface):
        run = self.run
        WoodPanel(surface, (0, 0, SHOP[2], SHOP[3]), WOOD)
        Text(surface, "Press a LETTER to buy 3 of it", 8, 6, PAPER)
        Text(surface, "or a NUMBER for the shop:", 8, 17, PAPER)
        for i, upgrade in enumerate(UPGRADES):
            y = 30 + i * ROW
            owned = run.Has(upgrade.key)
            canBuy = run.money >= upgrade.price
            hover = self.foundry.hover == ("upgrade", upgrade)
            pygame.draw.rect(surface, GOLD if hover and not owned else INK, (4, y, SHOP[2] - 8, ROW - 2))
            pygame.draw.rect(surface, (54, 78, 66) if owned else WOOD_DARK, (5, y + 1, SHOP[2] - 10, ROW - 4))
            surface.blit(Icon(upgrade.key), (22, y + 5))
            Text(surface, str(i + 1), 9, y + 6, FADED if owned else GOLD, "big")
            Text(surface, upgrade.name, 47, y + 5, (190, 226, 190) if owned else WHITE if canBuy else PAPER_DARK)
            Text(surface, "yours" if owned else f"${upgrade.price}", SHOP[2] - 10, y + 5,
                 (170, 214, 170) if owned else GOLD if canBuy else (220, 110, 90), align=1)
            Text(surface, upgrade.text, 47, y + 16, (150, 184, 156) if owned else PAPER_DARK)

    def DrawOpen(self, surface):
        hover = self.foundry.hover == ("open", None)
        pygame.draw.rect(surface, INK, (0, 0, OPEN[2], OPEN[3]))
        pygame.draw.rect(surface, RED_DARK, (1, 1, OPEN[2] - 2, OPEN[3] - 2))
        pygame.draw.rect(surface, (226, 88, 64) if hover else RED, (1, 1, OPEN[2] - 2, OPEN[3] - 5))
        x = KeyCap(surface, "ENTER", 12, 8)
        if self.warned:
            Text(surface, "Short of letters marked RED.", x + 8, 5, WHITE)
            Text(surface, "ENTER again to open anyway.", x + 8, 16, WHITE)
        else:
            Text(surface, "OPEN THE SHOP", x + 8, 9, WHITE, "big")
