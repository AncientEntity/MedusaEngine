"""Choosing, previewing and placing buildings, and pointing at one to repair or salvage it."""
import math

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.undermost.assets import Art, CREAM, DIM, GOLD, MINT, PANEL, RED, Text
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import *
from game.undermost.sound import Sound
from game.undermost.systems.rendering import PointerSystem

SALVAGE_HOLD = 0.55


class BuildSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.tool = None        # Key into BLUEPRINTS
        self.spot = None        # Tile (x, y) of the preview
        self.problem = ""       # Why it can't go there
        self.hovered = None     # Building under the mouse
        self.salvaging = 0.0
        self.justPlaced = False # Until the button is let go, so placing doesn't run on into digging
        self.time = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.world = currentScene.world
        self.pointer = currentScene.GetSystemByClass(PointerSystem)
        currentScene.CreateEntity("BuildOverlay", [0, 0], [CanvasRenderer(self.Draw, DRAW_OVERLAY)])

    def Busy(self):
        return self.justPlaced

    def Select(self, kind):
        self.tool = None if self.tool == kind else kind
        Sound.Play("click", 0.6)

    def Update(self, currentScene):
        self.time += currentScene.dt
        if not currentScene.dt:
            return
        if not self.pointer.held[0]:
            self.justPlaced = False
        if currentScene.run.won or currentScene.playerSystem.player.dead > 0:
            self.tool = None
            self.hovered = None
            return
        for i, kind in enumerate(BUILD_ORDER):
            if Input.KeyDown(pygame.K_1 + i):
                self.Select(kind)
        if self.pointer.scroll:
            index = BUILD_ORDER.index(self.tool) if self.tool else (-1 if self.pointer.scroll < 0 else 0)
            self.tool = BUILD_ORDER[(index + (1 if self.pointer.scroll < 0 else -1)) % len(BUILD_ORDER)]
            Sound.Play("hover", 0.6)
        if self.pointer.down[2] or Input.KeyDown(pygame.K_q):
            self.tool = None

        inField = self.pointer.position[0] < FIELD_W
        mx, my = self.pointer.world
        self.hovered = self.world.Building(int(mx // TILE), int(my // TILE)) if inField and not self.tool else None
        self.UpdateHovered(currentScene)
        self.spot = None
        if self.tool and inField:
            self.spot = self.Snap(self.tool, mx, my)
            self.problem = self.Check(self.tool, *self.spot)
            if self.pointer.down[0] or (self.tool == "scaffold" and self.pointer.held[0] and not self.problem):
                self.Place(currentScene)

    def UpdateHovered(self, currentScene):
        building = self.hovered
        if not building or not self.InReach(building.Center()):
            self.salvaging = 0
            return
        if building.broken and Input.KeyDown(pygame.K_e):
            if currentScene.run.stone >= currentScene.city.RepairCost(building):
                currentScene.city.Repair(building)
            else:
                Sound.Play("deny")
                currentScene.Toast("Repairs need 4 stone.", RED)
        if Input.KeyPressed(pygame.K_x):
            self.salvaging += currentScene.dt
            if self.salvaging >= SALVAGE_HOLD:
                self.salvaging = -0.4
                currentScene.city.Salvage(building)
                self.hovered = None
        else:
            self.salvaging = 0

    # ---------------------------------------------------------------- placing
    def InReach(self, center):
        px, py = self.scene.player.position
        return math.hypot(center[0] - px, center[1] - py) <= BUILD_REACH

    # Puts the mouse in the middle of the building, and lets it drop up to two tiles onto a floor
    def Snap(self, kind, mx, my):
        w, h = BLUEPRINTS[kind].size
        x, y = int((mx - (w - 1) * 8) // TILE), int((my - (h - 1) * 8) // TILE)
        if kind not in ("scaffold", "lantern"):
            for drop in range(3):
                if self.Fits(kind, x, y + drop) and all(self.world.Supports(x + i, y + drop + h) for i in range(w)):
                    return x, y + drop
                if not self.Fits(kind, x, y + drop):
                    break
        return x, y

    def Fits(self, kind, x, y):
        w, h = BLUEPRINTS[kind].size
        return all(self.world.Get(x + i, y + j) in (AIR, WATER) and not self.world.Building(x + i, y + j) and y + j >= SURFACE_ROW
                   for i in range(w) for j in range(h))

    def Check(self, kind, x, y):
        run, city, world = self.scene.run, self.scene.city, self.world
        w, h = BLUEPRINTS[kind].size
        center = ((x + w / 2) * TILE, (y + h / 2) * TILE)
        if not self.Fits(kind, x, y):
            return "Dig out more room"
        if kind == "scaffold":
            if not any(world.Supports(x + dx, y + dy) or world.Building(x + dx, y + dy) for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1))):
                return "Must touch something"
        elif kind != "lantern" and not all(world.Supports(x + i, y + h) for i in range(w)):
            return "Needs a flat floor"
        if (y + h) * TILE > self.scene.magmaY - 4:
            return "Too close to the magma"
        if not self.InReach(center):
            return "Too far away"
        if not city.Lit(*center):
            return "Too dark: hang a Lantern"
        for have, need, name in zip((run.stone, run.iron, run.glow), city.Cost(kind), ("stone", "iron", "glow")):
            if have < need:
                return f"Need {need - have} more {name}"
        return ""

    def Place(self, currentScene):
        self.justPlaced = True
        if self.problem:
            Sound.Play("deny", 0.8)
            currentScene.fx.Popup(self.pointer.world[0], self.pointer.world[1] - 14, self.problem, RED)
            return
        run, kind = currentScene.run, self.tool
        x, y = self.spot
        cost = currentScene.city.Cost(kind)
        run.stone -= cost[0]
        run.iron -= cost[1]
        run.glow -= cost[2]
        run.built += kind != "scaffold"
        w, h = BLUEPRINTS[kind].size
        cx, cy = (x + w / 2) * TILE, (y + h / 2) * TILE
        if kind == "scaffold":
            self.world.Set(x, y, SCAFFOLD)
            Sound.Play("click", 0.7)
            run.scaffolds += 1
        else:
            currentScene.city.Build(kind, x, y, cost)
            Sound.Play("build", 0.9)
            currentScene.fx.Emit(cx, (y + h) * TILE, 14, ((210, 195, 185), (150, 135, 140)), 70, 0.5, 3, 40, 15, 12)
            currentScene.fx.Shake(1.5)
        costs = [cost[0] > run.stone, cost[1] > run.iron, cost[2] > run.glow]
        if kind not in ("scaffold", "lantern") or any(costs):
            self.tool = None # Back to the drill

    # ---------------------------------------------------------------- drawing
    def Draw(self, target, rendering):
        ox, oy = rendering.Origin()
        city, fx = self.scene.city, self.scene.fx
        for building in city.buildings:
            x, y = building.x * TILE - ox, building.y * TILE - oy
            if not -40 < y < SCREEN[1] + 8:
                continue
            if building.broken:
                target.blit(Art.Get("broken"), (x, y))
            if building.kind == "lantern":
                continue
            icon = "ic_repair" if building.broken else None if building.staffed else "ic_nostaff"
            if icon:
                target.blit(Art.Get(icon), (x + 11, y + 9 + round(math.sin(self.time * 4) * 1.5)))
        if self.scene.run.won or self.scene.frozen:
            return
        if self.tool and self.spot:
            self.DrawGhost(target, ox, oy)
        elif self.hovered:
            self.DrawInfo(target, ox, oy)

    def DrawGhost(self, target, ox, oy):
        blueprint = BLUEPRINTS[self.tool]
        w, h = blueprint.size
        x, y = round(self.spot[0] * TILE - ox), round(self.spot[1] * TILE - oy)
        color = RED if self.problem else MINT
        px, py = self.scene.player.position
        pygame.draw.circle(target, (90, 80, 110), (px - ox, py - oy), BUILD_REACH, 1)
        ghost = Art.Get(blueprint.sprites[0]).copy()
        ghost.fill((*color, 190), special_flags=pygame.BLEND_RGBA_MULT)
        target.blit(ghost, (x, y))
        pygame.draw.rect(target, color, (x - 1, y - 1, w * TILE + 2, h * TILE + 2), 1)
        label = self.problem or self.Bonus()
        if label:
            cx = min(FIELD_W - ox - Text.Width(label) / 2 - 6, max(-ox + Text.Width(label) / 2 + 6, x + w * 8))
            Text.Draw(target, label, (cx, y - 13), color, align="center")
        if self.tool in ("lantern", "chiller") and self.tool == "lantern":
            radius = (LIGHT_LANTERN + (2 if "wick" in self.scene.run.boons else 0)) * TILE
            pygame.draw.circle(target, GOLD, (x + 8, y + 8), radius, 1)

    # What placing it here in particular would do
    def Bonus(self):
        x, y = self.spot
        w, h = BLUEPRINTS[self.tool].size
        around = [(x - 1, y + j) for j in range(h)] + [(x + w, y + j) for j in range(h)] + [(x + i, y - 1) for i in range(w)] + [(x + i, y + h) for i in range(w)]
        near = {b for b in (self.world.Building(*c) for c in around) if b}
        houses = sum(1 for b in near if b.kind == "house")
        if self.tool == "house" and houses:
            return f"+{min(3, houses) + houses} beds from touching"
        if self.tool == "farm" and houses:
            return "Feeds 11"
        if self.tool == "chiller":
            distance = self.scene.magmaY / TILE - (y + 2)
            return f"Strength {int(min(1.0, max(0.25, 1.25 - distance / 24)) * 100)}% here"
        if self.tool == "moles":
            ores = sum(1 for yy in range(y - 7, y + 9) for xx in range(x - 7, x + 9)
                       if self.world.Get(xx, yy) in (IRON, GLOW) and (xx - x - .5) ** 2 + (yy - y - .5) ** 2 < 49)
            return f"{ores} ore in range"
        return ""

    def DrawInfo(self, target, ox, oy):
        building, city = self.hovered, self.scene.city
        w, h = building.blueprint.size
        x, y = round(building.x * TILE - ox), round(building.y * TILE - oy)
        pygame.draw.rect(target, CREAM, (x - 1, y - 1, w * TILE + 2, h * TILE + 2), 1)
        lines = [(building.blueprint.name, GOLD)]
        if building.broken:
            lines.append(("Cracked. It does nothing.", RED))
        elif not building.staffed:
            lines.append((f"Needs {building.blueprint.workers} idle hands", RED))
        elif building.kind == "house":
            lines.append((f"{city.Beds(building)} beds. Rest here to heal.", CREAM))
        elif building.kind == "farm":
            lines.append((f"Feeds {city.Feeds(building)}", CREAM))
        elif building.kind == "chiller":
            lines.append((f"Strength {int(self.scene.magma.ChillPower(self.scene, building) * 100)}%", CREAM))
        else:
            lines.append((building.blueprint.short, CREAM))
        if self.InReach(building.Center()):
            if building.broken:
                lines.append(("E  repair (4 stone)", MINT))
            value = city.SalvageValue(building)
            back = ", ".join(f"{v} {n}" for v, n in zip(value, ("stone", "iron", "glow")) if v)
            lines.append((f"Hold X  salvage {'+' + back if back else ''}", DIM))
        width = max(Text.Width(t) for t, _ in lines) + 10
        height = len(lines) * 11 + 5
        bx = max(-ox + 4, min(FIELD_W - ox - width - 4, x + w * 8 - width // 2))
        by = y - height - 4 if y - height - 4 > 2 else y + h * TILE + 4
        pygame.draw.rect(target, PANEL, (bx, by, width, height), border_radius=3)
        pygame.draw.rect(target, (84, 70, 110), (bx, by, width, height), 1, border_radius=3)
        for i, (text, color) in enumerate(lines):
            Text.Draw(target, text, (bx + 5, by + 4 + i * 11), color)
        if self.salvaging > 0:
            target.fill(GOLD, (x, y + h * TILE + 1, w * TILE * min(1, self.salvaging / SALVAGE_HOLD), 3))
