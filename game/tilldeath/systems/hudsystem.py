import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.tilldeath.assets import (BONE, BONE_DARK, INK, MAUVE, ORANGE, RED, SCREEN_HEIGHT, SCREEN_WIDTH, STRAW, WHITE, YELLOW, Art, Panel, Scaled)
from game.tilldeath.entities import CreateSprite
from game.tilldeath.logic.farming import KINDS, NAMES
from game.tilldeath.logic.levels import SEASONS
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.systems.fieldsystem import PLAY, WON

BAR_HEIGHT = 17


def KeyName(action):
    name = pygame.key.name(Input._actions[action].activeBind) if action in Input._actions else action
    return name.upper()


def FillKeys(text):
    return text.format(left="\u2190", right="\u2192", **{a: KeyName(a) for a in ("jump", "act", "swap", "rest")})


class HudSystem(EntitySystem):
    """The bar along the top, the Reaper's hints, and the small prompts beside the farmer."""
    CONDITIONS = {
        "start": lambda field: True,
        "planted": lambda field: any(plot.kind for plot in field.plots),
        "grown": lambda field: any(plot.kind and plot.stage >= 1 for plot in field.plots),
        "ripe": lambda field: any(plot.kind and plot.stage >= 3 for plot in field.plots),
        "carry": lambda field: bool(field.farmer.carrying),
        "paid": lambda field: field.quotaMet,
    }

    def __init__(self, field):
        super().__init__()
        self.removeOnHeadless = True
        self.field = field
        self.time = 0.0
        self._bar = self._hint = self._card = None
        self._barKey = self._hintText = None
        self._hintAge = 0.0
        self._quotaPulse = 0.0
        self._lastDelivered = 0

    def OnEnable(self, currentScene : Scene):
        middle = (0, -SCREEN_HEIGHT / 2 + BAR_HEIGHT / 2 + 1)
        self._bar = CreateSprite(currentScene, "HUD Bar", None, middle, 100, True)[1]
        self._hint = CreateSprite(currentScene, "Hint", None, (0, 0), 101, True)[1]
        level = self.field.level
        index = self.field.levelIndex
        card = Panel(230, 54).copy()
        title = RenderText(level["name"], STRAW, 2)
        if title.get_width() > 222:
            title = RenderText(level["name"], STRAW)
        card.blit(title, (115 - title.get_width() // 2, 18))
        for text, y in ((f"{SEASONS[level['season']]}, field {index + 1} of 12", 6),
                        (f"Bring {level['quota']} ripe crop{'s' if level['quota'] > 1 else ''} in {self.field.days} days", 40)):
            surface = RenderText(text, BONE)
            card.blit(surface, (115 - surface.get_width() // 2, y))
        self._card = CreateSprite(currentScene, "Field Card", card, (0, -400), 150, True)[1]
        currentScene.effects.painters.append(self._PaintPrompt)

    def Update(self, currentScene : Scene):
        dt = self.game.deltaTime
        field = self.field
        if field.paused:
            self._card.enabled = False
            return
        if not field.farmer:
            return
        self.time += dt

        # The card drops in, waits, and leaves. It never blocks play.
        t = self.time
        y = -58 if 0.25 < t < 2.0 else -190
        position = self._card.parentEntity.position
        position[1] += (y - max(-190, position[1])) * min(1, dt * (12 if y > -100 else 7)) if position[1] > -300 else 210
        self._card.enabled = t < 3

        if len(field.delivered) > self._lastDelivered:
            self._lastDelivered = len(field.delivered)
            self._quotaPulse = 0.5
        self._quotaPulse = max(0.0, self._quotaPulse - dt)

        key = (field.day, tuple(field.seeds.items()), field.farmer.selected, len(field.delivered), self._quotaPulse > 0,
               field.daysLeft <= 1 and int(t * 4) % 2)
        if key != self._barKey:
            self._barKey = key
            self._bar.sprite = self._DrawBar()
        self._UpdateHint(dt)

    def _DrawBar(self):
        field = self.field
        surface = pygame.Surface((SCREEN_WIDTH, BAR_HEIGHT + 3), pygame.SRCALPHA)
        pygame.draw.rect(surface, INK + (225,), (0, 0, SCREEN_WIDTH, BAR_HEIGHT))
        pygame.draw.line(surface, BONE_DARK, (0, BAR_HEIGHT), (SCREEN_WIDTH, BAR_HEIGHT))
        pygame.draw.line(surface, INK, (0, BAR_HEIGHT + 1), (SCREEN_WIDTH, BAR_HEIGHT + 1))

        last = field.daysLeft <= 1
        color = (RED if int(self.time * 4) % 2 else WHITE) if last else BONE
        text = "LAST DAY" if field.daysLeft <= 0 else f"DAY {min(field.day, field.days)}/{field.days}"
        label = RenderText(text, color)
        surface.blit(label, (5, 4))
        for i in range(field.days):
            surface.blit(Art("day_spent" if i < field.day - 1 else "day_left"), (56 + i * (10 if field.days <= 10 else 8), 4))

        kinds = [kind for kind in KINDS if field.level["seeds"].get(kind)]
        selected = field.SeedToPlant(field.farmer) if any(field.seeds.values()) else None
        seedLabel = RenderText("SEEDS", MAUVE)
        x = SCREEN_WIDTH // 2 - (seedLabel.get_width() + 6 + 30 * len(kinds)) // 2 + 20
        surface.blit(seedLabel, (x, 4))
        x += seedLabel.get_width() + 6
        for kind in kinds:
            count = field.seeds[kind]
            if kind == selected:
                pygame.draw.rect(surface, STRAW, (x - 2, 1, 28, BAR_HEIGHT - 2), 1)
            icon = Art(f"icon_{kind}")
            if not count:
                icon = icon.copy()
                icon.set_alpha(70)
            surface.blit(icon, (x, 3))
            surface.blit(RenderText(str(count), WHITE if count else MAUVE), (x + 15, 4))
            x += 30

        met = field.quotaMet
        text = f"HARVEST {len(field.delivered)}/{field.quota}"
        if field.totalSeeds > field.quota:
            text += f" (of {field.totalSeeds})"
        label = RenderText(text, YELLOW if met or self._quotaPulse > 0 else BONE)
        surface.blit(label, (SCREEN_WIDTH - label.get_width() - 5, 4))
        return surface.convert_alpha()

    def _UpdateHint(self, dt):
        field = self.field
        text = None
        if field.state not in (WON, "lost"):
            for condition, line in field.level.get("hints", ()):
                if self.CONDITIONS[condition](field):
                    text = line
            if text == field.level.get("hints", ((0, 0),))[0][1] and self.time > 14 and field.levelIndex > 1:
                text = None         # Later fields only need reminding once.
        if text != self._hintText:
            self._hintText = text
            self._hintAge = 0.0
            if text:
                words = RenderText(FillKeys(text), BONE, wrap=386, align="left")
                height = max(24, words.get_height() + 8)
                panel = Panel(words.get_width() + 38, height).copy()
                face = Art("reaper").subsurface((14, 17, 44, 40))
                small = pygame.transform.smoothscale(face, (24, 22))
                panel.blit(small, (4, (height - 22) // 2))
                panel.blit(words, (31, (height - words.get_height()) // 2 + 1))
                self._hint.sprite = panel
        self._hintAge += dt
        self._hint.enabled = bool(text)
        if text:
            settle = max(0.0, 1 - self._hintAge * 5) ** 2
            self._hint.parentEntity.position[1] = SCREEN_HEIGHT / 2 - self._hint.sprite.get_height() / 2 - 2 + settle * 40

    def _PaintPrompt(self, canvas):
        field, farmer = self.field, self.field.farmer
        if field.state != PLAY or not farmer:
            return
        body = farmer.body
        x0, y0 = field.terrain.cart
        if field.quotaMet:
            bell = Art("bell")
            canvas.blit(bell, (x0 + 14, y0 - 21))
        elif int(self.time * 2) % 2:
            pygame.draw.polygon(canvas, INK, [(x0 - 7, y0 - 38), (x0 + 5, y0 - 38), (x0 - 1, y0 - 30)])
            pygame.draw.polygon(canvas, ORANGE, [(x0 - 5, y0 - 37), (x0 + 3, y0 - 37), (x0 - 1, y0 - 32)])

        text = None
        seed = field.SeedToPlant(farmer)
        empty = field.EmptyNear(body)
        if field.RipeNear(body):
            text = f"{KeyName('act')} pick"
        elif empty and seed:
            text = f"{KeyName('act')} plant {NAMES[seed].lower()}"
        elif field.quotaMet and field.AtCart(body):
            text = f"{KeyName('act')} finish field"
        if text:
            surface = RenderText(text, WHITE)
            x = max(2, min(SCREEN_WIDTH - surface.get_width() - 2, body.x - surface.get_width() / 2))
            canvas.blit(surface, (x, max(20, body.y - 40)))
        if body.y < 14:                                      # An arrow for farmers above the clouds.
            pygame.draw.polygon(canvas, INK, [(body.x - 7, 32), (body.x + 7, 32), (body.x, 21)])
            pygame.draw.polygon(canvas, STRAW, [(body.x - 5, 31), (body.x + 5, 31), (body.x, 23)])
