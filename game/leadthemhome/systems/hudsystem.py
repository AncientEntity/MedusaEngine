import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.leadthemhome.assets import sheet
from game.leadthemhome.constants import (BLOOD, BONE, DUST, EMBER, FOAM, HALF_HEIGHT, HALF_WIDTH, INK, LAMP, NAVY, ORDER_HUD, SCREEN_SIZE,
                            SLATE, TEAL)
from game.leadthemhome.datatypes.pixelfont import RenderText, WrapText
from game.leadthemhome.prefabs.uiprefabs import CreateCanvas
from game.leadthemhome.systems.clocksystem import GameClock
from game.leadthemhome.systems.lampsystem import BELL_COOLDOWN, FLARE_COOLDOWN, RELIGHT_AT
from game.leadthemhome.systems.monstersystem import SALT_COOLDOWN


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.scene = None
        self._shownScore = 0.0
        self._hopeFlash = 0.0
        self._lastHope = None
        self._redness = pygame.Surface(SCREEN_SIZE)

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene
        self._shownScore = currentScene.run.score
        self._lastHope = currentScene.run.hope
        self._MakeVignette()
        CreateCanvas(currentScene, self.Draw, ORDER_HUD)

    def _MakeVignette(self):
        """Red at the edges of the screen, added on top when the lamp is hit."""
        small = pygame.Surface((50, 30))
        for y in range(30):
            for x in range(50):
                edge = max(abs(x - 24.5) / 25, abs(y - 14.5) / 15)
                small.set_at((x, y), (int(max(0, edge - 0.55) * 330), 10 if edge > 0.8 else 0, 8 if edge > 0.8 else 0))
        self._redness = pygame.transform.scale(small, SCREEN_SIZE)

    def Update(self, currentScene: Scene):
        run = currentScene.run
        self._shownScore += (run.score - self._shownScore) * min(1, GameClock.rawDt * 8)
        if run.hope < self._lastHope:
            self._hopeFlash = 1.0
        self._lastHope = run.hope
        self._hopeFlash = max(0, self._hopeFlash - GameClock.dt * 1.4)

    def Draw(self, target):
        scene, run, night = self.scene, self.scene.run, self.scene.night
        if self._hopeFlash > 0:
            red = self._redness.copy()
            k = int(255 * self._hopeFlash)
            red.fill((k, k, k), special_flags=pygame.BLEND_MULT)
            target.blit(red, (0, 0), special_flags=pygame.BLEND_ADD)

        self.DrawHope(target, run)
        score = RenderText(f"{round(self._shownScore)}", BONE)
        target.blit(score, (SCREEN_SIZE[0] - score.get_width() - 5, 5))
        souls = RenderText(f"{run.souls}", LAMP)
        target.blit(souls, (SCREEN_SIZE[0] - souls.get_width() - 5, 17))
        target.blit(sheet["soul"], (SCREEN_SIZE[0] - souls.get_width() - 14, 17))

        self.DrawProgress(target, night)
        self.DrawOil(target, scene.lamp, run)
        self.DrawTools(target, scene, run)
        self.DrawMessages(target, night)

    def DrawHope(self, target, run):
        for i in range(run.maxHope):
            x = 5 + i * 10
            shake = math.sin(GameClock.time * 60 + i) * 2 * self._hopeFlash
            last = run.hope == 1 and int(GameClock.time * 4) % 2
            target.blit(sheet["hope_1" if i < run.hope and not (last and i == 0) else "hope_0"], (x, 5 + shake))

    def DrawProgress(self, target, night):
        """The moon crosses the top of the screen. On the last night, the leviathan's health is there instead."""
        middle, width = SCREEN_SIZE[0] // 2, 130
        leviathan = self.scene.leviathan
        if leviathan.health is not None:
            pygame.draw.rect(target, INK, (middle - 71, 7, 142, 7))
            pygame.draw.rect(target, (92, 42, 53), (middle - 70, 8, 140, 5))
            pygame.draw.rect(target, BLOOD, (middle - 70, 8, int(140 * leviathan.health), 5))
            name = RenderText("LEVIATHAN", BONE)
            target.blit(name, (middle - name.get_width() // 2, 15))
        elif night.duration:
            t = min(1, night.elapsed / night.duration)
            pygame.draw.line(target, INK, (middle - width // 2, 11), (middle + width // 2, 11), 3)
            for i in range(0, width + 1, 5):
                done = i / width <= t
                target.set_at((middle - width // 2 + i, 11), LAMP if done else TEAL)
            target.blit(sheet["sun"], (middle + width // 2 - 2, 7))
            target.blit(sheet["moon"], (middle - width // 2 + int((width - 4) * t) - 3, 8 - round(math.sin(t * math.pi) * 2)))
        elif self.scene.run.longNight:
            seconds = int(night.elapsed)
            clock = RenderText(f"{seconds // 60}:{seconds % 60:02}", BONE)
            target.blit(clock, (middle - clock.get_width() // 2, 6))

    def DrawOil(self, target, lamp, run):
        width = int(run.maxOil * 0.7)
        x, y = 6, SCREEN_SIZE[1] - 13
        pygame.draw.rect(target, INK, (x - 1, y - 1, width + 4, 9))
        pygame.draw.rect(target, SLATE, (x, y, width + 2, 7), 1)
        amount = lamp.oil / run.maxOil
        color = BLOOD if lamp.sputtering or lamp.oil < RELIGHT_AT else LAMP
        pygame.draw.rect(target, color, (x + 1, y + 1, int(width * amount), 5))
        pygame.draw.rect(target, EMBER, (x + 1, y + 4, int(width * amount), 2))
        label = RenderText("OIL", color if lamp.sputtering and int(GameClock.time * 6) % 2 else BONE)
        target.blit(label, (x + width + 5, y - 2))

        # And again beside the light, where the player is actually looking.
        if (amount < 0.98 or lamp.focus > 0.1) and self.scene.playing:
            camera = RenderingSystem.instance.cameraPosition
            ax = lamp.aim[0] - camera[0] + HALF_WIDTH
            ay = lamp.aim[1] - camera[1] + HALF_HEIGHT + lamp.Radius(self.scene) * 0.72 + 5
            pygame.draw.rect(target, INK, (ax - 11, ay, 22, 4))
            pygame.draw.rect(target, color, (ax - 10, ay + 1, int(20 * amount), 2))

    def DrawTools(self, target, scene, run):
        tools = []
        if run.Has("bell"):
            tools.append(("icon_bell", "SPACE", scene.lamp.bellTimer / BELL_COOLDOWN))
        if run.Has("flare"):
            tools.append(("icon_flare", "R.CLICK", scene.lamp.flareTimer / FLARE_COOLDOWN))
        if run.Has("salt"):
            tools.append(("icon_salt", "WARD", scene.monsters.saltTimer / SALT_COOLDOWN))
        x = SCREEN_SIZE[0] - 36
        for icon, key, cooldown in tools:
            y = SCREEN_SIZE[1] - 40
            pygame.draw.rect(target, INK, (x - 1, y - 1, 28, 28))
            pygame.draw.rect(target, NAVY if cooldown > 0 else SLATE, (x, y, 26, 26))
            target.blit(sheet[icon], (x, y))
            if cooldown > 0:
                cover = pygame.Surface((26, max(1, int(26 * cooldown))))
                cover.fill(INK)
                cover.set_alpha(190)
                target.blit(cover, (x, y))
            label = RenderText(key, DUST if cooldown > 0 else BONE)
            target.blit(label, (x + 13 - label.get_width() // 2, y + 27))
            x -= 40

    def DrawMessages(self, target, night):
        middle = SCREEN_SIZE[0] // 2
        if night.banner:
            title, subtitle, left, total = night.banner
            shown = min(1, (total - left) * 3, left * 3)
            if shown > 0.05:
                y = 156
                if title:
                    text = RenderText(title[:max(1, int(len(title) * shown + 0.99))], BONE, 24 if len(title) < 12 else 16)
                    target.blit(text, (middle - text.get_width() // 2, y))
                    y += text.get_height() + 2
                if subtitle:
                    text = RenderText(subtitle, LAMP, 8 if title else 16)
                    target.blit(text, (middle - text.get_width() // 2, y))
        if night.hint:
            text = RenderText(WrapText(night.hint[0], 230), BONE)
            x, y = middle - text.get_width() // 2 + 10, SCREEN_SIZE[1] - 7 - text.get_height()
            box = pygame.Rect(x - 6, y - 4, text.get_width() + 12, text.get_height() + 7)
            back = pygame.Surface(box.size)  # See-through, as there may be a boat behind it
            back.fill(INK)
            back.set_alpha(150)
            target.blit(back, box)
            pygame.draw.rect(target, FOAM if night.hint[1] > 0.4 else SLATE, box, 1)
            target.blit(text, (x, y))
