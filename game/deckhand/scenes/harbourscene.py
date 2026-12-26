"""Between fights: pick a prize, then one thing to do at the dock."""
import math

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.cards import Card
from game.deckhand.cardview import CARD_H, CARD_W, CardFace, DrawTip, TipLines, TIP_W
from game.deckhand.constants import *
from game.deckhand.core import ButtonSystem, Clock, DrawComponent, Fx, GameScene, Mouse, Wipe
from game.deckhand.deckgrid import DrawTile, GridRects
from game.deckhand.monsters import MONSTERS
from game.deckhand.run import Run
from game.deckhand.save import Save
from game.deckhand.systems.pausesystem import PauseSystem
from game.deckhand.systems.scenerysystem import ScenerySystem
from game.deckhand.tackle import TACKLE


class HarbourSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.stages = []
        self.stage = None
        self.buttons = []
        self.age = 0.0
        self.pickMode = None
        self.leaving = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.run = Run.current
        from game.deckhand.monsters import FIGHTS
        self.stages = list(FIGHTS[self.run.fight - 1]["prizes"])
        currentScene.CreateEntity("Harbour", [0, 0], [DrawComponent(self.Draw, ORDER_PANEL), DrawComponent(self.DrawTips, ORDER_TOP + 14)])
        self.boat = SpriteRenderer(gfx.SpriteFrames(f"boat_{self.run.captain}", 4)[0], drawOrder=ORDER_BOAT)
        self.boatEntity = currentScene.CreateEntity("Boat", [70, 74], [self.boat])
        self.Next()

    def _Clear(self):
        ButtonSystem.instance.Remove(self.buttons)
        self.buttons = []

    def Next(self):
        self._Clear()
        self.age = 0
        self.pickMode = None
        if not self.stages:
            self.stage = "done"
            from game.deckhand.scenes.battlescene import BattleScene
            Wipe.To(BattleScene)
            return
        self.stage = self.stages.pop(0)
        add = ButtonSystem.instance.Add
        if self.stage in ("fish", "rare"):
            self.offers = self.run.OfferFish(3, self.stage == "rare")
            for i, card in enumerate(self.offers):
                rect = (12 + i * 154, 66, 148, 168)
                self.buttons.append(add(rect, card.name, lambda c=card: self.TakeFish(c), draw=lambda t, b, c=card: self._DrawOffer(t, b, c), key=pygame.K_1 + i, sound=None))
            self.buttons.append(add((VIEW_W // 2 - 62, 244, 124, 19), "Skip: mend {heal}5", self.SkipFish, color=BLUE))
        elif self.stage == "tackle":
            self.offers = self.run.OfferTackle(3)
            if not self.offers:
                self.Next()
                return
            for i, id in enumerate(self.offers):
                rect = (12 + i * 154, 84, 148, 112)
                self.buttons.append(add(rect, id, lambda t=id: self.TakeTackle(t), draw=lambda t, b, k=id: self._DrawTackle(t, b, k), key=pygame.K_1 + i, sound=None))
        elif self.stage == "dock":
            self._DockButtons()

    def _DockButtons(self):
        run = self.run
        options = [
            ("heal", "Mend the hull", "Repair {heal}%d." % run.MendAmount() if run.hull < run.maxHull else "The hull is already sound.", self.Mend, run.hull < run.maxHull),
            ("star", "Fatten a fish", "Pick one fish. It grows stronger for good.", lambda: self.Pick("fatten"), any(self._CanFatten(c) for c in run.deck)),
            ("cast", "Release a fish", "Set one free. Fewer fish means better casts.", lambda: self.Pick("release"), len(run.deck) > 8),
        ]
        for i, (icon, title, text, action, ok) in enumerate(options):
            b = ButtonSystem.instance.Add((12 + i * 154, 100, 148, 84), title, action, key=pygame.K_1 + i,
                                          draw=lambda t, b, a=(icon, title, text): self._DrawOption(t, b, *a))
            b.disabled = not ok
            self.buttons.append(b)

    def _CanFatten(self, card):
        return not card.up and not card.species.junk

    # ---- choices
    def TakeFish(self, card):
        for _ in range(card.species.pack):
            self.run.deck.append(Card(card.id, card.up))
        Save.See(card.id)
        Audio.Play("land")
        Audio.Play("splash", .6)
        Fx.Splash(240, 2)
        Fx.Float(card.name + (" ×2" if card.species.pack > 1 else "") + " joins the pond!", 240, 60, YELLOW, 1, 1.6)
        self.Next()

    def SkipFish(self):
        self.run.hull = min(self.run.maxHull, self.run.hull + 5)
        Audio.Play("heal", .7)
        self.Next()

    def TakeTackle(self, id):
        self.run.GainTackle(id)
        Audio.Play("tackle")
        Fx.Burst(240, 130, 30, 130, (YELLOW, GOLD, CREAM), .7, 2)
        Fx.Float(TACKLE[id][0] + "!", 240, 60, YELLOW, 1, 1.6)
        self.Next()

    def Mend(self):
        n = self.run.MendAmount()
        self.run.hull += n
        Audio.Play("heal")
        Fx.Float("{heal}+%d" % n, 80, 40, PINK, 2, 1.4)
        self.Next()

    def Pick(self, mode):
        self._Clear()
        self.age = 0
        self.pickMode = mode
        order = sorted(self.run.deck, key=lambda c: (c.size, c.id, c.up))
        columns = 5
        for card, rect in zip(order, GridRects(len(order), columns, 56)):
            b = ButtonSystem.instance.Add(rect, card.name, lambda c=card: self.Picked(c), sound=None,
                                          draw=lambda t, b, c=card: DrawTile(t, b.rect, c, b.focused, b.disabled))
            b.card = card
            b.disabled = mode == "fatten" and not self._CanFatten(card)
            self.buttons.append(b)
        self.buttons.append(ButtonSystem.instance.Add((VIEW_W // 2 - 40, 246, 80, 19), "Back", self.Back, color=BLUE))

    def Back(self):
        self._Clear()
        self.pickMode = None
        self._DockButtons()

    def Picked(self, card):
        if self.pickMode == "fatten":
            card.up = True
            Audio.Play("tackle")
            Fx.Float(f"{card.name}!", 240, 60, LIME, 1, 1.6)
            Fx.Burst(Mouse.x, Mouse.y, 24, 100, (LIME, YELLOW, CREAM), .6, 2)
        else:
            self.run.deck.remove(card)
            Audio.Play("splash")
            Fx.Float(f"So long, {card.name}.", 240, 60, FOAM, 1, 1.6)
            Fx.Splash(240, 1.5)
        self.Next()

    # ---- drawing
    def Update(self, currentScene):
        self.age += Clock.dt
        self.boat.sprite = gfx.SpriteFrames(f"boat_{self.run.captain}", 4)[int(Clock.time * 3) % 4]
        self.boatEntity.position[1] = 74 + math.sin(Clock.time * 1.9) * 1.6

    TITLES = {"fish": ("Stock your pond", "Whatever you take swims under your boat from now on."),
              "rare": ("A fine haul", "Rarer fish from deeper water."),
              "tackle": ("New tackle", "Yours for the rest of the voyage."),
              "dock": ("At the dock", "Time for one job before the tide turns."),
              "fatten": ("Fatten which fish?", ""), "release": ("Release which fish?", ""), "done": ("Casting off...", "")}

    def Draw(self, target):
        gfx.Shade(target, (0, 0, VIEW_W, VIEW_H), 105)
        title, small = self.TITLES[self.pickMode or self.stage]
        slide = (1 - gfx.EaseOut(self.age * 4)) * 14
        gfx.Text(target, title, VIEW_W / 2, 22 - slide, YELLOW, .5, 2, outline=INK)
        gfx.Text(target, small, VIEW_W / 2, 42, CREAM, .5, shadow=INK)
        run = self.run
        target.blit(gfx.Icon("heal"), (6, 4))
        gfx.Text(target, f"{run.hull}/{run.maxHull}", 20, 6, CREAM, shadow=INK)
        target.blit(gfx.Icon("fish"), (60, 4))
        gfx.Text(target, str(len(run.deck)), 74, 6, CREAM, shadow=INK)
        for i, id in enumerate(run.tackle):
            target.blit(gfx.TackleIcon(id), (96 + i * 21, 0))
        gfx.Text(target, f"Next: {MONSTERS[run.monsterId].name}", VIEW_W - 6, 6, CREAM, 1, outline=INK)

    def _Slide(self, b):
        i = self.buttons.index(b) if b in self.buttons else 0
        return round((1 - gfx.EaseBack(self.age * 3.2 - i * .18)) * 40) if self.age < 1 else 0

    def _DrawOffer(self, target, b, card):
        r = b.rect.move(0, self._Slide(b) - round(b.hover * 3))
        gfx.Box(target, r, NAVY, YELLOW if b.focused else GREY)
        face = CardFace(card, True, b.focused)
        target.blit(face, (r.centerx - CARD_W // 2, r.y - 6))
        lines = TipLines(card)
        size = {1: "small: good bait", 2: "medium", 3: "big: shy of a bare hook", 4: "HUGE: only bites live bait", 0: "junk"}[card.size]
        y = r.y + 82
        gfx.Text(target, size, r.centerx, y, AQUA, .5)
        for line in lines:
            y += 11
            gfx.Text(target, line, r.centerx, y + 2, CREAM, .5)
        if card.species.pack > 1:
            gfx.Text(target, "You get two!", r.centerx, r.bottom - 12, YELLOW, .5)
        elif card.up:
            gfx.Text(target, "Already fattened!", r.centerx, r.bottom - 12, LIME, .5)
        elif card.species.rare:
            gfx.Text(target, ("", "Uncommon", "Rare")[card.species.rare], r.centerx, r.bottom - 12, (GREY, PINK, YELLOW)[card.species.rare], .5)

    def _DrawTackle(self, target, b, id):
        r = b.rect.move(0, self._Slide(b) - round(b.hover * 3))
        gfx.Box(target, r, NAVY, YELLOW if b.focused else GREY)
        icon = gfx.TackleIcon(id)
        big = _Double(id)
        target.blit(big, (r.centerx - big.get_width() // 2, r.y + 6))
        name, text = TACKLE[id]
        gfx.Text(target, name, r.centerx, r.y + 52, YELLOW, .5, shadow=INK)
        gfx.Paragraph(target, text, r.x + 8, r.y + 67, r.w - 16, CREAM, .5)

    def _DrawOption(self, target, b, icon, title, text):
        r = b.rect.move(0, self._Slide(b) - round(b.hover * 3))
        gfx.Box(target, r, INK if b.disabled else NAVY, SLATE if b.disabled else (YELLOW if b.focused else GREY))
        gfx.Text(target, "{%s}" % icon, r.centerx, r.y + 10, CREAM, .5, 2)
        gfx.Text(target, title, r.centerx, r.y + 36, GREY if b.disabled else YELLOW, .5, shadow=INK)
        gfx.Paragraph(target, text, r.x + 8, r.y + 52, r.w - 16, GREY if b.disabled else CREAM, .5)

    def DrawTips(self, target):
        if not self.pickMode:
            return
        for b in self.buttons:
            card = getattr(b, "card", None)
            if card and b.focused:
                shown, extra = card, None
                if self.pickMode == "fatten":
                    shown = Card(card.id, True)
                    before = Card(card.id).Text()
                    extra = "{#s}Now: " + before + "{#}"
                DrawTip(target, shown, b.rect.right + 4 if b.rect.right < 330 else b.rect.x - TIP_W - 4, b.rect.y - 10, extra)


_doubles = {}


def _Double(id):
    if id not in _doubles:
        icon = gfx.TackleIcon(id)
        _doubles[id] = pygame.transform.scale(icon, (icon.get_width() * 2, icon.get_height() * 2))
    return _doubles[id]


class HarbourScene(GameScene):
    keyboardMenus = True

    def __init__(self):
        from game.deckhand.scenes.battlescene import Restart, ToMenu
        super().__init__("Harbour", [PauseSystem(Restart, ToMenu), ScenerySystem(Run.current.fightInfo["zone"]), HarbourSystem()])

    def Init(self):
        super().Init()
        Audio.mood = 0
        Audio.Music("voyage")
