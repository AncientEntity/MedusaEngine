"""Finds how late the speakers (and the player) are, by asking them to tap along to a metronome."""
import statistics

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.noisecomplaint import controls, pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.scenes.titlescene import CREAM, DIM, GOLD, INK, TitleScene
from game.noisecomplaint.systems.menusystem import Entry, MenuComponent, Panel

TAPS, IGNORE = 12, 2        # The first couple are for finding the beat


class CalibrationSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.errors = []
        self.result = None
        self.mouseWasDown = True

    def Update(self, currentScene):
        if currentScene.transition.busy or self.result is not None:
            return
        if Input.KeyDown(pygame.K_ESCAPE):
            Sfx("back")
            currentScene.Leave()
            return
        down = Input.MouseButtonPressed(0)
        clicked, self.mouseWasDown = down and not self.mouseWasDown, down
        if not (controls.Confirm() or controls.Down("kick") or clicked) or conductor.audioTime < 0.2:
            return
        # Measured against the raw audio clock, so the old setting doesn't matter
        beat = conductor.beatLength
        self.errors.append((conductor.audioTime + beat / 2) % beat - beat / 2)
        currentScene.effects.Ring(0, 87, GOLD, 40)
        if len(self.errors) >= TAPS:
            self.result = int(round(max(-0.1, min(0.3, statistics.median(self.errors[IGNORE:]))) * 200) * 5)
            Sfx("unlock")
            currentScene.Finish(self.result)


class CalibrationScene(BaseScene):
    def __init__(self):
        self.calibration = CalibrationSystem()
        super().__init__("Calibration", "click", [self.calibration], restart=True)

    def Build(self):
        self.Backdrop("bedroom")
        self.Canvas("Metronome", self.Draw, 50)
        self.menu = MenuComponent(240, 206, 17, 0.5)
        self.CreateEntity("Menu", [0, 0], [self.menu])

    def Finish(self, offset):
        def Use():
            save["offset"] = offset
            save.Write()
            self.Leave()

        def Again():
            self.menu.Close()
            self.calibration.errors.clear()
            self.calibration.result = None
        self.menu.Open([Entry(f"USE {offset} MS", Use), Entry("TRY AGAIN", Again), Entry(f"KEEP {save['offset']} MS", self.Leave)])

    def Leave(self):
        TitleScene.startOnSettings = True
        self.transition.Go(TitleScene)

    def Draw(self, target):
        Panel(target, (70, 24, 340, 234))
        pixelfont.Draw(target, "CALIBRATION", 240, 38, GOLD, 2, 0.5, INK)
        taps = self.calibration.errors
        if self.calibration.result is None:
            pixelfont.Draw(target, "CLOSE YOUR EYES AND TAP ALONG", 240, 62, CREAM, 1, 0.5)
            pixelfont.Draw(target, "SPACE, J, K OR CLICK. TRUST YOUR EARS.", 240, 76, DIM, 1, 0.5)
        else:
            spread = statistics.pstdev(taps[IGNORE:]) * 1000
            pixelfont.Draw(target, f"YOU HEAR IT {self.calibration.result} MS LATE", 240, 62, CREAM, 1, 0.5)
            pixelfont.Draw(target, f"STEADINESS: +/-{spread:.0f} MS {'(LOVELY)' if spread < 25 else '(FINE)' if spread < 50 else '(MAYBE TRY AGAIN)'}", 240, 76, DIM, 1, 0.5)
        # A deliberately vague pendulum: watching it closely would spoil the measurement
        pygame.draw.circle(target, INK, (240, 120), 26)
        pygame.draw.circle(target, (92, 70, 140), (240, 120), 24)
        for i in range(TAPS):
            x = 240 + (i - (TAPS - 1) / 2) * 18
            pygame.draw.circle(target, INK, (x, 164), 6)
            pygame.draw.circle(target, GOLD if i < len(taps) else (84, 70, 104), (x, 164), 4)
        pygame.draw.line(target, DIM, (140, 188), (340, 188))
        pygame.draw.line(target, CREAM, (240, 182), (240, 194))
        for error in taps[IGNORE:]:
            pygame.draw.rect(target, GOLD, (round(240 + max(-100, min(100, error * 400))) - 1, 184, 2, 9))
        if self.calibration.result is None:
            pixelfont.Draw(target, "EARLY", 134, 185, DIM, 1, 1)
            pixelfont.Draw(target, "LATE", 346, 185, DIM)
            pixelfont.Draw(target, "ESC: BACK", 240, 224, DIM, 1, 0.5)
