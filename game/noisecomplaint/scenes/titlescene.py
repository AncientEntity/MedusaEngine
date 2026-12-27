import math
import random

import pygame

from engine.ecs import EntitySystem
from engine.tools.platform import IsPlatformWeb
from game.arcade.launcher import OpenArcade
from game.noisecomplaint import assets, pixelfont
from game.noisecomplaint.opponents import OPPONENTS
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.systems.menusystem import Entry, MenuComponent, Panel, SettingsEntries
from game.noisecomplaint.windowmode import Unmaximize

INK, CREAM, GOLD, DIM = (27, 18, 38), (250, 246, 236), (255, 214, 96), (168, 156, 190)
TOWER_X, FLOOR_H = 260, 47      # Top left of the block in the view, height of a storey
# Floors from the top: which opponent lives there
FLOORS = (4, 3, 2, 1, 5)


def FloorTop(floor):
    return 29 + floor * FLOOR_H


def DrawWindows(target, selected=None):
    """Each noisy neighbour's window glows and thumps. Once you have paid them a visit, it goes dark."""
    pulse = conductor.Pulse(2)
    for floor, index in enumerate(FLOORS):
        opponent = OPPONENTS[index]
        rect = pygame.Rect(TOWER_X + 16, FloorTop(floor) - 2, 78, 32)
        beaten = save["beaten"] >= index
        locked = index > save["beaten"] + 1
        home = index == 5
        pygame.draw.rect(target, INK, rect.inflate(4, 4))
        if beaten or home and locked:
            pygame.draw.rect(target, (40, 38, 74), rect)
            pixelfont.Draw(target, "Z" if beaten else "", rect.x + 50 + math.sin(conductor.beat) * 2, rect.y + 14, (120, 116, 170))
            pixelfont.Draw(target, "Z" if beaten else "", rect.x + 58 + math.sin(conductor.beat + 1) * 2, rect.y + 6, (120, 116, 170))
        else:
            glow = tuple(int(c * (0.62 + 0.2 * pulse)) for c in opponent.color)
            pygame.draw.rect(target, glow, rect)
            # Silhouette, bobbing along
            sprite = assets.Fighter(opponent.key).Get("win0" if conductor.beat % 2 < 1 else "win1", -1, (44, 28, 58)).GetSprite()
            clip = target.get_clip()
            target.set_clip(rect)
            target.blit(sprite, (rect.x - 46, rect.y + 7 - sprite.get_bounding_rect().top + round(pulse * 2)))
            target.set_clip(clip)
        pygame.draw.line(target, INK, (rect.x + 38, rect.y), (rect.x + 38, rect.bottom), 1)
        pygame.draw.rect(target, (196, 150, 140), (rect.x - 4, rect.bottom + 1, rect.width + 8, 4))
        if selected == floor:
            pygame.draw.rect(target, GOLD, rect.inflate(6 + round(pulse * 2) * 2, 6 + round(pulse * 2) * 2), 2)


class RacketSystem(EntitySystem):
    """Music notes leak out of every window that is still loud."""
    def __init__(self):
        super().__init__([])
        self.lastBeat = 0

    def Update(self, currentScene):
        beat = int(conductor.beat * 2)
        if beat == self.lastBeat:
            return
        self.lastBeat = beat
        loud = [(f, i) for f, i in enumerate(FLOORS) if i > save["beaten"] and not (i == 5 and save["beaten"] < 4)]
        if loud:
            floor, index = random.choice(loud)
            currentScene.effects.Notes(TOWER_X + 20 - 240 + random.uniform(0, 60), 72 - (FloorTop(floor) - 135), OPPONENTS[index].color)


class TitleScene(BaseScene):
    startOnSettings = False

    def __init__(self):
        super().__init__("Title", "menu", [RacketSystem()])

    def Build(self):
        self.Backdrop("tower_dawn" if save["finished"] else "tower")
        self.Canvas("Windows", DrawWindows, 1)
        self.Canvas("Logo", self.DrawLogo, 100)
        self.menu = MenuComponent(18, 128, 17, 0.0)
        self.CreateEntity("Menu", [0, 0], [self.menu])
        self.menu.Open(self.Main())
        if TitleScene.startOnSettings:
            TitleScene.startOnSettings = False
            self.OpenSettings()

    def Main(self):
        return [Entry("PLAY" if not save["beaten"] else "CONTINUE", self.Play), Entry("HOW TO PLAY", self.Lesson),
                Entry("SETTINGS", self.OpenSettings), Entry("ALL GAMES", self.Leave)]

    def Leave(self):
        if not IsPlatformWeb():
            Unmaximize()        # The arcade's window has its own size
        OpenArcade(self.game)

    def OpenSettings(self):
        self.menu.Open(SettingsEntries(self.game, self.menu, self.Calibrate, danger=True))

    def Play(self):
        from game.noisecomplaint.scenes.lessonscene import LessonScene
        from game.noisecomplaint.scenes.towerscene import TowerScene
        self.transition.Go(TowerScene if save["lessonDone"] else LessonScene)

    def Lesson(self):
        from game.noisecomplaint.scenes.lessonscene import LessonScene
        self.transition.Go(LessonScene)

    def Calibrate(self):
        from game.noisecomplaint.scenes.calibrationscene import CalibrationScene
        self.transition.Go(CalibrationScene)

    def DrawLogo(self, target):
        pulse = conductor.Pulse(3)
        shake = lambda: random.choice((-1, 0, 1)) if pulse > 0.6 else 0
        x = 18
        for i, letter in enumerate("NOISE"):
            c = GOLD if i % 2 == 0 else (255, 160, 90)
            x += pixelfont.Draw(target, letter, x + shake(), 26 + shake(), c, 6, 0, INK, bold=True, shadow=INK) + 5
        pixelfont.Draw(target, "COMPLAINT", 18, 77, CREAM, 3, 0, INK, bold=True, shadow=INK)
        if len(self.menu.pages) == 1:
            pixelfont.Draw(target, "IT IS SUNDAY. GO BACK TO BED." if save["finished"] else "IT IS 3 AM. YOU HAVE WORK IN THE MORNING.", 18, 108, (206, 196, 230), 1, 0, INK)
            pixelfont.Draw(target, "W/S AND ENTER, OR THE MOUSE", 18, 254, DIM, 1, 0, INK)
        else:
            Panel(target, (10, 102, 236, 164), alpha=200)
            hint = self.menu.entries[self.menu.index].hint or "SETTINGS"
            pixelfont.Draw(target, hint, 18, 108, (206, 196, 230), 1, 0, INK)
