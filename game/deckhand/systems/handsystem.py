"""The bucket: your hand of caught fish, along the bottom of the screen. Also draws fish in the air and the battle HUD."""
import math

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.cardview import CARD_H, CARD_W, CardFace, DrawTip
from game.deckhand.constants import *
from game.deckhand.core import ButtonSystem, Clock, DrawComponent, Fx, Mouse, Wipe
from game.deckhand.monsters import FIGHTS
from game.deckhand.run import Run
from game.deckhand.save import Save
from game.deckhand.tackle import TACKLE

NUMBER_KEYS = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6]


class HandSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.places = {}        # id(card) : [x, y] on screen, eased towards where it belongs
        self.hover = None
        self.lift = 0.0         # 0 tucked away while fishing, 1 raised for throwing
        self.fishTip = None
        self.tipDelay = 0.0
        self.shake = {}

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.hand = self
        currentScene.CreateEntity("Hand", [0, 0], [DrawComponent(self.DrawDim, ORDER_DARK + 1), DrawComponent(self.Draw, ORDER_HAND), DrawComponent(self.DrawAir, ORDER_AIR),
                                                   DrawComponent(self.DrawHud, ORDER_HUD), DrawComponent(self.DrawOver, ORDER_TOP + 1)])
        self.button = ButtonSystem.instance.Add((399, 246, 76, 19), self._ButtonLabel, self._ButtonPressed, key=pygame.K_e)

    def _ButtonLabel(self):
        return "Throw [E]" if self.scene.battle.phase in ("fish", "intro") else "End turn [E]"

    def _ButtonPressed(self):
        battle = self.scene.battle
        if battle.phase == "fish":
            battle.StartThrowing()
        elif battle.phase == "throw":
            if battle.throwAge > .6:       # A double click on Throw shouldn't end the turn
                battle.EndTurn()

    def SlotPosition(self, index, count):
        gap = 66 if count <= 5 else 55
        return VIEW_W / 2 - 11 + (index - (count - 1) / 2) * gap, VIEW_H - 48

    def PositionOf(self, card):
        return tuple(self.places.get(id(card), (VIEW_W / 2, 230)))

    def Added(self, card):
        x, _ = self.SlotPosition(len(self.scene.battle.hand) - 1, len(self.scene.battle.hand))
        self.places[id(card)] = [x, VIEW_H + 30]

    def Update(self, currentScene):
        battle, hook = currentScene.battle, currentScene.hook
        hand = battle.hand
        raised = battle.phase == "throw"
        self.lift += ((1 if raised else 0) - self.lift) * min(1, Clock.raw * 9)
        self.button.disabled = not ((battle.phase == "fish" and hook.state == "idle") or (battle.phase == "throw" and not battle.queue and not battle.flights))
        done = battle.phase == "throw" and not any(battle.CanThrow(c) for c in hand)
        self.button.color = CORAL if done and Clock.rawTime % .8 < .4 else (TEAL if battle.phase == "throw" else BLUE)
        if Clock.paused:
            return
        self.hover = None
        top = VIEW_H - 92 if raised else VIEW_H - 26
        if Mouse.y > top and hook.state == "idle" and battle.phase in ("fish", "throw") and not Wipe.busy:
            for card in hand:
                x, _ = self.places.get(id(card), (0, 0))
                if abs(Mouse.x - x) < 31 and (self.hover is None or abs(Mouse.x - x) < abs(Mouse.x - self.places[id(self.hover)][0])):
                    self.hover = card
        for i, card in enumerate(hand):
            x, y = self.SlotPosition(i, len(hand))
            y += (1 - self.lift) * 63
            if card is self.hover:
                y = VIEW_H - 62 if raised else VIEW_H - 48
            place = self.places.setdefault(id(card), [x, VIEW_H + 30])
            ease = min(1, Clock.raw * 14)
            place[0] += (x - place[0]) * ease
            place[1] += (y - place[1]) * ease
        if raised and Clock.dt >= 0:
            pick = None
            if Mouse.down and self.hover:
                pick = self.hover
            for i, key in enumerate(NUMBER_KEYS):
                if Input.KeyDown(key) and i < len(hand):
                    pick = hand[i]
            if pick:
                place = self.PositionOf(pick)
                if not battle.CanThrow(pick):
                    self.shake[id(pick)] = .3
                battle.Throw(pick, (place[0], place[1] - 20))
                self.hover = None
        for key in list(self.shake):
            self.shake[key] -= Clock.raw
            if self.shake[key] <= 0:
                del self.shake[key]
        # Look at a fish in the water before casting for it
        fish = None
        if battle.phase in ("fish", "throw") and hook.state == "idle" and not self.hover and Mouse.y > SURFACE_Y and not Mouse.held and not Input.KeyPressed(pygame.K_SPACE):
            fish = currentScene.pond.FishAt(Mouse.x, Mouse.y)
        if fish and self.fishTip is fish:
            self.tipDelay += Clock.raw
        elif fish or self.tipDelay <= 0 or not self.fishTip:
            self.fishTip, self.tipDelay = fish, 0
        else:
            self.tipDelay = 0

    # ---------------------------------------------------------------- drawing
    def DrawDim(self, target):
        """The water darkens a little while the cards are up."""
        if self.lift > .02:
            gfx.Shade(target, (0, SURFACE_Y + 6, VIEW_W, VIEW_H - SURFACE_Y - 6), self.lift * 110)

    def Draw(self, target):
        battle = self.scene.battle
        for card in battle.hand:
            if card is not self.hover:
                self._Card(target, card, battle)
        if self.hover in battle.hand:
            self._Card(target, self.hover, battle)

    def _Card(self, target, card, battle):
        x, y = self.places.get(id(card), (0, 400))
        if id(card) in self.shake:
            x += math.sin(self.shake[id(card)] * 60) * 4
        usable = battle.phase != "throw" or battle.CanThrow(card)
        target.blit(CardFace(card, usable, card is self.hover), (round(x - CARD_W / 2), round(y - CARD_H / 2)))

    def DrawAir(self, target):
        """Thrown fish, and catches on their way into the bucket."""
        for f in self.scene.battle.flights:
            t = min(1, f.t)
            x = gfx.Lerp(f.start[0], f.end[0], t)
            y = gfx.Lerp(f.start[1], f.end[1], t) - math.sin(t * math.pi) * f.height
            image = gfx.Frames(f"fish/{f.card.id}", 4)[int(t * 12) % 4]
            angle = -int(t * f.spin / 30) * 30
            if angle % 360:
                image = pygame.transform.rotate(image, angle)
            target.blit(image, (x - image.get_width() / 2, y - image.get_height() / 2))
            if f.card.belly:
                gfx.Text(target, f"×{len(f.card.belly) + 1}", x + 10, y - 16, YELLOW, outline=INK, scale=2)

    def _Pips(self, target, icon, left, total, x, y):
        for i in range(max(left, total)):
            image = gfx.Icon(icon)
            if i >= left:
                image = image.copy()
                image.fill((70, 80, 110, 150), special_flags=pygame.BLEND_RGBA_MULT)
            target.blit(image, (x + i * 13, y))

    def DrawHud(self, target):
        scene, battle, run = self.scene, self.scene.battle, Run.current
        # Hull
        flash = battle.hullFlash > 0 and int(Clock.rawTime * 24) % 2
        gfx.Shade(target, (0, 0, 112, 17), 90)
        target.blit(gfx.Icon("heal"), (4, 3))
        gfx.Bar(target, 18, 5, 88, 7, run.hull / run.maxHull, battle.ghostHull, CREAM if flash else (CORAL if run.hull > run.maxHull * .3 else RED))
        gfx.Text(target, f"{run.hull} / {run.maxHull}", 62, 5, CREAM, .5, outline=INK)
        x = 4
        if battle.block:
            target.blit(gfx.Icon("block"), (x, 19))
            gfx.Text(target, str(battle.block), x + 13, 21, FOAM, outline=INK)
            x += 30
        for id in run.tackle:
            target.blit(gfx.TackleIcon(id), (x, 17))
            x += 21
        # Monster: name, health, conditions, and what it will do next
        if battle.phase not in ("won",):
            mx = 250
            gfx.Text(target, battle.monster.name, mx + 98, 3, CREAM, 1, outline=INK)
            gfx.Bar(target, mx, 14, 98, 8, battle.hp / battle.maxHp, battle.ghostHp, RED)
            gfx.Text(target, f"{battle.hp} / {battle.maxHp}", mx + 49, 15, CREAM, .5, outline=INK)
            right = mx + 98
            for icon, n in (("shell", battle.shell), ("venom", battle.venom), ("weak", battle.weak), ("expose", battle.expose), ("fury", battle.fury)):
                if n:
                    w = gfx.TextWidth(str(n)) + 14
                    right -= w
                    target.blit(gfx.Icon(icon), (right, 25))
                    gfx.Text(target, str(n), right + 12, 27, CREAM, outline=INK)
                    right -= 3
            if battle.phase in ("fish", "throw"):
                self._Intent(target, battle, mx + 98, 39)
        # Progress along the voyage
        for i in range(len(FIGHTS)):
            px = 420 + i * 8
            boss = FIGHTS[i].get("boss")
            color = YELLOW if i == run.fight else (AQUA if i < run.fight else SLATE)
            pygame.draw.circle(target, INK, (px, 6), 4 if boss else 3)
            pygame.draw.circle(target, color, (px, 6), 3 if boss else 2)
        # What you have left this phase
        if battle.phase in ("fish", "throw"):
            fishing = battle.phase == "fish"
            icon = "cast" if fishing else "energy"
            left, total = (battle.casts, 3) if fishing else (battle.energy, battle.maxEnergy)
            w = 12 + max(left, total) * 13
            gfx.Box(target, (4, 245, max(w, 52), 21), INK, AQUA if fishing else YELLOW)
            self._Pips(target, icon, left, total, 10, 250)

    def _Intent(self, target, battle, right, y):
        parts = []
        for a in battle.CurrentMove():
            if a[0] == "atk":
                n = battle.AttackValue(a[1])
                parts.append(("dmg", f"{n}×{a[2]}" if len(a) > 2 else str(n)))
            else:
                parts.append((a[0], str(a[1]) if a[0] in ("shell", "jelly", "junk", "hunter", "fury", "snip") else ""))
        w = 6 + sum(13 + (gfx.TextWidth(t) + 5 if t else 2) for _, t in parts)
        danger = battle.Incoming() - battle.block
        bob = round(math.sin(Clock.time * 3))
        gfx.Text(target, "next:", right - w - 4, y + 5 + bob, CREAM, 1, outline=INK)
        gfx.Box(target, (right - w, y + bob, w, 17), INK, CORAL if danger > 0 else AQUA)
        x = right - w + 5
        for icon, text in parts:
            target.blit(gfx.Icon(icon), (x, y + 3 + bob))
            x += 13
            if text:
                gfx.Text(target, text, x, y + 5 + bob, CREAM)
                x += gfx.TextWidth(text) + 5
            else:
                x += 2
        self.intentRect = pygame.Rect(right - w - 24, y - 2, w + 24, 21)

    INTENT = {"shell": "{shell} Blocks the next %d damage.", "fury": "{fury} All its hits get %d stronger.", "snip": "{snip} You lose %d cast next turn.",
              "steal": "{steal} Steals a fish from your bucket.", "ink": "{ink} Darkens your water.", "current": "{current} A current drags your hook.",
              "jelly": "{jelly} %d stingers in your water.", "hunter": "{hunter} %d hunter in your water.", "junk": "{junk} %d old boots in your water."}

    def DrawOver(self, target):
        battle = self.scene.battle
        if self.hover and self.hover in battle.hand:
            x, y = self.PositionOf(self.hover)
            DrawTip(target, self.hover, x - 71, y - 128)
        elif self.fishTip and self.tipDelay > .12 and self.fishTip.card and self.fishTip in self.scene.pond.fish:
            x, y = self.fishTip.parentEntity.position
            DrawTip(target, self.fishTip.card, x + 24 if x < 300 else x - 166, y - 40, "Resting until next turn." if self.fishTip.resting and self.fishTip.card.rest <= 1 else ("Resting." if self.fishTip.resting else None))
        elif battle.phase in ("fish", "throw") and self.scene.hook.state == "idle" and getattr(self, "intentRect", None) and self.intentRect.collidepoint(Mouse.x, Mouse.y):
            lines = []
            for a in battle.CurrentMove():
                if a[0] == "atk":
                    times = f", {a[2]} times" if len(a) > 2 else ""
                    lines.append("{dmg} Hits you for %d%s." % (battle.AttackValue(a[1]), times))
                else:
                    text = self.INTENT[a[0]]
                    lines.append(text % a[1] if "%d" in text else text)
            self._List(target, lines, 176, 60)
        elif Mouse.y < 38 and Mouse.x < 4 + 21 * len(Run.current.tackle) + 30 and Mouse.y > 16:
            index = int((Mouse.x - 4 - (30 if battle.block else 0)) // 21)
            if 0 <= index < len(Run.current.tackle):
                name, text = TACKLE[Run.current.tackle[index]]
                self._List(target, ["{#y}%s{#}" % name] + gfx.Wrap(text, 160), 6, 40)
        if battle.hintTime > 0 and battle.phase in ("fish", "throw", "monster", "intro"):
            self._HintBox(target, battle.hint)
        if battle.banner:
            text, small, left, full = battle.banner
            age = full - left
            slide = gfx.EaseBack(age * 5) if left > .15 else left / .15
            y = 118
            h = 34 if small else 26
            half = round(h / 2 * min(1, max(0, slide)))
            gfx.Shade(target, (0, y + h / 2 - half, VIEW_W, half * 2), 170)
            if slide > .6:
                gfx.Text(target, text, VIEW_W / 2, y + 6, YELLOW, .5, 2, outline=INK)
                if small:
                    gfx.Text(target, small, VIEW_W / 2, y + 23, CREAM, .5, shadow=INK)

    def _List(self, target, lines, x, y):
        w = max(gfx.TextWidth(l) for l in lines) + 12
        gfx.Box(target, (x, y, w, 9 + 11 * len(lines)), INK, CREAM)
        for i, line in enumerate(lines):
            gfx.Text(target, line, x + 6, y + 6 + i * 11)

    def _HintBox(self, target, text):
        w = 128
        lines = gfx.Wrap(text, w - 12)
        h = 8 + len(lines) * 10
        x, y = 115, 2
        gfx.Box(target, (x, y, w, h), CREAM, INK, shadow=True)
        pygame.draw.polygon(target, INK, [(x + 14, y + h - 1), (x + 24, y + h - 1), (x + 10, y + h + 6)])
        pygame.draw.polygon(target, CREAM, [(x + 15, y + h - 2), (x + 23, y + h - 2), (x + 12, y + h + 4)])
        for i, line in enumerate(lines):
            gfx.Text(target, line, x + 6, y + 5 + i * 10, UMBER)
