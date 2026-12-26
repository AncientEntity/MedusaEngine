import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.constants import ALIGN_TOPLEFT
from engine.input import Input
from game.leadthemhome.assets import PlaySound, sheet
from game.leadthemhome.constants import BONE, EMBER, FOAM, INK, LAMP, ORDER_BUTTON_TEXT, ORDER_SEA, ORDER_TEXT
from game.leadthemhome.datatypes.pixelfont import WrapText
from game.leadthemhome.prefabs.uiprefabs import CreateButton, CreateCanvas, CreateText, DeleteUI
from game.leadthemhome.runstate import UPGRADES
from game.leadthemhome.scenes.seascene import BaseScene
from game.leadthemhome.systems.clocksystem import GameClock


class LogScene(BaseScene):
    """Between nights: pick an upgrade, then read what the keeper wrote."""
    def __init__(self):
        super().__init__()
        self.name = "Log"
        self._page = []
        self._text = ""
        self._shown = 0.0
        self._writing = None
        self._typeTimer = 0.0
        self._chosen = False

    def Build(self):
        self.soundtrack.Set(music_base=0.55, music_melody=0.25, sea=0.35)
        CreateCanvas(self, self.DrawBackground, ORDER_SEA)
        if self.run.night > 1 and not self.run.longNight and self.run.Offer(1):
            self.ShowUpgrades()
        else:
            self.ShowLog()

    def DrawBackground(self, target):
        target.fill(INK)
        glow = 0.9 + 0.1 * (GameClock.time * 7 % 1 > 0.5)  # Candlelight
        for i, color in enumerate(((17, 19, 36), (22, 24, 42), (29, 29, 47))):
            size = (430 - i * 120) * (1 + 0.01 * glow)
            rect = pygame.Rect(0, 0, size, size * 0.66)
            rect.center = (200, 120)
            pygame.draw.ellipse(target, color, rect)
        if self._writing:
            self.DrawPaper(target)

    @staticmethod
    def DrawPaper(target):
        page = pygame.Rect(66, 14, 268, 160)
        pygame.draw.rect(target, (8, 9, 20), page.move(3, 4))
        pygame.draw.rect(target, (120, 98, 78), page.move(1, 2))
        pygame.draw.rect(target, (222, 206, 170), page)
        pygame.draw.rect(target, (204, 184, 146), (page.x, page.y, 9, page.h))
        pygame.draw.line(target, (190, 110, 96), (page.x + 9, page.y), (page.x + 9, page.bottom - 1))
        for y in range(page.y + 21, page.bottom - 4, 10):
            pygame.draw.line(target, (205, 190, 156), (page.x + 12, y), (page.right - 4, y))
        for x, y, w in ((280, 130, 26), (290, 138, 18)):  # Where the mug was
            pygame.draw.ellipse(target, (208, 186, 146), (x, y, w, w * 0.8), 1)

    # ---------------------------------------- Upgrades
    def ShowUpgrades(self):
        run = self.run
        tally = f"{run.homeTonight} ships home    {run.wrecksTonight} lost    {run.burnedTonight} burned"
        self._page = [CreateText(self, "DAWN", (0, -104), LAMP, 16),
                      CreateText(self, tally, (0, -86), FOAM),
                      CreateText(self, "The crews left something on the jetty. Take one.", (0, -70), BONE)]
        for i, upgrade in enumerate(run.Offer(3)):
            self.CreateCard(upgrade, (i - 1) * 118, 12)

    def CreateCard(self, upgrade, x, y):
        name, description = UPGRADES[upgrade]
        icon = SpriteRenderer(sheet["icon_" + upgrade], ORDER_BUTTON_TEXT, True)
        icon.sprite.SetScale((2, 2))
        active = upgrade in ("bell", "flare")
        self._page += [
            CreateButton(self, name, (x, y), lambda: self.Choose(upgrade), "card", "upgrade"),
            self.CreateEntity("Icon", [x, y - 28], [icon]),
            CreateText(self, name, (x, y + 8), EMBER if active else LAMP, drawOrder=ORDER_BUTTON_TEXT),
            CreateText(self, WrapText(description, 92), (x - 45, y + 20), align=ALIGN_TOPLEFT, drawOrder=ORDER_BUTTON_TEXT),
        ]

    def Choose(self, upgrade):
        if self._chosen:
            return
        self._chosen = True
        self.run.Take(upgrade)
        self.ShowLog()

    # ---------------------------------------- The log
    def ShowLog(self):
        DeleteUI(self, self._page)
        config = self.run.Config()
        self._text = WrapText(config["log"], 236)
        self._shown = 0.0
        self._writing = CreateText(self, "", (-119, -96), (60, 44, 52), align=ALIGN_TOPLEFT, shadow=False)
        self._page = [self._writing, CreateButton(self, "Light the lamp", (0, 88), self.Begin, color=LAMP)]
        if config.get("hint"):
            self._page.append(CreateText(self, config["hint"], (0, 68), EMBER, drawOrder=ORDER_TEXT))

    def Begin(self):
        from game.leadthemhome.scenes.nightscene import NightScene
        self.fade.GoTo(NightScene)

    def Update(self):
        super().Update()
        if not self._writing or self._shown >= len(self._text):
            return
        from engine.components.rendering.textrenderer import TextRenderer
        before = int(self._shown)
        self._shown += GameClock.rawDt * (400 if Input.KeyPressed(pygame.K_SPACE) else 48)
        self._writing.GetComponent(TextRenderer).SetText(self._text[:int(self._shown)])
        self._typeTimer -= GameClock.rawDt
        if self._typeTimer <= 0 and self._text[before:int(self._shown)].strip():
            self._typeTimer = 0.07
            PlaySound(self, "type", 0.35)
