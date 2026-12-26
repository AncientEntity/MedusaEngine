"""What the player reads the house by: smell haze, sight cones, shadows, bubbles, progress bars and prompts."""
import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.hushpuppies.assets import Art
from game.hushpuppies.components.actors import DogComponent, ItemComponent
from game.hushpuppies.components.kitchen import StationComponent
from game.hushpuppies.constants import (COLS, ROWS, TILE, VIEW_H, VIEW_W, AMBER, CREAM, INK, LIME, MIST, NIGHT, ORANGE, RED,
                            SLATE, TileAt, TileCentre)
from game.hushpuppies.systems.catsystem import CatSystem
from game.hushpuppies.systems.dogsystem import AWAKE
from game.hushpuppies.systems.kitchensystem import CHOP_TIME, FAN_TIME
from game.hushpuppies.systems.smellsystem import NOTICE
from game.hushpuppies.ui import text

RAYS = 14
DAWN_GLOW = 40          # Seconds before dawn that the light starts to change
OX, OY = VIEW_W // 2, VIEW_H // 2


class OverlaySystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.smallHaze = None
        self.hazeVersion = -1

    def Update(self, currentScene : Scene):
        self.DrawHaze(currentScene)
        self.DrawGround(currentScene)
        self.DrawAbove(currentScene)

    def DrawHaze(self, currentScene):
        smell = currentScene.smell
        if smell.version == self.hazeVersion:
            return
        self.hazeVersion = smell.version
        if self.smallHaze is None:
            self.smallHaze = pygame.Surface((COLS, ROWS), pygame.SRCALPHA)
        small = self.smallHaze
        small.fill(LIME + (0,))
        for tile, amount in smell.field.items():
            if amount > NOTICE * 0.4:
                if amount < NOTICE:
                    alpha = 34      # Too thin for most noses, but not for a hound's
                else:
                    alpha = min(215, 104 + int((amount - NOTICE) * 95))
                small.set_at(tile, LIME + (alpha,))
        pygame.transform.smoothscale(small, (COLS * TILE, ROWS * TILE), currentScene.hazeCanvas)

    def DrawGround(self, currentScene):
        canvas = currentScene.groundCanvas
        # The floor warms up as dawn gets close
        dawn = max(0.0, min(1.0, 1 - currentScene.night.clock / DAWN_GLOW))
        canvas.fill(ORANGE + (int(70 * dawn),))
        grid = currentScene.grid

        for dog in currentScene.components[DogComponent]:
            x, y = dog.parentEntity.position
            pygame.draw.ellipse(canvas, INK + (110,), (x + OX - 8, y + OY + 1, 16, 6))
            if dog.state not in AWAKE or currentScene.night.isOver:
                continue
            reach = dog.breedInfo.sight * TILE
            isChasing = dog.state == "chase"
            colour = RED if isChasing or dog.awareness > 0.6 else ORANGE if dog.awareness > 0 else AMBER
            points = [(x + OX, y + OY)]
            half = dog.breedInfo.halfAngle
            for i in range(RAYS + 1):
                angle = math.radians(dog.angle - half + 2 * half * i / RAYS)
                cos, sin = math.cos(angle), math.sin(angle)
                length = 6
                while length < reach and not grid.BlocksSight(TileAt((x + cos * length, y + sin * length))):
                    length += 5
                length = min(length, reach)
                points.append((x + OX + cos * length, y + OY + sin * length))
            pygame.draw.polygon(canvas, colour + (62 if not isChasing else 95,), points)
            pygame.draw.aalines(canvas, colour + (150,), False, points[1:])

        cat = currentScene.cat
        if cat.box is None and cat.goneTimer <= 0:
            x, y = cat.parentEntity.position
            pygame.draw.ellipse(canvas, INK + (110,), (x + OX - 6, y + OY + 2, 12, 5))
        for item in currentScene.components[ItemComponent]:
            x, y = item.parentEntity.position
            pygame.draw.ellipse(canvas, INK + (90,), (x + OX - 5, y + OY + 1, 10, 4))

    def DrawAbove(self, currentScene):
        """Drawn on the effects canvas, which FxSystem has just cleared."""
        canvas = currentScene.fxCanvas
        for station in currentScene.components[StationComponent]:
            if station.kind == "stove" and station.contents:
                self.DrawStove(currentScene, canvas, station)
            elif station.isOn:
                x, y = TileCentre(*station.tile)
                self.Bar(canvas, x + OX, y + OY - 18, 16, station.runTime / FAN_TIME, LIME)
        for dog in currentScene.components[DogComponent]:
            self.DrawDogBubble(currentScene, canvas, dog)
        if not currentScene.isIntro and not currentScene.night.isOver:
            self.DrawPrompt(currentScene, canvas)

    def Bar(self, canvas, x, y, width, fraction, colour):
        canvas.fill(INK, (x - width // 2 - 1, y - 1, width + 2, 5))
        canvas.fill(SLATE, (x - width // 2, y, width, 3))
        canvas.fill(colour, (x - width // 2, y, round(width * fraction), 3))

    def DrawStove(self, currentScene, canvas, stove):
        x, y = TileCentre(*stove.tile)
        x, y = x + OX, y + OY
        # What's in the pan, unless there isn't room above it
        top = y - 27 if stove.tile[1] > 1 else y + 11
        if stove.isBurnt:
            if int(currentScene.time * 4) % 2:
                canvas.blit(Art("ui_burnt"), (x - 6, top))
            return
        if stove.IsDone():
            if stove.over > 4 and int(currentScene.time * 7) % 2:
                canvas.blit(Art("ui_burnt"), (x - 6, top - 1))
            else:
                bob = round(math.sin(currentScene.time * 6) * 1.5)
                canvas.blit(Art("dish_" + stove.dish), (x - 8, top - 3 + bob))
            self.Bar(canvas, x, top + 13, 16, stove.BurnFraction(), RED if stove.over > 4 else ORANGE)
            return
        width = 11 * len(stove.contents)
        for i, key in enumerate(stove.contents):
            canvas.blit(Art("mini_" + key.replace("*", "_cut")), (x - width // 2 + i * 11, top + 1))
        if (stove.dish is None or stove.isWaiting) and stove.progress >= stove.Total():
            if int(currentScene.time * 3) % 2:     # Waiting for the rest of the recipe
                text.Draw(canvas, "+?", (x, top + 10), AMBER, outline=INK, align=0.5)
        else:
            self.Bar(canvas, x, top + 13, 16, stove.progress / stove.Total(), LIME)

    def DrawDogBubble(self, currentScene, canvas, dog):
        x, y = dog.parentEntity.position
        x, y = round(x + OX), round(y + OY)
        if dog.state == "nap":
            self.Bar(canvas, x, y - 17, 18, dog.timer / dog.napTotal, LIME)
        elif dog.state == "eat":
            self.Bar(canvas, x, y - 22, 18, 1 - dog.timer / dog.napTotal, AMBER)
        if dog.state in ("nap", "sleep"):
            for i in range(2):
                t = (currentScene.time * 0.6 + i * 0.5) % 1
                text.Draw(canvas, "z" if i else "Z", (x + 6 + t * 7, y - 12 - t * 12), MIST, outline=INK,
                          alpha=int(255 * (1 - t)))
            return
        if dog.bubbleTimer > 0:
            pop = min(1.0, (dog.bubbleTimer * 1.0) / 0.1)
            canvas.blit(Art("bubble_" + dog.bubble), (x - 7, y - 32 + round((1 - pop) * 4)))
        elif 0 < dog.awareness < 1 and dog.state in AWAKE:
            # Fills up as it makes up its mind
            canvas.blit(Art("bubble_eye"), (x - 7, y - 32))
            height = round(9 * dog.awareness)
            canvas.fill(RED, (x + 9, y - 21 - height, 2, height))

    def DrawPrompt(self, currentScene, canvas):
        cats = currentScene.GetSystemByClass(CatSystem)
        cat = currentScene.cat
        if cat.box:
            self.PromptAt(canvas, TileCentre(*cat.box.tile), "Climb out", True)
            return
        if cats.action is None or cat.goneTimer > 0:
            return
        target = cats.target
        position = TileCentre(*target.tile) if hasattr(target, "tile") else target.parentEntity.position
        x, y = round(position[0] + OX), round(position[1] + OY)
        beat = 1 if int(currentScene.time * 3) % 2 else 0
        colour = CREAM if cats.action.run else MIST
        for sx in (-1, 1):
            for sy in (-1, 1):
                cornerX, cornerY = x + sx * (8 + beat), y + sy * (8 + beat)
                canvas.fill(colour, (min(cornerX, cornerX - sx * 3), cornerY, 4, 1))
                canvas.fill(colour, (cornerX, min(cornerY, cornerY - sy * 3), 1, 4))
        if cats.action.hold and cat.chop > 0:
            self.Bar(canvas, x, y - 20, 20, cat.chop / CHOP_TIME, AMBER)
            return
        self.PromptAt(canvas, position, ("Hold: " if cats.action.hold else "") + cats.action.label,
                      cats.action.run is not None)

    def PromptAt(self, canvas, position, label, isUsable):
        width = text.Width(label) + (15 if isUsable else 4)
        x = max(3, min(VIEW_W - width - 3, round(position[0] + OX - width / 2)))
        y = round(position[1] + OY + 13)
        if y > VIEW_H - 13:
            y = round(position[1] + OY - 40)
        text.Panel(canvas, (x - 2, y, width + 3, 12), NIGHT, SLATE)
        if isUsable:
            pygame.draw.rect(canvas, AMBER, (x, y + 2, 10, 8), border_radius=2)
            text.Draw(canvas, "E", (x + 3, y + 1), INK)
        text.Draw(canvas, label, (x + (13 if isUsable else 2), y + 1), CREAM if isUsable else MIST)
