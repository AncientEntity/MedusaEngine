"""Draws the information that sits on the table: aim, telegraphs, health, charge, prices and labels."""
import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.flipcrawl import assets, pixelfont
from game.flipcrawl.monsters import BOSS_MOVES
from game.flipcrawl.rooms import DOORS
from game.flipcrawl.settings import *
from game.flipcrawl.systems.director import ItemInfo


class PainterSystem(EntitySystem):
    """Has no Update: FxSystem calls Paint, once its canvases are clean."""

    def Paint(self, scene, under, over):
        time = scene.clock.time
        blink = time * 5 % 1 < 0.6
        self._PaintLanes(scene, under)
        self._PaintMonsters(scene, under, over, blink)
        self._PaintBalls(scene, under, over, time)
        if scene.director.awaitingLaunch and scene.director.state == "launch":
            self._PaintLaunch(scene, under, over, time)
        self._PaintPrizes(scene, over)
        if scene.director.phase == "doors":
            self._PaintDoors(scene, over, time)
        self._PaintWebs(scene, over)
        self._PaintBoss(scene, over)
        if scene.pinball.tilt:
            side = "<" if scene.pinball.tilt < 0 else ">"
            turns = abs(scene.pinball.tilt)
            if blink:
                pixelfont.Write(over, f"{side * 3}  TILT {turns}  {side * 3}", 112, 206, Pal.PINK, 0.5)
        if scene.director.hint:
            width = pixelfont.Width(scene.director.hint) + 10
            left = 112 - width // 2
            over.fill(Pal.BLACK, (left, 304, width, 13))
            over.fill(Pal.TEAL, (left, 304, width, 1))
            pixelfont.Write(over, scene.director.hint, 113, 307, Pal.WHITE, 0.5, shadow=None)

    def _PaintLanes(self, scene, under):
        for side, ready in enumerate(scene.pinball.kickbacks):
            image = assets.Picture("gargoyle") if ready else assets.Styled("gargoyle", "dim")
            under.blit(image.GetSprite(), (8 if side == 0 else 200, 294))
        for side, flash in enumerate(scene.pinball.slingFlash):
            if flash > 0:
                image = assets.Surface("sling")
                if side == 1:
                    image = pygame.transform.flip(image, True, False)
                over = scene.fx.over.surface
                over.blit(image, (35 if side == 0 else 161, 218))

    def _PaintMonsters(self, scene, under, over, blink):
        danger = False
        for monster in scene.turns.monsters:
            x, y = monster.disc.x, monster.disc.y
            size = 34 if monster.isBoss else 12
            lift = 16 if monster.isBoss else 5
            pygame.draw.ellipse(under, Pal.BLACK + (110,), (x - size / 2, y + lift, size, size // 3 + 1))
            if monster.isBoss or monster.dropTime > 0:
                continue
            if scene.turns.WillStrike(monster):
                danger = True
                if blink:
                    pygame.draw.rect(under, Pal.RED + (150,), (x - 8, y - 8, 16, 16))
                    pixelfont.Write(over, "!", x + 1, y - 17, Pal.RED, 0.5)
            elif monster.kind.every > 1 or monster.kindName == "egg":
                left = 3 - monster.turnsAlive if monster.kindName == "egg" else scene.turns.TurnsUntilAct(monster)
                color = Pal.ORANGE if left == 1 else Pal.FOG
                for i in range(max(1, left)):       # One dot for each turn until it acts
                    over.fill(Pal.BLACK, (x - left * 2 + i * 4 - 1, y - 12, 4, 4))
                    over.fill(color, (x - left * 2 + i * 4, y - 11, 2, 2))
            if monster.maxHp > 1:
                width = monster.maxHp * 3 + 1
                left = int(x - width / 2)
                over.fill(Pal.BLACK, (left, y + 7, width, 4))
                for i in range(monster.maxHp):
                    over.fill(Pal.RED if i < monster.hp else Pal.DUSK, (left + 1 + i * 3, y + 8, 2, 2))
            if monster.burning:
                over.fill(Pal.ORANGE, (x + 5, y - 8 + (1 if blink else 0), 2, 3))
        color = Pal.RED if (danger and blink) or scene.turns.turnFlash > 0 else Pal.WINE
        for x in range(9, 215, 8):
            under.fill(color, (x, DANGER_Y, 5, 2 if danger else 1))

    def _PaintBalls(self, scene, under, over, time):
        for component in scene.pinball.balls:
            ball = component.ball
            hot = component.charge
            color = (Pal.STONE, Pal.TEAL, Pal.TEAL, Pal.GOLD, Pal.GOLD, Pal.ORANGE, Pal.RED)[min(6, hot)]
            count = len(component.trail)
            for i, (x, y) in enumerate(component.trail):
                radius = int(1 + 3.5 * i / max(1, count))
                pygame.draw.circle(under, color + (30 + 100 * i // max(1, count),), (int(x), int(y)), radius)
            shot = scene.pinball.PredictShot(component) if scene.director.AcceptsInput() else None
            for i, (x, y) in enumerate(shot or ()):     # Aim, fading out ahead of the ball
                if y < ball.y - 8:
                    under.fill(Pal.BLACK + (200 - i * 12,), (int(x) - 2, int(y) - 2, 4, 4))
                    under.fill(Pal.GOLD + (255 - i * 13,), (int(x) - 1, int(y) - 1, 2, 2))
            for i in range(hot):                    # Charge orbits the ball
                angle = time * 6 + i * math.tau / hot
                x, y = ball.x + math.cos(angle) * 9, ball.y + math.sin(angle) * 9
                over.fill(Pal.BLACK, (int(x) - 2, int(y) - 2, 4, 4))
                over.fill(color, (int(x) - 1, int(y) - 1, 2, 2))
            if component.grace > 0 and scene.director.phase == "fight" and (component.grace > 1 or time * 8 % 1 < 0.5):
                pygame.draw.circle(over, Pal.TEAL, (int(ball.x), int(ball.y)), 9, 1)

    def _PaintLaunch(self, scene, under, over, time):
        x, y = LAUNCH_POS
        aim = scene.director.aim
        for radius, color in ((14, Pal.PINE), (11, Pal.TEAL)):
            pygame.draw.circle(under, color, (x, y), radius + int(math.sin(time * 5) * 1.5), 1)
        for i in range(2, 9):
            dotX, dotY = x + math.sin(aim) * i * 9, y - math.cos(aim) * i * 9
            size = 3 if (i + int(time * 10)) % 4 == 0 else 2
            over.fill(Pal.BLACK, (int(dotX) - 1, int(dotY) - 1, size + 2, size + 2))
            over.fill(Pal.WHITE if size == 3 else Pal.TEAL, (int(dotX), int(dotY), size, size))
        ball = assets.Frame("ball_" + scene.run.hero, int(aim * 8) % 16, 16).GetSprite()
        over.blit(ball, (x - 8, y - 8))

    def _PaintPrizes(self, scene, over):
        for pedestal in scene.director.pedestals:
            x, y = int(pedestal.disc.x), int(pedestal.disc.y)
            name = ItemInfo(pedestal.item)[0].split(" ")
            for i, word in enumerate(name):
                pixelfont.Write(over, word, x, y + 16 + i * 9, Pal.BONE, 0.5)
            if pedestal.price:
                afford = scene.run.gold >= pedestal.price
                pixelfont.Write(over, f"{pedestal.price}g", x, y + 17 + len(name) * 9, Pal.GOLD if afford else Pal.RED, 0.5)

    def _PaintDoors(self, scene, over, time):
        bounce = int(abs(math.sin(time * 4)) * 3)
        for door in scene.director.doors:
            x = DOOR_X[door.index]
            label = DOORS[scene.director.DoorKind(door)][0]
            pixelfont.Write(over, label, x, 38 + bounce, Pal.RED if label == "BOSS" else Pal.WHITE, 0.5)
            pygame.draw.polygon(over, Pal.GOLD, [(x - 4, 35 + bounce), (x + 4, 35 + bounce), (x, 31 + bounce)])

    def _PaintWebs(self, scene, over):
        for side, webbed in enumerate(scene.controls.webbed):
            if not webbed:
                continue
            flipper = scene.pinball.table.flippers[side]
            tipX, tipY = flipper.Tip()
            for t in (0.15, 0.4, 0.65, 0.9):
                x, y = flipper.x + (tipX - flipper.x) * t, flipper.y + (tipY - flipper.y) * t
                pygame.draw.line(over, Pal.WHITE, (x - 4, y - 6), (x + 4, y + 6))
                pygame.draw.line(over, Pal.WHITE, (x + 4, y - 6), (x - 4, y + 6))
            pygame.draw.line(over, Pal.FOG, (flipper.x, flipper.y - 5), (tipX, tipY - 4))
            pygame.draw.line(over, Pal.FOG, (flipper.x, flipper.y + 5), (tipX, tipY + 4))

    def _PaintBoss(self, scene, over):
        boss = scene.director.boss
        if not boss:
            return
        over.fill(Pal.BLACK, (28, 1, 168, 22))
        over.fill(Pal.WINE, (30, 14, 164, 7))
        over.fill(Pal.RED, (30, 14, int(164 * max(0, boss.hp) / boss.maxHp), 7))
        over.fill(Pal.PINK, (30, 14, int(164 * max(0, boss.hp) / boss.maxHp), 1))
        pixelfont.Write(over, boss.boss.title, 112, 4, Pal.BONE, 0.5)
        if boss.dropTime <= 0:
            x, y = boss.disc.x, boss.disc.y
            text = "NEXT: " + BOSS_MOVES[boss.NextMove()]
            pixelfont.Write(over, text, Clamp(x, 60, 164), y + 22, Pal.ORANGE if boss.raging else Pal.FOG, 0.5)
            if boss.guard:
                pygame.draw.arc(over, Pal.SKY, (x - 24, y - 20, 48, 46), math.pi * 1.1, math.pi * 1.9, 3)
