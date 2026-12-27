import math

import pygame

from engine.ecs import EntitySystem
from game.jellylinks import ui
from game.jellylinks.assets import Image
from game.jellylinks.components.menuitem import MenuItem
from game.jellylinks.course.coursebaker import BakedCourse
from game.jellylinks.course.holeloader import BuildHole
from game.jellylinks.course.holes import COURSES, CoursePar
from game.jellylinks.save import MedalFor, save, session
from game.jellylinks.scenes.basescene import BaseScene
from game.jellylinks.sound import Music

CARD_SIZE = (186, 176)


class CourseSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.time = 0.0

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        canvas = currentScene.canvas.surface
        theme = COURSES[currentScene.shown]["theme"]
        canvas.blit(Image("background_" + theme), (-40 + round(math.sin(self.time * 0.2) * 20), -30))
        for i in range(16):
            y = 370 - (self.time * (12 + i * 5 % 13) + i * 71) % 390
            canvas.blit(ui.Effect("bubble_small"), (round(i * 43 + math.sin(self.time + i) * 8), round(y)))
        ui.DrawText(canvas, "Pick a Course" if currentScene.picked is None else COURSES[currentScene.picked]["name"], (320, 12), 4, ui.GOLD)
        if currentScene.picked is not None:
            self._DrawCourse(canvas, currentScene)
        if currentScene.note:
            ui.DrawText(canvas, currentScene.note, (320, 286), 1, ui.PINK)

    def _DrawCourse(self, canvas, currentScene):
        course = COURSES[currentScene.picked]
        canvas.blit(ui.Panel(560, 236, ui.PANEL_DARK), (40, 58))
        ui.DrawText(canvas, course["blurb"], (320, 66), 1, ui.CREAM)
        best = save.courseBest.get(str(currentScene.picked))
        text = f"Course par {CoursePar(currentScene.picked)}" + (f"     Best {best}" if best else "")
        ui.DrawText(canvas, text, (320, 82), 1, ui.GOLD)
        medal = MedalFor(currentScene.picked, best)
        if medal:
            for side in (-1, 1):
                ui.DrawCentered(canvas, ui.Icon(medal), (320 + side * 200, 80))
        ui.DrawText(canvas, "Or practise a hole you've finished:", (320, 152), 1, ui.GREY)


class CourseScene(BaseScene):
    def __init__(self):
        super().__init__([])
        self.systems.insert(self.systems.index(self.menus), CourseSystem())
        self.name = "Course Select"
        self.shown = session.course     # The background to show
        self.picked = None
        self.note = None
        self.thumbnails = {}

    def Init(self):
        super().Init()
        Music.Play("title")
        self.ShowCourses(session.course)

    # ---- Picking a course ----
    def ShowCourses(self, selected=0):
        self.picked = None
        self.note = None
        items = []
        for i, course in enumerate(COURSES):
            unlocked = save.IsCourseUnlocked(i)
            items.append(MenuItem(course["name"], ((i - 1) * 202, -14), CARD_SIZE, onSelect=lambda i=i: self.PickCourse(i),
                                  draw=self._CardDrawer(i, unlocked), enabled=unlocked,
                                  onDeny=lambda i=i: self.Deny(f"Finish {COURSES[i - 1]['name']} to unlock this course.")))
        items.append(MenuItem("Back", (0, 146), (140, 28), onSelect=self.Leave))
        self.menus.Open(items, self.Leave, selected)

    def Deny(self, note):
        self.note = note

    def Leave(self):
        from game.jellylinks.scenes.titlescene import TitleScene
        self.GoTo(TitleScene)

    def Thumbnail(self, course, hole, size):
        key = (course, hole)
        if key not in self.thumbnails:
            courseMap, _ = BuildHole(COURSES[course]["holes"][hole])
            surface = BakedCourse(courseMap, COURSES[course]["theme"]).surface
            surface = surface.subsurface(surface.get_bounding_rect())
            scale = min(size[0] / surface.get_width(), size[1] / surface.get_height())
            self.thumbnails[key] = pygame.transform.smoothscale(surface, (int(surface.get_width() * scale), int(surface.get_height() * scale)))
        return self.thumbnails[key]

    def _CardDrawer(self, index, unlocked):
        course = COURSES[index]
        def Draw(canvas, item, selected):
            if selected:
                self.shown = index
                self.note = None
            width, height = item.bounds
            canvas.blit(ui.Panel(width, height, ui.BUTTON_SELECTED if selected else ui.BUTTON), (0, 0))
            canvas.blit(ui.Panel(width - 14, 96, ui.PANEL_DARK), (7, 7))
            picture = self.Thumbnail(index, 5, (150, 84))
            if not unlocked:
                picture = picture.copy()
                picture.fill((60, 50, 90), special_flags=pygame.BLEND_RGB_MULT)
            ui.DrawCentered(canvas, picture, (width / 2, 55))
            if not unlocked:
                ui.DrawCentered(canvas, ui.Icon("lock"), (width / 2, 55))
            size = 2 if ui.TextWidth(course["name"], 2) < width - 16 else 1
            ui.DrawText(canvas, course["name"], (width // 2, 110), size)
            best = save.courseBest.get(str(index))
            medal = MedalFor(index, best)
            if medal:
                canvas.blit(ui.Icon(medal), (16, 142))
                ui.DrawText(canvas, f"Best {best}  (Par {CoursePar(index)})", (width // 2 + 10, 147), 1, ui.CREAM)
            else:
                done = sum(save.BestFor(index, hole) is not None for hole in range(6))
                ui.DrawText(canvas, f"{done} of 6 holes done" if unlocked else "Locked", (width // 2, 147), 1, ui.CREAM if unlocked else ui.GREY)
        return Draw

    # ---- Inside a course ----
    def PickCourse(self, index):
        self.picked = index
        self.shown = index
        self.note = None
        items = [MenuItem("Play Course", (0, -62), (200, 32), onSelect=lambda: self.StartCourse(index))]
        for hole in range(6):
            unlocked = save.IsHoleUnlocked(index, hole)
            items.append(MenuItem(f"Hole {hole + 1}", (-225 + hole * 90, 40), (84, 88), onSelect=lambda hole=hole: self.Practise(index, hole),
                                  draw=self._HoleDrawer(index, hole, unlocked), enabled=unlocked,
                                  onDeny=lambda: self.Deny("Finish this hole in a course run first.")))
        items.append(MenuItem("Back", (0, 146), (140, 28), onSelect=lambda: self.ShowCourses(index)))
        self.menus.Open(items, lambda: self.ShowCourses(index))

    def _HoleDrawer(self, course, hole, unlocked):
        info = COURSES[course]["holes"][hole]
        def Draw(canvas, item, selected):
            width, height = item.bounds
            canvas.blit(ui.Panel(width, height, ui.BUTTON_SELECTED if selected else ui.BUTTON if unlocked else ui.SLOT), (0, 0))
            ui.DrawText(canvas, f"Hole {hole + 1}", (width // 2, 6), 1)
            if not unlocked:
                ui.DrawCentered(canvas, ui.Icon("lock"), (width / 2, 42))
                ui.DrawText(canvas, f"Par {info['par']}", (width // 2, 70), 1, ui.GREY)
                return
            ui.DrawCentered(canvas, self.Thumbnail(course, hole, (68, 42)), (width / 2, 41))
            best = save.BestFor(course, hole)
            ui.DrawText(canvas, f"{best} / {info['par']}", (width // 2 - (8 if best <= info["par"] else 0), 70), 1, ui.CREAM)
            if best <= info["par"]:
                canvas.blit(ui.Icon("star"), (width - 26, 64))
        return Draw

    def StartCourse(self, index):
        self._Begin(index, 0, False)

    def Practise(self, index, hole):
        self._Begin(index, hole, True)

    def _Begin(self, index, hole, practice):
        if self.transition.IsBusy():
            return
        from game.jellylinks.scenes.holescene import HoleScene
        session.Start(index, hole, practice)
        self.GoTo(HoleScene)
