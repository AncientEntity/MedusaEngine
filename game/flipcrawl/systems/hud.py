"""The two side panels. Each is redrawn only when something on it changes."""
import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.flipcrawl import assets, pixelfont
from game.flipcrawl.monsters import KINDS
from game.flipcrawl.relics import RELICS, HEROES
from game.flipcrawl.rooms import ACT_NAMES, ROOMS_PER_ACT
from game.flipcrawl.settings import *
from game.flipcrawl.systems.camera import MousePosition
from game.flipcrawl.systems.director import ItemInfo


def TimeText(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.heartShake = 0.0
        self.newHero = None
        self._left = None
        self._right = None
        self._leftKey = None
        self._rightKey = None
        self._shownScore = 0
        self._foe = None
        self._foesMet = []
        self._foeAge = 0.0

    def OnEnable(self, currentScene : Scene):
        offset = TABLE_W / 2 + PANEL_W / 2
        self._left = SpriteRenderer(assets.Picture("panel"), ORDER_PANEL, screenSpace=True)
        self._right = SpriteRenderer(assets.Picture("panel"), ORDER_PANEL, screenSpace=True)
        currentScene.CreateEntity("LeftPanel", [-offset, 0], [self._left])
        currentScene.CreateEntity("RightPanel", [offset, 0], [self._right])

    def ShowFoe(self, kindName):
        """Introduces a monster the first time it appears."""
        if kindName not in self._foesMet:
            self._foesMet.append(kindName)
            self._foe = kindName
            self._foeAge = 0.0

    def Update(self, currentScene : Scene):
        scene = currentScene
        run = scene.run
        self.heartShake = max(0, self.heartShake - scene.clock.dt)
        self._foeAge += scene.clock.dt
        gap = run.score - self._shownScore
        self._shownScore += gap if abs(gap) < 7 else int(gap * 0.2)

        low = run.hearts == 1 and scene.clock.time * 3 % 1 < 0.5
        foes = sum(1 for m in scene.turns.monsters if m.kindName not in ("bolt", "orb"))
        shake = int(self.heartShake * 40) % 3 - 1 if self.heartShake > 0 else 0
        turnLit = scene.turns.turnFlash > 0
        key = (run.hearts, run.maxHearts, run.gold, self._shownScore, run.nudges, run.turns, run.room.Number(), low,
               foes, shake, turnLit, len(scene.director.waves), run.room.kind, run.MaxNudges(), run.power,
               run.turns % 4 if run.Has("hourglass") else 0, run.phoenixUsed)
        if key != self._leftKey:
            self._leftKey = key
            self._DrawLeft(scene, low, foes, shake, turnLit)

        prizes = tuple((p.item, p.price, run.gold >= p.price) for p in scene.director.pedestals)
        hovered = self._HoveredRelic(run) if not prizes else None
        key = (prizes, tuple(run.relics), hovered, self._foe, self._foeAge < 0.4)
        if key != self._rightKey:
            self._rightKey = key
            if prizes:
                self._DrawPrizes(scene, prizes)
            else:
                self._DrawRight(run, hovered)

    @staticmethod
    def _Blank():
        return assets.Surface("panel").copy()

    def _DrawLeft(self, scene, low, foes, shake, turnLit):
        run = scene.run
        s = self._Blank()
        room = run.room
        for i, word in enumerate(ACT_NAMES[room.act].split(" ")):
            pixelfont.Write(s, word, 44, 9 + i * 10, Pal.GOLD, 0.5)
        # Progress through the act: five steps, the last a boss
        for step in range(ROOMS_PER_ACT):
            x = 13 + step * 14
            color = Pal.GOLD if step < room.step else Pal.WHITE if step == room.step else Pal.DUSK
            s.fill(Pal.BLACK, (x - 1, 31, 9, 9))
            s.fill(color, (x, 32, 7, 7))
            if step == ROOMS_PER_ACT - 1:
                s.fill(Pal.RED if step >= room.step else Pal.GOLD, (x + 2, 34, 3, 3))
        self._Rule(s, 46)

        full, empty = assets.Surface("ui_heart"), assets.Surface("ui_heart_empty")
        for i in range(run.maxHearts):
            x, y = 9 + i % 7 * 10, 52 + i // 7 * 10
            if i < run.hearts and not (low and i == 0):
                s.blit(full, (x + shake, y))
            else:
                s.blit(empty, (x + 1, y + 1))
        if run.maxHearts <= 7:              # A second row of hearts takes the name's place
            pixelfont.Write(s, HEROES[run.hero]["name"], 9, 66, Pal.FOG)
        pixelfont.Write(s, f"Damage {run.power}", 9, 76, Pal.FOG)

        s.blit(assets.Surface("ui_coin"), (9, 92))
        pixelfont.Write(s, str(run.gold), 21, 93, Pal.GOLD)
        pixelfont.Write(s, "Nudge", 9, 107, Pal.SKY)
        for i in range(run.MaxNudges()):
            image = assets.Surface("ui_nudge" if i < run.nudges else "ui_nudge_empty")
            s.blit(image, (41 + i * 8, 106 if i < run.nudges else 107))
        self._Rule(s, 121)

        pixelfont.Write(s, "TURN", 44, 127, Pal.WHITE if turnLit else Pal.STONE, 0.5)
        pixelfont.Write(s, str(run.turns), 44, 138, Pal.RED if turnLit else Pal.BONE, 0.5, 2)
        if run.Has("hourglass"):
            for i in range(4):
                s.fill(Pal.SKY if i < run.turns % 4 else Pal.DUSK, (30 + i * 8, 157, 5, 3))
        self._Rule(s, 164)

        if room.kind == "boss":
            pixelfont.Write(s, "BOSS", 44, 171, Pal.RED, 0.5)
        elif room.IsFight():
            pixelfont.Write(s, f"Foes  {foes}", 9, 171, Pal.BONE)
            waves = len(scene.director.waves)
            if waves:
                pixelfont.Write(s, f"+{waves} wave{'s' if waves > 1 else ''}", 9, 181, Pal.ORANGE)
        else:
            pixelfont.Write(s, "Safe room", 44, 171, Pal.TEAL, 0.5)
        self._Rule(s, 195)

        pixelfont.Write(s, "SCORE", 44, 201, Pal.STONE, 0.5)
        pixelfont.Write(s, f"{self._shownScore:,}", 44, 212, Pal.WHITE, 0.5)
        self._Rule(s, 226)
        rows = (("A", "D", "swing"), ("W", "", "nudge"), ("Esc", "", "pause"))
        for i, (a, b, text) in enumerate(rows):
            x = 9 + self._Key(s, a, 9, 233 + i * 15)
            if b:
                x += self._Key(s, b, x, 233 + i * 15)
            pixelfont.Write(s, text, x + 3, 235 + i * 15, Pal.STONE)
        if run.curse:
            pixelfont.Write(s, f"CURSE {run.curse}", 44, 300, Pal.PINK, 0.5)
        self._left.SetSprite(s)

    @staticmethod
    def _Key(s, text, x, y):
        width = pixelfont.Width(text) + 6
        s.fill(Pal.BLACK, (x, y, width, 13))
        s.fill(Pal.SLATE, (x + 1, y + 1, width - 2, 11))
        s.fill(Pal.DUSK, (x + 1, y + 10, width - 2, 2))
        pixelfont.Write(s, text, x + 3, y + 2, Pal.WHITE, shadow=None)
        return width + 2

    @staticmethod
    def _Rule(s, y):
        s.fill(Pal.BLACK, (8, y, PANEL_W - 16, 2))
        s.fill(Pal.DUSK, (8, y + 1, PANEL_W - 16, 1))

    @staticmethod
    def _RelicCell(index):
        return 9 + index % 4 * 18, 21 + index // 4 * 18

    def _HoveredRelic(self, run):
        x, y = MousePosition()
        x -= VIEW_W - PANEL_W
        for index, relic in enumerate(run.relics):
            left, top = self._RelicCell(index)
            if left <= x < left + 17 and top <= y < top + 17:
                return relic
        return None

    def _DrawRight(self, run, hovered):
        s = self._Blank()
        pixelfont.Write(s, "RELICS", 44, 9, Pal.GOLD, 0.5)
        shown = hovered or (run.relics[-1] if run.relics else None)
        for index, relic in enumerate(run.relics[:20]):
            x, y = self._RelicCell(index)
            s.fill(Pal.GOLD if relic == shown else Pal.BLACK, (x, y, 17, 17))
            s.fill(Pal.DUSK, (x + 1, y + 1, 15, 15))
            style = "dim" if relic == "phoenix" and run.phoenixUsed else None
            s.blit(assets.Icon(relic, style).GetSprite(), (x, y))
        rows = (len(run.relics) + 3) // 4
        y = 24 + max(1, rows) * 18
        if shown:
            y = self._Paragraph(s, RELICS[shown][0], y, Pal.WHITE)
            self._Paragraph(s, RELICS[shown][1], y, Pal.FOG)
        else:
            self._Paragraph(s, "None yet. Clear the room!", 24, Pal.STONE)
        if self._foe and rows < 5:
            kind = KINDS[self._foe]
            top = 196
            self._Rule(s, top - 8)
            fresh = self._foeAge < 0.4
            s.fill(Pal.WHITE if fresh else Pal.BLACK, (34, top, 20, 20))
            s.fill(Pal.DUSK, (35, top + 1, 18, 18))
            s.blit(assets.Monster(self._foe, 0).GetSprite(), (36, top + 2))
            pixelfont.Write(s, kind.name.upper(), 44, top + 24, Pal.ORANGE, 0.5)
            pixelfont.Write(s, f"{kind.hp} health", 44, top + 34, Pal.RED, 0.5)
            self._Paragraph(s, kind.text, top + 46, Pal.FOG)
        self._right.SetSprite(s)

    def _DrawPrizes(self, scene, prizes):
        s = self._Blank()
        buying = any(price for _, price, _ in prizes)
        pixelfont.Write(s, "FOR SALE" if buying else "PICK ONE", 44, 8, Pal.GOLD, 0.5)
        step = 76 if len(prizes) > 3 else 98
        for i, (item, price, afford) in enumerate(prizes):
            top = 20 + i * step
            name, text, icon = ItemInfo(item)
            s.fill(Pal.BLACK, (5, top, 78, step - 4))
            s.fill(Pal.INK, (6, top + 1, 76, step - 6))
            s.blit(assets.Icon(icon).GetSprite(), (7, top + 2))
            if price:
                pixelfont.Write(s, f"{price}g", 80, top + 6, Pal.GOLD if afford else Pal.RED, 1)
            elif item in RELICS and RELICS[item][2]:
                pixelfont.Write(s, "RARE", 80, top + 6, Pal.PINK, 1)
            y = self._Paragraph(s, name, top + 19, Pal.WHITE)
            self._Paragraph(s, text, y, Pal.FOG)
        self._right.SetSprite(s)

    @staticmethod
    def _Paragraph(s, text, y, color):
        for line in pixelfont.Wrap(text, 73):
            pixelfont.Write(s, line, 9, y, color)
            y += 9
        return y + 1
