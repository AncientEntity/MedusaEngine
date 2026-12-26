"""Title screen, captain choice, fish log, how to play and options."""
import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from engine.input import Input
from game.arcade.launcher import OpenArcade
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.cards import SPECIES, Card
from game.deckhand.cardview import DrawTip, TIP_W
from game.deckhand.constants import *
from game.deckhand.core import ButtonSystem, Clock, DrawComponent, Fx, GameScene, Mouse, Wipe
from game.deckhand.deckgrid import DrawTile, GridRects
from game.deckhand.run import CAPTAINS, TIDES, Run
from game.deckhand.save import Save
from game.deckhand.systems.pausesystem import VolumeRows
from game.deckhand.systems.scenerysystem import ScenerySystem

TITLE = "DECKHAND"


class MenuSystem(EntitySystem):
    lastCaptain = "skip"
    lastTide = None

    def __init__(self):
        super().__init__([])
        self.page = None
        self.buttons = []
        self.age = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.captain = MenuSystem.lastCaptain if MenuSystem.lastCaptain in Save.data["captains"] else "skip"
        self.tide = min(Save.data["tide"], MenuSystem.lastTide if MenuSystem.lastTide is not None else 0)
        currentScene.CreateEntity("Menu", [0, 0], [DrawComponent(self.Draw, ORDER_PANEL), DrawComponent(self.DrawFish, ORDER_FISH), DrawComponent(self.DrawTips, ORDER_TOP + 14)])
        self.boat = SpriteRenderer(gfx.SpriteFrames(f"boat_{self.captain}", 4)[0], drawOrder=ORDER_BOAT)
        self.boatEntity = currentScene.CreateEntity("Boat", [96, 74], [self.boat])
        ids = ["sprat", "guppy", "shrimp", "mackerel", "puffer", "squid", "tuna", "turtle", "angler", "shark", "whale", "koi", "ray"]
        random.shuffle(ids)
        self.fish = [[id, random.uniform(0, VIEW_W), random.uniform(*SPECIES[id].band), random.choice((-1, 1)) * SPECIES[id].speed * .8, random.uniform(0, 4)] for id in ids[:9]]
        self.Show("main")

    def Show(self, page):
        system = ButtonSystem.instance
        system.Remove(self.buttons)
        self.page, self.age = page, 0
        add = system.Add
        if page == "main":
            x, w = VIEW_W // 2 - 62, 124
            self.buttons = [add((x, 118 + i * 25, w, 21), label, action, color=color) for i, (label, action, color) in enumerate((
                ("Set sail", lambda: self.Show("captain"), CORAL), ("How to play", lambda: self.Show("how"), TEAL),
                ("Fish log", lambda: self.Show("log"), TEAL), ("Options", lambda: self.Show("options"), TEAL), ("All games", lambda: OpenArcade(self.game), BLUE)))]
            if not Save.data["hints"]:
                self.buttons[0].onClick = self.Sail     # A first visit goes straight to sea.
            system.focus = self.buttons[0]
            return
        back = add((8, 244, 60, 19), "Back", lambda: self.Show("main"), color=BLUE, key=pygame.K_ESCAPE)
        self.buttons = [back]
        if page == "captain":
            for i, id in enumerate(CAPTAINS):
                b = add((12 + i * 154, 58, 148, 130), id, lambda c=id: self.Choose(c), draw=lambda t, b, c=id: self._DrawCaptain(t, b, c))
                b.disabled = id not in Save.data["captains"]
                self.buttons.append(b)
            if Save.data["tide"]:
                self.buttons.append(add((92, 200, 17, 17), "<", lambda: self.Tide(-1)))
                self.buttons.append(add((371, 200, 17, 17), ">", lambda: self.Tide(1)))
            self.buttons.append(add((VIEW_W // 2 - 62, 238, 124, 24), "Cast off!", self.Sail, color=CORAL))
        elif page == "options":
            self.buttons += VolumeRows(add, VIEW_W // 2 - 68, 100, LAYER_GAME)
            self.buttons.append(add((VIEW_W // 2 - 62, 154, 124, 19), "Replay tutorial", self.ResetTutorial))
        elif page == "log":
            self.logCards = [Card(id) for id in SPECIES if id not in ("hunter",)]
            self.logCards.sort(key=lambda c: (c.size or 9, c.species.rare or 0))
            for card, rect in zip(self.logCards, GridRects(len(self.logCards), 5, 54)):
                b = add(rect, card.name, lambda: None, sound=None, draw=lambda t, b, c=card: DrawTile(t, b.rect, c, b.focused, False, c.id in Save.data["seen"]))
                b.card = card
                self.buttons.append(b)

    def Choose(self, captain):
        self.captain = captain
        Fx.Splash(96, 1.4)
        Audio.Play("splash", .5)

    def Tide(self, step):
        self.tide = max(0, min(Save.data["tide"], self.tide + step))

    def ResetTutorial(self):
        Save.data["hints"] = []
        Save.Write()
        Fx.Float("The next voyage explains itself again.", 240, 190, FOAM, 1, 1.8)

    def Sail(self):
        from game.deckhand.scenes.battlescene import BattleScene
        MenuSystem.lastCaptain, MenuSystem.lastTide = self.captain, self.tide
        Run.current = Run(self.captain, self.tide)
        Audio.Play("horn", .8)
        Wipe.To(BattleScene)

    # ----------------------------------------------------------------
    def Update(self, currentScene):
        dt = Clock.dt
        self.age += dt
        self.boat.sprite = gfx.SpriteFrames(f"boat_{self.captain}", 4)[int(Clock.time * 3) % 4]
        self.boat.enabled = self.page in ("main", "options")
        self.boatEntity.position[1] = 74 + math.sin(Clock.time * 1.9) * 1.6
        for f in self.fish:
            f[1] += f[3] * dt
            f[4] += dt * (3 + abs(f[3]) * .12)
            if f[1] < -60 or f[1] > VIEW_W + 60:
                f[3] = -f[3]
                f[1] = max(-59, min(VIEW_W + 59, f[1]))
        if random.random() < dt * 2:
            Fx.Bubble(random.uniform(0, VIEW_W), random.uniform(150, 240))

    def DrawFish(self, target):
        for id, x, y, vx, phase in self.fish:
            image = gfx.Frames(f"fish/{id}", 4, vx < 0)[int(phase) % 4]
            target.blit(image, (x - image.get_width() / 2, y + math.sin(phase * .4) * 3 - image.get_height() / 2))

    def Draw(self, target):
        if self.page == "main":
            for i, ch in enumerate(TITLE):
                drop = gfx.EaseBack(self.age * 2.4 - i * .09)
                x = VIEW_W / 2 + 32 + (i - 3.5) * 33
                y = 34 + math.sin(Clock.time * 2 + i * .7) * 2.5 - (1 - drop) * 70
                gfx.Text(target, ch, x + 2, y + 3, INK, .5, 6, outline=INK)
                gfx.Text(target, ch, x, y, CREAM if i < 4 else YELLOW, .5, 6, outline=INK)
            gfx.Text(target, "Your deck is alive. Fish for your hand.", VIEW_W / 2 + 32, 92, CREAM, .5, outline=INK)
            if Save.data["best"]:
                gfx.Text(target, f"Best {max(Save.data['best'].values())}   Wins {Save.data['wins']}   Feast ×{Save.data['bestChain']}", VIEW_W / 2, 252, FOAM, .5, outline=INK)
            return
        gfx.Shade(target, (0, 0, VIEW_W, VIEW_H), 130)
        title = {"captain": "Choose your captain", "options": "Options", "how": "How to play", "log": "Fish log"}[self.page]
        gfx.Text(target, title, VIEW_W / 2, 18, YELLOW, .5, 2, outline=INK)
        if self.page == "captain":
            gfx.Text(target, CAPTAINS[self.captain].text, VIEW_W / 2, 41, CREAM, .5, shadow=INK)
            if Save.data["tide"]:
                gfx.Box(target, (112, 194, 256, 30), INK, AQUA)
                gfx.Text(target, f"Tide {self.tide}", VIEW_W / 2, 199, AQUA, .5)
                gfx.Text(target, TIDES[self.tide], VIEW_W / 2, 211, CREAM, .5)
            else:
                gfx.Text(target, "Win a voyage to unlock stronger tides.", VIEW_W / 2, 206, GREY, .5, shadow=INK)
        elif self.page == "options":
            gfx.Box(target, (VIEW_W // 2 - 90, 78, 180, 108), NAVY, CREAM)
        elif self.page == "log":
            known = sum(c.id in Save.data["seen"] for c in self.logCards)
            gfx.Text(target, f"{known} of {len(self.logCards)} found", VIEW_W / 2, 40, CREAM, .5, shadow=INK)
        elif self.page == "how":
            self._DrawHow(target)

    def _DrawCaptain(self, target, b, id):
        spec = CAPTAINS[id]
        chosen = id == self.captain
        r = b.rect.move(0, -round(b.hover * 2))
        gfx.Box(target, r, INK if b.disabled else (DEEP if chosen else NAVY), YELLOW if chosen or b.focused else (SLATE if b.disabled else GREY))
        image = gfx.Frames(f"boat_{id}", 4, style="shade" if b.disabled else None)[int(Clock.time * 3) % 4]
        target.blit(image, (r.centerx - image.get_width() // 2, r.y + 2))
        if b.disabled:
            target.blit(gfx.Icon("lock"), (r.centerx - 5, r.y + 42))
            gfx.Text(target, "???", r.centerx, r.y + 76, GREY, .5)
            gfx.Paragraph(target, spec.unlock, r.x + 8, r.y + 92, r.w - 16, GREY, .5)
            return
        gfx.Text(target, spec.name, r.centerx, r.y + 76, YELLOW if chosen else CREAM, .5, shadow=INK)
        gfx.Text(target, "{heal}%d   {fish}%d" % (spec.hull, sum(spec.deck.values())), r.centerx, r.y + 90, CREAM, .5)
        x = r.centerx - sum(min(24, gfx.Frames(f"fish/{f}", 4)[0].get_width()) + 1 for f in list(spec.deck)[:6]) // 2
        for f in list(spec.deck)[:6]:
            im = gfx.Frames(f"fish/{f}", 4)[0]
            im = im.subsurface((max(0, im.get_width() - 24), 0, min(24, im.get_width()), im.get_height()))
            target.blit(im, (x, r.y + 114 - im.get_height() // 2))
            x += im.get_width() + 1
        if chosen:
            gfx.Text(target, ">", r.x + 8, r.y + 76, YELLOW)
            gfx.Text(target, "<", r.right - 12, r.y + 76, YELLOW)

    def _DrawHow(self, target):
        t = Clock.time
        cols = (("1. Fish", "Your cards swim under the boat. You get 3 casts a turn. Hold to sink, let go to reel, steer with the mouse."),
                ("2. Feed", "A bigger fish swallows what's on your hook. Land it and throw the lot for the price of one. Huge fish ONLY bite bait."),
                ("3. Throw", "Click fish to throw them. {dmg}hurts, {block}protects this turn. Each costs {energy}. Then the monster does what it showed you."))
        for i, (head, text) in enumerate(cols):
            x = 12 + i * 154
            gfx.Box(target, (x, 44, 148, 150), NAVY, CREAM)
            pygame.draw.rect(target, DEEP, (x + 6, 50, 136, 48))
            gfx.Text(target, head, x + 74, 104, YELLOW, .5, shadow=INK)
            gfx.Paragraph(target, text, x + 8, 118, 134, CREAM, .5)
        # Three small moving pictures
        k = (t % 3) / 3
        hy = 52 + 34 * (1 - abs(k * 2 - 1))
        pygame.draw.line(target, CREAM, (86, 50), (86, hy))
        target.blit(gfx.Image("hook"), (81, hy))
        fishX = 60 if k < .5 else 78
        im = gfx.Frames("fish/mackerel", 4)[int(t * 6) % 4]
        target.blit(im, (52, 78) if k < .5 else (62, hy + 2))
        k = (t % 2.6) / 2.6
        small, big = gfx.Frames("fish/sprat", 4)[int(t * 8) % 4], gfx.Frames("fish/tuna", 4)[int(t * 6) % 4]
        pygame.draw.line(target, CREAM, (260, 50), (260, 68))
        if k < .5:
            target.blit(small, (242, 66))
        target.blit(big, (172 + min(.5, k) * 80, 60))
        if .5 <= k < .8:
            gfx.Text(target, "GULP!", 278, 54, YELLOW, .5, outline=INK)
        k = (t % 1.6) / 1.6
        gull = gfx.Frames("monsters/gull", 5)[int(t * 5) % 4].subsurface((0, 5, 70, 46))
        target.blit(gull, (394, 52))
        if k < .7:
            q = k / .7
            image = pygame.transform.rotate(gfx.Frames("fish/sprat", 4)[0], -int(q * 12) * 30)
            target.blit(image, (326 + q * 74, 80 - math.sin(q * 3.14) * 26))
        gfx.Box(target, (12, 200, 456, 38), INK, AQUA)
        gfx.Text(target, "Mouse: aim and steer     Hold left click or Space: sink     A/D or arrows: steer", VIEW_W / 2, 207, CREAM, .5)
        gfx.Text(target, "1-6 or click: throw a fish     E: next phase     Esc: pause", VIEW_W / 2, 222, CREAM, .5)

    def DrawTips(self, target):
        if self.page != "log":
            return
        for b in self.buttons:
            card = getattr(b, "card", None)
            if card and b.focused and card.id in Save.data["seen"]:
                extra = None
                if not card.species.junk:
                    extra = "{#g}Fattened: " + Card(card.id, True).Text() + "{#}"
                DrawTip(target, card, b.rect.right + 4 if b.rect.right < 330 else b.rect.x - TIP_W - 4, b.rect.y - 10, extra)


class MenuScene(GameScene):
    keyboardMenus = True

    def __init__(self):
        super().__init__("Menu", [ScenerySystem("dusk"), MenuSystem()])

    def Init(self):
        super().Init()
        Audio.Preload()
        Audio.mood = 0
        Audio.Music("menu")
