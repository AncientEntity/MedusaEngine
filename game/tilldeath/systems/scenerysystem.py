import math

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.tilldeath.assets import (DUSK, EARTH, EARTH_LIGHT, GREEN_LIGHT, INK, SCREEN_HEIGHT, SCREEN_WIDTH, STRAW, WHITE,
                         YELLOW, Art, Flipped, Frames, Scaled)
from game.tilldeath.components.fieldcomponents import CrumbleComponent, MoverComponent, PlotComponent
from game.tilldeath.logic.farming import RIPE
from game.tilldeath.logic.movement import TILE
from game.tilldeath.sound import audio
from game.tilldeath.systems.fieldsystem import PLAY


class CropSystem(EntitySystem):
    """How crops look: their stage, the pop when they grow, the squash when stood on, and the pips on each soil plot."""
    def __init__(self, field):
        super().__init__([PlotComponent])
        self.field = field
        self.time = 0.0

    def OnEnable(self, currentScene : Scene):
        currentScene.effects.painters.append(self._PaintPips)

    def Update(self, currentScene : Scene):
        if self.field.paused:
            return
        self.time += self.game.deltaTime
        for plot in currentScene.components[PlotComponent]:
            renderer = plot.parentEntity.GetComponent(SpriteRenderer)
            if not plot.kind:
                renderer.sprite = None
                continue
            image = Art("seedling" if plot.stage == 0 else f"crop_{plot.kind}{plot.stage}{'g' if plot.prize else ''}")
            stretch = 1.0
            if plot.pop > 0:
                t = 1 - plot.pop / 0.4
                stretch = 1 + math.sin(t * math.pi * 2.5) * 0.28 * (1 - t) if t > 0.12 else 0.4
            elif plot.wobble > 0:
                stretch = 1 - math.sin(plot.wobble / 0.25 * math.pi) * 0.14
            elif plot.stage == RIPE and plot.kind != "B":
                stretch = 1 + 0.035 * (int(self.time * 2.5 + plot.index) % 2)
            if stretch != 1:
                image = Scaled(image, 1 + (1 - stretch) * 0.5, round(stretch * 20) / 20)
            renderer.sprite = image
            plot.parentEntity.position[1] = plot.tile[1] * TILE + 1 - image.get_height() / 2
            if plot.stage == RIPE and int(self.time * 60) % (18 if plot.prize else 40) == plot.index * 5:
                x, y = plot.tile[0] * TILE + 8, plot.tile[1] * TILE
                phase = self.time * 7.3 + plot.index
                currentScene.effects.Spark(x + math.sin(phase) * 13, y - 8 - abs(math.cos(phase * 1.7)) * (100 if plot.kind == "B" else 22),
                                           0, -14, YELLOW if plot.prize else WHITE, 0.5, 2)

    def _PaintPips(self, canvas):
        field = self.field
        for plot in field.plots:
            x, y = plot.tile[0] * TILE + 8, plot.tile[1] * TILE
            for i in range(RIPE):
                filled = plot.kind and i < plot.stage
                color = (YELLOW if plot.prize else GREEN_LIGHT) if filled else DUSK
                pygame.draw.rect(canvas, INK, (x - 7 + i * 5, y + 10, 4, 4))
                canvas.fill(color, (x - 6 + i * 5, y + 11, 2, 2))
            if not plot.kind and field.state == PLAY and any(field.seeds.values()) and not field.demo:
                bob = math.sin(self.time * 4 + plot.index) * 2
                pygame.draw.polygon(canvas, INK, [(x - 5, y - 13 + bob), (x + 5, y - 13 + bob), (x, y - 6 + bob)])
                pygame.draw.polygon(canvas, STRAW, [(x - 3, y - 12 + bob), (x + 3, y - 12 + bob), (x, y - 8 + bob)])
            elif field.state == PLAY and field.farmer and field.WouldCompost(plot, field.farmer.body):
                # Dying here would feed this crop.
                skull = Art("day_left")
                top = y - (22 if plot.kind != "B" else 14) - plot.stage * (6 if plot.kind == "P" else 3)
                canvas.blit(skull, (x - 4, top - 6 + round(math.sin(self.time * 7))))


class HazardSystem(EntitySystem):
    """Draws scythes, crows and crumbling clods. Whether they kill is decided in logic.movement, from the same positions."""
    def __init__(self, field):
        super().__init__([MoverComponent, CrumbleComponent])
        self.field = field

    def OnEnable(self, currentScene : Scene):
        currentScene.effects.painters.append(self._PaintPaths)

    def Update(self, currentScene : Scene):
        field = self.field
        if field.paused:
            return
        time = field.lifeTime
        for component in currentScene.components[MoverComponent]:
            entity, mover = component.parentEntity, component.mover
            entity.position[0], entity.position[1] = mover.PositionAt(time)
            renderer = entity.GetComponent(SpriteRenderer)
            if mover.kind == "scythe":
                renderer.sprite = Frames("scythe", 8)[int(time * 20) % 8]
            else:
                image = Frames("crow", 4)[int(time * 10) % 4]
                renderer.sprite = image if mover.DirectionAt(time) > 0 else Flipped(image)
        crumbled = dict(field.farmer.body.crumbled) if field.farmer else {}
        for clod in currentScene.components[CrumbleComponent]:
            left = crumbled.get(clod.tile)
            renderer = clod.parentEntity.GetComponent(SpriteRenderer)
            x, y = clod.tile[0] * TILE + 8, clod.tile[1] * TILE + 8 - 3
            if left is None or left > 0:
                clod.fallen = False
                renderer.enabled = True
                clod.parentEntity.position[0] = x + (0 if left is None else (int(left * 40) % 2) * 2 - 1)
                clod.parentEntity.position[1] = y
            elif not clod.fallen:
                clod.fallen = True
                renderer.enabled = False
                audio.Play("crumble")
                currentScene.effects.Burst(x, y, [EARTH, EARTH_LIGHT, INK], 14, 50, 420, 0.6, 3, spread=6)

    def _PaintPaths(self, canvas):
        for mover in self.field.terrain.movers:
            (x0, y0), (x1, y1) = mover.start, mover.end
            steps = max(1, int(math.hypot(x1 - x0, y1 - y0) // 10))
            for i in range(steps + 1):
                canvas.fill(INK, (round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps), 2, 2))


class WeatherSystem(EntitySystem):
    """Drifting petals, straw, leaves or snow, and a little parallax on the hills."""
    COUNT = 26

    def __init__(self, field, season):
        super().__init__()
        self.field = field
        self.season = season
        self.time = 0.0
        self.layers = []            # (entity, depth), added by the scene.

    def OnEnable(self, currentScene : Scene):
        currentScene.effects.painters.insert(0, self._Paint)

    def Update(self, currentScene : Scene):
        if self.field.paused:
            return
        self.time += self.game.deltaTime
        farmer = self.field.farmer
        if farmer and farmer.alive:
            offset = (farmer.body.x - SCREEN_WIDTH / 2) / (SCREEN_WIDTH / 2)
            for entity, depth in self.layers:
                goal = SCREEN_WIDTH / 2 - offset * depth
                entity.position[0] += (goal - entity.position[0]) * min(1.0, self.game.deltaTime * 4)

    def _Paint(self, canvas):
        image = Art(("leaf_green", "leaf_gold", "leaf_red", "leaf_snow")[self.season])
        fall = (13, 9, 20, 26)[self.season]
        for i in range(self.COUNT):
            speed = 0.7 + (i * 37 % 10) / 14
            x = (i * 97 + self.time * (14 + i % 5 * 5) + math.sin(self.time * speed + i) * 12) % (SCREEN_WIDTH + 20) - 10
            y = (i * 61 + self.time * fall * speed) % (SCREEN_HEIGHT + 10) - 5
            canvas.blit(image, (x, y))
