import math

from engine.ecs import EntitySystem
from game.jellylinks import controls, ui
from game.jellylinks.assets import Frames, Image
from game.jellylinks.components.actorcomponent import ENEMY_KINDS
from game.jellylinks.course.holes import COURSES
from game.jellylinks.save import MedalFor, save
from game.jellylinks.scenes.basescene import BaseScene
from game.jellylinks.sound import Music

SCROLL_SPEED = 26


class CreditsSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.time = 0.0
        self.scroll = 0.0

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        self.scroll += self.game.deltaTime * SCROLL_SPEED * (4 if controls.Pressed("confirm") or controls.Pressed("down") else 1)
        canvas = currentScene.canvas.surface
        canvas.blit(Image("background_coral"), (-40 + round(math.sin(self.time * 0.2) * 20), -30))
        y = 330 - self.scroll
        for kind, value in currentScene.lines:
            height = {"logo": 110, "big": 46, "title": 26, "text": 18, "space": 34, "parade": 70, "bloop": 140, "medals": 40}[kind]
            if -height < y < 370:
                if kind == "logo":
                    ui.DrawCentered(canvas, Image("logo"), (320, y + 46))
                elif kind == "big":
                    ui.DrawText(canvas, value, (320, y), 4, ui.GOLD)
                elif kind == "title":
                    ui.DrawText(canvas, value, (320, y), 2, ui.AQUA)
                elif kind == "text":
                    ui.DrawText(canvas, value, (320, y), 1)
                elif kind == "parade":
                    for i, enemy in enumerate(ENEMY_KINDS):
                        ui.DrawCentered(canvas, Frames("enemy_" + enemy, 48, 48)[int(self.time * 8 + i) % 6], (320 + (i - 3) * 62, y + 30 - abs(math.sin(self.time * 4 + i)) * 8))
                elif kind == "bloop":
                    ui.DrawCentered(canvas, Frames("bloop_big", 144, 128)[3 + int(self.time * 3) % 2], (320, y + 66))
                elif kind == "medals":
                    for i, medal in enumerate(value):
                        ui.DrawCentered(canvas, ui.Icon(medal or "bubble_empty"), (320 + (i - 1) * 40, y + 12))
            y += height
        ui.DrawText(canvas, "ESC to leave", (628, 344), 1, ui.GREY, align="right")
        if y < -10 or controls.Down("back"):
            currentScene.Leave()


class CreditsScene(BaseScene):
    def __init__(self):
        super().__init__([CreditsSystem()])
        self.name = "Credits"
        self.lines = [("logo", None)]
        if save.finished:
            medals = [MedalFor(i, save.courseBest.get(str(i))) for i in range(len(COURSES))]
            self.lines += [("big", "You did it!"), ("text", "Every critter bopped, every hole sunk."), ("medals", medals), ("space", None)]
        self.lines += [
            ("title", "Starring"), ("text", "Bloop, a very round jellyfish"), ("space", None),
            ("title", "With the critters of the deep"), ("parade", None), ("space", None),
            ("title", "Courses"), *[("text", course["name"]) for course in COURSES], ("space", None),
            ("title", "Art, music and sound"), ("text", "Drawn and synthesized from code, just for this game"), ("space", None),
            ("title", "Inspired by"), ("text", "The isometric golf games of the 16-bit days"), ("space", None),
            ("title", "Made with"), ("text", "MedusaEngine and pygame-ce"), ("space", None),
            ("big", "Thanks for playing!"), ("bloop", None),
        ]

    def Init(self):
        super().Init()
        Music.Play("title")

    def Leave(self):
        from game.jellylinks.scenes.titlescene import TitleScene
        self.GoTo(TitleScene)
