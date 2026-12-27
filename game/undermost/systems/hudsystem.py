"""The side panel, objective line, hearts, toasts and banners."""
import math

import pygame

from engine.ecs import EntitySystem
from game.undermost.assets import Art, CREAM, DIM, GOLD, INK, MINT, PANEL, PANEL_LIGHT, RED, Text
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import *
from game.undermost.systems.rendering import PointerSystem

PANEL_X = FIELD_W
PANEL_W = SCREEN[0] - FIELD_W
GAUGE_X = SCREEN[0] - 15
LIST_Y, ROW_H = 119, 26
STRATA_COLORS = ((109, 72, 80), (66, 104, 126), (128, 100, 60))


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.hoveredRow = None
        self.time = 0.0
        self.shown = {"stone": 0.0, "iron": 0.0, "glow": 0.0}
        self.bump = {"stone": 0.0, "iron": 0.0, "glow": 0.0}

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.pointer = currentScene.GetSystemByClass(PointerSystem)
        currentScene.CreateEntity("Hud", [0, 0], [CanvasRenderer(self.Draw, DRAW_HUD)])
        self.gaugeWorld = self._MakeGauge()

    def _MakeGauge(self):
        surface = pygame.Surface((9, 336))
        for y in range(336):
            row = y / 336 * MAP_H
            surface.fill((255, 192, 122) if row < SURFACE_ROW else STRATA_COLORS[self.scene.world.Stratum(int(row))], (0, y, 9, 1))
        for row in SEAL_ROWS:
            surface.fill(GOLD, (0, int(row / MAP_H * 336), 9, 5))
        return surface

    def Update(self, currentScene):
        delta = self.game.deltaTime
        self.time += delta
        run = currentScene.run
        for name in self.shown:
            value = getattr(run, name)
            if value > self.shown[name]:
                self.bump[name] = 1.0
            self.shown[name] = value
            self.bump[name] = max(0.0, self.bump[name] - delta * 5)
        for toast in currentScene.toasts[:]:
            toast[2] -= currentScene.dt
            if toast[2] <= 0:
                currentScene.toasts.remove(toast)
        if currentScene.banner:
            currentScene.banner[2] -= currentScene.dt
            if currentScene.banner[2] <= 0:
                currentScene.banner = None
        currentScene.hurtFlash = max(0.0, currentScene.hurtFlash - delta * 2.5)

        self.hoveredRow = None
        if not currentScene.frozen and not run.won:
            x, y = self.pointer.position
            if PANEL_X + 3 <= x < GAUGE_X - 4 and LIST_Y <= y < LIST_Y + ROW_H * len(BUILD_ORDER):
                self.hoveredRow = BUILD_ORDER[int((y - LIST_Y) // ROW_H)]
                if self.pointer.down[0]:
                    currentScene.build.Select(self.hoveredRow)

    # ---------------------------------------------------------------- drawing
    def Draw(self, target, rendering):
        scene = self.scene
        if scene.hurtFlash > 0:
            for i in range(4):
                pygame.draw.rect(target, (200, 40, 40), (i * 2, i * 2, FIELD_W - i * 4, SCREEN[1] - i * 4), max(1, int(3 * scene.hurtFlash)))
        self.DrawPanel(target)
        self.DrawField(target)

    def DrawPanel(self, target):
        scene, run, city = self.scene, self.scene.run, self.scene.city
        x = PANEL_X
        target.fill(PANEL, (x, 0, PANEL_W, SCREEN[1]))
        target.fill((84, 70, 110), (x, 0, 1, SCREEN[1]))
        target.fill(INK, (x + 1, 0, 1, SCREEN[1]))

        # The town
        hands, need = len(city.citizens), SEAL_HANDS[min(run.stage, 2)]
        target.blit(Art.Get("ic_hand"), (x + 7, 6))
        Text.Draw(target, f"{hands}", (x + 20, 3), GOLD if hands >= need else CREAM, scale=2)
        Text.Draw(target, f"of {need} hands", (x + 24 + Text.Width(str(hands), 2), 8), DIM)
        target.fill(PANEL_LIGHT, (x + 7, 21, 100, 4))
        target.fill(GOLD, (x + 7, 21, int(100 * min(1, hands / need)), 4))
        if city.growth > 0:
            target.fill(MINT, (x + 7, 25, int(100 * min(1, city.growth / GROWTH_TIME)), 1))
        homeless = 0 if run.won else city.Homeless()
        target.blit(Art.Get("ic_bed"), (x + 7, 32))
        Text.Draw(target, f"{hands}/{city.beds}" if not run.won else "-", (x + 20, 32), RED if homeless else CREAM)
        target.blit(Art.Get("ic_food"), (x + 58, 31))
        Text.Draw(target, f"{hands}/{city.food}" if not run.won else "-", (x + 71, 32), RED if hands >= city.food and not run.won else CREAM)
        if run.won:
            Text.Draw(target, "Safe under the sky", (x + 7, 45), MINT)
        elif homeless:
            Text.Draw(target, f"{homeless} without a bed!", (x + 7, 45), RED if int(self.time * 3) % 2 else CREAM)
        elif city.beds > hands and city.food > hands:
            Text.Draw(target, "Growing", (x + 7, 45), MINT)
        elif hands >= city.food:
            Text.Draw(target, "Needs food to grow", (x + 7, 45), GOLD)
        else:
            Text.Draw(target, "Needs beds to grow", (x + 7, 45), GOLD)
        working = sum(b.blueprint.workers for b in city.buildings if b.Works())
        if not run.won:
            Text.Draw(target, f"Working {working}, idle {max(0, hands - working)}", (x + 7, 56), DIM)

        # Stores
        target.fill(PANEL_LIGHT, (x + 6, 69, 102, 1))
        for i, name in enumerate(("stone", "iron", "glow")):
            sx = x + 7 + i * 35
            target.blit(Art.Get("ic_" + name), (sx, 74 - round(self.bump[name] * 3)))
            Text.Draw(target, str(getattr(run, name)), (sx + 12, 75), CREAM)
        level, needLevel = city.DrillLevel(), scene.world.Stratum(int(scene.player.position[1] // TILE) - 1) + 1
        target.blit(Art.Get("ic_drill"), (x + 7, 90))
        Text.Draw(target, "Drill", (x + 20, 90), RED if level < needLevel and not run.won else CREAM)
        for i in range(4):
            color = (GOLD if level >= needLevel else RED) if i < level else PANEL_LIGHT
            target.fill(color, (x + 48 + i * 10, 91, 8, 6))
            if i == needLevel - 1:
                pygame.draw.rect(target, CREAM, (x + 47 + i * 10, 90, 10, 8), 1)
        Text.Draw(target, "Build", (x + 7, 107), GOLD)
        Text.Draw(target, "keys 1-7", (x + 104, 107), DIM, align="right")

        for i, kind in enumerate(BUILD_ORDER):
            self.DrawRow(target, kind, i, x + 4, LIST_Y + i * ROW_H)

        kind = self.hoveredRow or scene.build.tool
        text = BLUEPRINTS[kind].desc if kind else "Right click puts the plan away. Hold X on a building to salvage it."
        for i, line in enumerate(Text.Wrap(text, 102)[:4]):
            Text.Draw(target, line, (x + 7, 306 + i * 10 + 3), CREAM if kind else DIM)
        self.DrawGauge(target)

    def DrawRow(self, target, kind, i, x, y):
        scene, run = self.scene, self.scene.run
        blueprint, cost = BLUEPRINTS[kind], scene.city.Cost(kind)
        selected, hovered = scene.build.tool == kind, self.hoveredRow == kind
        affordable = run.stone >= cost[0] and run.iron >= cost[1] and run.glow >= cost[2]
        pygame.draw.rect(target, (74, 60, 98) if selected else PANEL_LIGHT if hovered else (40, 33, 56), (x, y, 102, ROW_H - 2), border_radius=3)
        if selected:
            pygame.draw.rect(target, GOLD, (x, y, 102, ROW_H - 2), 1, border_radius=3)
        icon = self._RowIcon(kind, affordable)
        target.blit(icon, (x + 13, y + 2 + (10 - icon.get_height() // 2)))
        Text.Draw(target, str(i + 1), (x + 4, y + 8), GOLD if affordable else DIM)
        Text.Draw(target, blueprint.name, (x + 37, y + 2), CREAM if affordable else DIM)
        cx = x + 37
        for amount, have, name in zip(cost, (run.stone, run.iron, run.glow), ("stone", "iron", "glow")):
            if amount:
                Text.Draw(target, str(amount), (cx, y + 13), CREAM if have >= amount else RED)
                cx += Text.Width(str(amount)) + 1
                pygame.draw.rect(target, {"stone": (169, 164, 181), "iron": (217, 130, 59), "glow": (192, 124, 255)}[name], (cx, y + 15, 5, 5), border_radius=1)
                cx += 9
        if blueprint.workers:
            for w in range(blueprint.workers):
                target.blit(self._Tiny(), (x + 93 - w * 6, y + 13))

    _icons = {}
    @staticmethod
    def _RowIcon(kind, affordable):
        key = (kind, affordable)
        if key not in HudSystem._icons:
            art = Art.Get(BLUEPRINTS[kind].sprites[0])
            size = (20, 20) if art.get_width() > 16 else (16, 16)
            icon = pygame.transform.smoothscale(art, size)
            if not affordable:
                icon.fill((110, 105, 130, 255), special_flags=pygame.BLEND_RGBA_MULT)
            HudSystem._icons[key] = icon
        return HudSystem._icons[key]

    @staticmethod
    def _Tiny():
        if "tiny" not in HudSystem._icons:
            HudSystem._icons["tiny"] = Art.Get("cit3_0")
        return HudSystem._icons["tiny"]

    def DrawGauge(self, target):
        scene = self.scene
        x, y = GAUGE_X, 12
        def Y(row):
            return y + row / MAP_H * 336
        target.fill(INK, (x - 1, y - 1, 11, 338))
        target.blit(self.gaugeWorld, (x, y))
        for i in range(scene.run.stage):
            target.fill(INK, (x + 3, Y(SEAL_ROWS[i]), 3, 5))
        for building in scene.city.buildings:
            target.fill((255, 246, 208), (x + 1 + building.x // 4, Y(building.y), 2, 3 if building.kind != "lantern" else 1))
        level = Y(scene.magmaY / TILE)
        hot = int(self.time * 6) % 2 and scene.magma.surging > 0
        target.fill((255, 236, 150) if hot else (238, 100, 40), (x, level, 9, y + 336 - level))
        target.fill((255, 226, 140), (x, level, 9, 2))
        py = Y(scene.player.position[1] / TILE)
        pygame.draw.polygon(target, MINT, [(x - 5, py - 4), (x - 1, py), (x - 5, py + 4)])
        Text.Draw(target, "Sky", (x + 11, 1), GOLD, align="right")

    def DrawField(self, target):
        scene, run = self.scene, self.scene.run
        if run.won:
            return
        player = scene.playerSystem.player
        for i in range(player.maxHearts):
            target.blit(Art.Get("ic_heart" if i < player.hearts else "ic_heart0"), (7 + i * 9, 7))

        # Magma readout, bottom left
        gap = (scene.magmaY - scene.player.position[1]) / TILE - 0.5
        if not scene.magmaAwake:
            label, color = "The Kiln sleeps", DIM
        elif scene.magma.surging > 0:
            label, color = "SURGE!", RED if int(self.time * 8) % 2 else GOLD
        elif scene.magma.warned:
            label, color = f"Surge in {max(0, math.ceil(scene.magma.surgeTimer))}", RED if int(self.time * 5) % 2 else GOLD
        elif scene.stall > 0:
            label, color = f"Magma held {math.ceil(scene.stall)}s", MINT
        else:
            label, color = f"Magma {max(0, int(gap))} below", RED if gap < 8 else CREAM
        width = Text.Width(label) + 12
        plate = pygame.Surface((width, 14))
        plate.fill(PANEL)
        plate.set_alpha(215)
        target.blit(plate, (6, SCREEN[1] - 20))
        Text.Draw(target, label, (12, SCREEN[1] - 17), color)

        # Objective
        step = scene.objectives.Current()
        if step:
            progress = f"  {step.progress()}" if step.progress else ""
            width = Text.Width(step.text + progress) + 14
            left = max(58, FIELD_W // 2 - width // 2 + 26)
            plate = pygame.Surface((width, 15))
            plate.fill((96, 78, 40) if scene.objectives.doneFlash > 0 else PANEL)
            plate.set_alpha(225)
            target.blit(plate, (left, 4))
            target.fill(GOLD, (left, 4, 2, 15))
            Text.Draw(target, step.text, (left + 7, 8), CREAM)
            if progress:
                Text.Draw(target, progress, (left + 7 + Text.Width(step.text), 8), GOLD)

        y = 26
        for text, color, life, total in scene.toasts[-3:]:
            lines = Text.Wrap(text, 380)
            width = max(Text.Width(line) for line in lines) + 16
            plate = pygame.Surface((width, len(lines) * 11 + 6))
            plate.fill(PANEL)
            fade = min(1, life * 3, (total - life) * 6)
            plate.set_alpha(int(225 * fade))
            target.blit(plate, (FIELD_W // 2 - width // 2, y))
            for line in lines:
                Text.Draw(target, line, (FIELD_W // 2, y + 4), color, align="center", alpha=int(255 * fade))
                y += 11
            y += 9

        if scene.banner:
            title, subtitle, life, total = scene.banner
            fade = min(1, life * 1.5, (total - life) * 3)
            plate = pygame.Surface((FIELD_W, 54))
            plate.fill(INK)
            plate.set_alpha(int(190 * fade))
            target.blit(plate, (0, 78))
            Text.Draw(target, title, (FIELD_W // 2, 85), GOLD, scale=3, align="center", alpha=int(255 * fade))
            Text.Draw(target, subtitle, (FIELD_W // 2, 116), CREAM, align="center", alpha=int(255 * fade))
        if player.dead > 0:
            Text.Draw(target, "You fell", (FIELD_W // 2, 150), CREAM, scale=3, align="center")
