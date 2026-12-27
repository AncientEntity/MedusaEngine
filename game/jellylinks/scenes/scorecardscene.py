import math

import pygame

from engine.ecs import EntitySystem
from game.jellylinks import menus, ui
from game.jellylinks.assets import Frames, Image
from game.jellylinks.course.holes import COURSES, CoursePar
from game.jellylinks.save import MedalFor, save, session
from game.jellylinks.scenes.basescene import BaseScene
from game.jellylinks.sound import PlayJingle, PlaySound

ROW_TIME = 0.32


class ScorecardSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.time = -0.6
        self.shownRows = 0
        self.medalShown = False

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        canvas = currentScene.canvas.surface
        course = COURSES[currentScene.courseIndex]
        canvas.blit(Image("background_" + course["theme"]), (-40, -30))
        ui.DrawText(canvas, course["name"], (320, 8), 4, ui.GOLD)
        canvas.blit(ui.Panel(330, 232, ui.PANEL_DARK), (20, 54))
        for label, x in (("Hole", 34), ("Par", 256), ("You", 312)):
            ui.DrawText(canvas, label, (x, 62), 1, ui.GOLD, align="left" if x == 34 else "center")

        rows = max(0, min(len(course["holes"]), int(self.time / ROW_TIME)))
        if rows > self.shownRows:
            self.shownRows = rows
            PlaySound(currentScene, "tally")
        for i in range(rows):
            hole, strokes = course["holes"][i], currentScene.strokes[i]
            y = 80 + i * 22
            ui.DrawText(canvas, f"{i + 1}. {hole['name']}", (34, y), 1, align="left")
            ui.DrawText(canvas, str(hole["par"]), (256, y), 1, ui.GREY)
            ui.DrawText(canvas, str(strokes), (312, y), 1, ui.GREEN if strokes < hole["par"] else ui.WHITE if strokes == hole["par"] else ui.PINK)
        if self.time > ROW_TIME * 7.5:
            if currentScene.penalty:
                ui.DrawText(canvas, "Continues", (34, 216), 1, ui.PINK, align="left")
                ui.DrawText(canvas, f"+{currentScene.penalty}", (312, 216), 1, ui.PINK)
            ui.DrawText(canvas, "Total", (34, 240), 2, align="left")
            ui.DrawText(canvas, str(CoursePar(currentScene.courseIndex)), (256, 240), 2, ui.GREY)
            ui.DrawText(canvas, str(currentScene.total), (312, 240), 2, ui.GOLD)
            if currentScene.isBest:
                ui.DrawText(canvas, "New best!", (184, 266), 1, ui.GREEN)
        medal = MedalFor(currentScene.courseIndex, currentScene.total)
        if self.time > ROW_TIME * 9:
            if not self.medalShown:
                self.medalShown = True
                PlaySound(currentScene, "medal")
                PlayJingle(currentScene, "fanfare")
                currentScene.ShowButton()
            pose = 3 + int(self.time * 3) % 2
            hop = abs(math.sin(self.time * 5)) * 12
            ui.DrawCentered(canvas, Frames("bloop_big", 144, 128)[pose], (490, 216 - hop))
            icon = pygame.transform.scale(ui.Icon(medal), (60, 60))
            ui.DrawCentered(canvas, icon, (490, 100))
            ui.DrawText(canvas, {"gold": "Gold medal!", "silver": "Silver medal!", "bronze": "Bronze medal!"}[medal], (490, 134), 2, ui.CREAM)
        else:
            ui.DrawCentered(canvas, Frames("bloop_big", 144, 128)[int(self.time * 2) % 2], (490, 216))


class ScorecardScene(BaseScene):
    def __init__(self):
        super().__init__([])
        self.systems.insert(self.systems.index(self.menus), ScorecardSystem())
        self.name = "Scorecard"
        # Copied, as leaving starts a new session while this is still on screen
        self.courseIndex = session.course
        self.strokes = session.strokes[:]
        self.penalty = session.penalty
        self.total = session.Total()
        self.isBest = save.RecordCourse(self.courseIndex, self.total)

    def ShowButton(self):
        isEnd = self.courseIndex == len(COURSES) - 1
        self.menus.Open(menus.Column([("The End?" if isEnd else "Onward!", self.Leave)], 138, 180, 30))

    def Leave(self):
        if self.transition.IsBusy():
            return
        if self.courseIndex == len(COURSES) - 1:
            from game.jellylinks.scenes.creditsscene import CreditsScene
            self.GoTo(CreditsScene)
        else:
            from game.jellylinks.scenes.coursescene import CourseScene
            session.Start(self.courseIndex + 1)
            self.GoTo(CourseScene)
