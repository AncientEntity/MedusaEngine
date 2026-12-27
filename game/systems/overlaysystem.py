import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game import assets
from game.components.battlecomponents import BallComponent, BeetleComponent
from game.course import BLUE, SUNK, DROWNED, HEIGHT
from game.holes import THUNDER, SPITTER
from game.prefabs import ORDER_GROUND, ORDER_OVERLAY, ORDER_QUEEN, ORDER_DRIVER
from game.systems.ballsystem import BLAST_RADIUS, COSTS
from game.systems.structuresystem import SPITTER_RANGE
from game.ui import CreateCanvas
from engine.components.rendering.spriterenderer import SpriteRenderer

SHADOW = (12, 26, 30, 110)


class OverlaySystem(EntitySystem):
    """Draws everything that isn't a sprite: shadows and rings on the ground, and the aiming line, specks and health bars above."""
    def __init__(self):
        super().__init__([BallComponent, BeetleComponent])
        self.removeOnHeadless = True
        self.time = 0.0
        self.queens = {}
        self.drivers = {}

    def OnEnable(self, currentScene : Scene):
        self.ground = CreateCanvas(currentScene, "Ground marks", ORDER_GROUND)
        self.top = CreateCanvas(currentScene, "Overlay", ORDER_OVERLAY)
        for team in currentScene.commanders:
            x, y = currentScene.nests[team].parentEntity.position
            self.queens[team] = SpriteRenderer(assets.Frames("queen_" + assets.TEAM_NAMES[team], 30, 30)[0], ORDER_QUEEN)
            currentScene.CreateEntity("Queen", [x, y - 6], [self.queens[team]])
            self.drivers[team] = SpriteRenderer(assets.Frames("driver_" + assets.TEAM_NAMES[team], 27, 27)[0], ORDER_DRIVER)
            currentScene.CreateEntity("Driver", [x, y], [self.drivers[team]])

    def Update(self, currentScene : Scene):
        self.time += self.game.deltaTime
        camera = RenderingSystem.instance.cameraPosition
        self.ox, self.oy = 320 - camera[0], 180 - camera[1]
        self.ground.surface.fill((0, 0, 0, 0))
        self.top.surface.fill((0, 0, 0, 0))
        self.DrawGround(currentScene, self.ground.surface)
        self.DrawActors(currentScene)
        self.DrawTop(currentScene, self.top.surface)

    def P(self, x, y):
        return round(x + self.ox), round(y + self.oy)

    def DrawGround(self, scene, surface):
        # The mower's lane
        warning = scene.mower.Warning() if scene.mower else None
        if warning is not None and int(self.time * 5) % 2 == 0:
            x, y = self.P(scene.mower.x, 0)
            pygame.draw.rect(surface, (255, 132, 104, 70), (x - 25, y, 50, HEIGHT))
            for i in range(0, HEIGHT, 24):
                pygame.draw.polygon(surface, (255, 220, 190, 150), [(x - 8, y + i + 6), (x + 8, y + i + 6), (x, y + i + 15)])
        # Shadows
        for beetle in scene.components[BeetleComponent]:
            x, y = self.P(*beetle.parentEntity.position)
            pygame.draw.ellipse(surface, SHADOW, (x - 6, y, 13, 7))
            if beetle.selected:
                pygame.draw.ellipse(surface, (246, 234, 204, 220), (x - 9, y - 6, 19, 15), 1)
        for ball in scene.components[BallComponent]:
            x, y = self.P(ball.roll.x, ball.roll.y)
            pygame.draw.ellipse(surface, SHADOW, (x - 3, y, 7, 4))
        for structure in scene.structures.all:
            if structure.kind == "spitter":
                x, y = self.P(*structure.parentEntity.position)
                pygame.draw.ellipse(surface, SHADOW, (x - 9, y - 1, 19, 9))
        # Cups being taken
        for cup in scene.structures.cups:
            if cup.progress > 0 or cup.contested:
                x, y = self.P(cup.pin.x, cup.pin.y)
                pygame.draw.circle(surface, (12, 26, 30, 130), (x, y), 19, 5)
                color = assets.TEAM_COLORS[cup.claimant] if not cup.contested else assets.CREAM if int(self.time * 6) % 2 else assets.GREY
                steps = int(40 * (cup.progress if not cup.contested else 1))
                for i in range(steps):
                    angle = i / 40 * math.tau - math.pi / 2
                    pygame.draw.circle(surface, color, (x + math.cos(angle) * 17, y + math.sin(angle) * 17), 1.6)
        # Capped cups, which no ball can drop into for now
        for cup in scene.structures.cups:
            if cup.pin.shut > 0:
                x, y = self.P(cup.pin.x, cup.pin.y)
                pygame.draw.ellipse(surface, assets.TEAM_COLORS[cup.owner], (x - 5, y - 3, 11, 6))
                pygame.draw.ellipse(surface, assets.CREAM, (x - 5, y - 3, 11, 6), 1)
        # Last order
        order = scene.player.order
        if order:
            x, y = self.P(order[0], order[1])
            size = 4 + order[2] * 16
            pygame.draw.circle(surface, assets.CREAM, (x, y), size, 1)
            pygame.draw.circle(surface, assets.TEAM_COLORS[BLUE], (x, y), 3)
        # Tees you can play from
        player = scene.player
        if scene.phase == "play" and not scene.paused:
            for structure in scene.structures.all:
                if structure.team == BLUE and structure.kind == "tee":
                    self.TeeRing(surface, *structure.parentEntity.position, player)
            for cup in scene.structures.cups:
                if cup.owner == BLUE:
                    self.TeeRing(surface, cup.pin.x, cup.pin.y, player)
            self.TeeRing(surface, *scene.nests[BLUE].parentEntity.position, player)

    def TeeRing(self, surface, x, y, player):
        x, y = self.P(x, y)
        hover = player.hoverTee and self.P(*player.hoverTee) == (x, y)
        radius = 17 if hover else 12
        color = (*(assets.GOLD if hover else assets.CREAM), 255 if hover else 90)
        for i in range(12):
            angle = i / 12 * math.tau + self.time * (1.6 if hover else 0.4)
            surface.fill(color, (round(x + math.cos(angle) * radius), round(y + math.sin(angle) * radius), 2 if hover else 1, 2 if hover else 1))

    def DrawActors(self, scene):
        for team, renderer in self.queens.items():
            nest = scene.nests[team]
            renderer.enabled = nest.health > 0 and nest.pin.shut <= 0
            name = "queen_" + assets.TEAM_NAMES[team]
            frame = int(self.time * (6 if nest.alarm > 0 else 1.6)) % 2
            renderer.sprite = (assets.White if nest.flash > 0 else assets.Frames)(name, 30, 30)[frame]
        for team, renderer in self.drivers.items():
            me = scene.commanders[team]
            aiming = team == BLUE and scene.player.path
            renderer.enabled = me.swing > 0 or bool(aiming)
            if not renderer.enabled:
                continue
            if me.swing > 0:        # Charges in, then rests a moment
                progress = 1 - me.swing / 0.45
                behind = 9 - 11 * min(progress * 4, 1)
                frame = 2 if progress < 0.4 else 0
            else:
                behind = 14 + 14 * me.pull + (math.sin(self.time * 40) * 0.8 if me.pull > 0.95 else 0)
                frame = int(self.time * 5) % 2
            renderer.sprite = assets.Frames("driver_" + assets.TEAM_NAMES[team], 27, 27)[frame * 16 + assets.Facing(me.swingAngle)]
            renderer.parentEntity.position = [me.tee[0] - math.cos(me.swingAngle) * behind, me.tee[1] - math.sin(me.swingAngle) * behind]

    def DrawTop(self, scene, surface):
        effects = scene.effects
        for beetle in scene.components[BeetleComponent]:
            if beetle.health < beetle.MAX_HEALTH:
                x, y = self.P(*beetle.parentEntity.position)
                self.Bar(surface, x, y - 11, 11, beetle.health / beetle.MAX_HEALTH, assets.TEAM_COLORS[beetle.team])
        for structure in scene.structures.all:
            if structure.health < structure.maxHealth and structure.kind != "nest":
                x, y = self.P(*structure.parentEntity.position)
                self.Bar(surface, x, y - (25 if structure.kind == "spitter" else 18), 15, structure.health / structure.maxHealth, assets.TEAM_COLORS[structure.team])
        for nest in scene.nests.values():       # The queen pulls a lid over herself after a ball gets in
            shut = nest.pin.shut
            if shut > 0 and nest.health > 0:
                x, y = self.P(*nest.parentEntity.position)
                pygame.draw.ellipse(surface, assets.INK, (x - 16, y - 9, 33, 21))
                pygame.draw.ellipse(surface, (164, 120, 80), (x - 15, y - 8, 31, 19))
                pygame.draw.ellipse(surface, assets.TEAM_COLORS[nest.team], (x - 11, y - 6, 23, 14), 2)
                assets.DrawText(surface, str(math.ceil(shut)), x + 1, y - 5, assets.CREAM, 10, 0.5)
        for shot in effects.shots:
            t = shot[4] / shot[5]
            for lag in (0, 0.12, 0.24):
                k = max(t - lag, 0)
                x, y = self.P(shot[0] + (shot[2] - shot[0]) * k, shot[1] + (shot[3] - shot[1]) * k - math.sin(k * math.pi) * 8)
                pygame.draw.circle(surface, shot[6], (x, y), 2.4 - lag * 5)
        for x, y, radius, end, life, start, color in effects.rings:
            t = 1 - life / start
            pygame.draw.circle(surface, (*color[:3], int(255 * (1 - t))), self.P(x, y), int(radius + (end - radius) * (1 - (1 - t) ** 2)), 2)
        fill = surface.fill
        for x, y, z, _, _, _, life, start, color, size in effects.specks:
            fill(color, (round(x + self.ox), round(y - z + self.oy), size, size))
        self.DrawAim(scene, surface)
        if scene.player.box:
            x0, y0 = self.P(*scene.player.box)
            x1, y1 = self.P(*scene.player.mouse)
            area = pygame.Rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            if area.w > 3 or area.h > 3:
                pygame.draw.rect(surface, (92, 158, 244, 50), area)
                pygame.draw.rect(surface, assets.CREAM, area, 1)
        for x, y, text, color, size, life in effects.words:
            px, py = self.P(x, y)
            image = assets.Text(text, color, size)
            px = min(max(px - image.get_width() // 2, 4), 636 - image.get_width())
            surface.blit(image, (px, py))
        if effects.flash > 0:
            surface.fill((255, 246, 214, int(150 * effects.flash)), special_flags=pygame.BLEND_RGBA_ADD)

    def Bar(self, surface, x, y, width, part, color):
        surface.fill(assets.INK, (x - width // 2 - 1, y - 1, width + 2, 4))
        surface.fill(color, (x - width // 2, y, max(round(width * part), 1), 2))

    def DrawAim(self, scene, surface):
        player = scene.player
        if not player.tee or not player.path:
            return
        me = scene.commanders[BLUE]
        path = player.path
        ready = me.dew >= COSTS[me.kind]
        color = assets.CREAM if ready else assets.BAD
        # The line fades out part way, further along for easier handicaps
        shown = len(path) if scene.tutorial else min(max(int(len(path) * scene.lineShown), 3), len(path))
        for i in range(1, shown):
            start, end = self.P(path[i - 1][0], path[i - 1][1] - path[i - 1][2]), self.P(path[i][0], path[i][1] - path[i][2])
            pygame.draw.line(surface, (*color, 150 - 110 * i // shown), start, end)
        march = int(self.time * 9) % 2
        for i in range(march, shown, 2):
            x, y, height = path[i]
            size = 3 if i < shown * 0.6 else 2
            px, py = self.P(x, y - height)
            surface.fill(assets.INK, (px - 1, py - 1, size + 1, size + 1))
            surface.fill(color, (px - 1, py - 1, size, size))
            if height > 4:
                sx, sy = self.P(x, y)
                surface.fill((12, 26, 30, 130), (sx, sy, 2, 1))
        if shown == len(path):
            x, y = self.P(path[-1][0], path[-1][1])
            if player.outcome == SUNK:
                pygame.draw.circle(surface, assets.GOLD, (x, y), 9 + math.sin(self.time * 10) * 1.5, 2)
                assets.DrawText(surface, "In!", x, y - 24, assets.GOLD, 10, 0.5)
            elif player.outcome == DROWNED:
                pygame.draw.line(surface, assets.BAD, (x - 4, y - 4), (x + 4, y + 4), 2)
                pygame.draw.line(surface, assets.BAD, (x - 4, y + 4), (x + 4, y - 4), 2)
            else:
                pygame.draw.circle(surface, color, (x, y), 5, 1)
                reach = {THUNDER: BLAST_RADIUS, SPITTER: SPITTER_RANGE}.get(me.kind)
                if reach:
                    pygame.draw.circle(surface, (*color, 110), (x, y), reach, 1)
        # Power, beside the driver
        x, y = self.P(player.tee[0], player.tee[1])
        y += 22 if player.tee[1] < HEIGHT - 40 else -34
        surface.fill(assets.INK, (x - 21, y - 1, 42, 6))
        hot = (150, 224, 130) if player.power < 0.6 else assets.GOLD if player.power < 0.9 else assets.BAD
        surface.fill(hot, (x - 20, y, int(40 * player.power), 4))
