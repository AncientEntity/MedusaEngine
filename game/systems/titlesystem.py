import math

import pygame

from engine.ecs import EntitySystem
from game.components.canvas import CanvasRenderer
from game.components.menucomponent import MenuComponent, MenuItem
from game.core import art, pixelfont
from game.core.levels import FLOORS, ROOMS
from game.core.session import ROOMS_PER_FLOOR, STAMPS, Run, session
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import Danger, Play
from game.systems.menusystem import AnyKey, MenuSystem, SettingsItems
from game.systems.storysystem import DrawFirmVan

WINDOWS = [(270, 146), (283, 146), (270, 172), (307, 102), (335, 102), (307, 146), (335, 146), (364, 146), (382, 146), (364, 172), (382, 172)]
HOWTO = [
    ("item_crate", "SHOVE the furniture on to the chalk marks. You can't pull, and you can't shove two at once."),
    ("tenant", "THE TENANT is blind, but it walks to every noise, and a shove is a noise. Walking is silent."),
    ("hands", "When it gets there it REACHES OUT. Don't be on a square with red corners. Don't let it touch you."),
    ("rug_down", "RUGS are quiet to shove on to. Sprung BOARDS creak underfoot. CLOCKS chime at zero."),
    ("flask", "A sip of TEA (Z) takes back your last shove. The flask has to last the whole floor."),
    ("cap_0", "If you are caught, the next SON goes in. There are five."),
]


class TitleSystem(EntitySystem):
    """The title picture, and the pages of the main menu"""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.page = "main"
        self.time = 0.0
        self.scene = None
        self.row = 0
        self.column = 0
        self.lastMouse = None
        self.justOpened = False

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.CreateEntity("Title", [0, 0], [CanvasRenderer(self.Draw, 0)])
        currentScene.CreateEntity("Page", [0, 0], [CanvasRenderer(self.DrawPage, 100)])
        Danger(0)
        if session.menuPage == "jobs":
            self.Jobs()
        else:
            self.Main()

    # ------------------------------------------------------------ pages
    def Main(self):
        self.page = "main"
        items = []
        if session.saved:
            items.append(MenuItem("Continue the night", self.Continue))
        items += [MenuItem("New night", self.NewNight), MenuItem("Job list", self.Jobs), MenuItem("How to play", self.HowTo),
                  MenuItem("Settings", self.Settings), MenuItem("Quit", self.Quit)]
        self.scene.GetSystemByClass(MenuSystem).Open(self.scene, MenuComponent(items, 118, 158 if len(items) == 6 else 164, 150, panel=False, spacing=17))

    def Settings(self):
        self.page = "settings"
        menus = self.scene.GetSystemByClass(MenuSystem)
        menus.Open(self.scene, MenuComponent(SettingsItems(menus, self.Main), 240, 86, 190, "SETTINGS", self.Main))

    def HowTo(self):
        self.page = "howto"
        self.scene.GetSystemByClass(MenuSystem).Open(self.scene, MenuComponent([MenuItem("Back", self.Main)], 240, 284, 80, None, self.Main, panel=False))

    def Jobs(self):
        self.page = "jobs"
        self.justOpened = True      # The key or click that opened this must not also pick a room
        session.menuPage = "main"
        self.scene.GetSystemByClass(MenuSystem).Close(self.scene)

    def NewNight(self):
        session.run = Run()
        session.saved = None
        session.story = "intro"
        session.Save()
        self.GoTo("story")

    def Continue(self):
        session.run = Run.FromDict(session.saved)
        run = session.run
        if run.room >= len(ROOMS):
            session.story = "ending"
            self.GoTo("story")
        elif not run.sons:      # Closed the game on the last son's bad news
            run.BackToCheckpoint()
            session.story = "gameover"
            self.GoTo("story")
        elif run.room and run.room % ROOMS_PER_FLOOR == 0 and run.checkpoint["room"] != run.room:
            session.story = f"break{run.room // ROOMS_PER_FLOOR}"
            self.GoTo("story")
        else:
            self.GoTo("room")

    def Quit(self):
        self.scene.GetSystemByClass(CurtainSystem).Close(self.game.Quit)

    def GoTo(self, where):
        from game.scenes import Scenes
        self.scene.GetSystemByClass(CurtainSystem).Close(lambda: self.game.LoadScene(Scenes()[where]), (328, 222))

    # ------------------------------------------------------------ the job list
    def Unlocked(self, room):
        return session.settings["allRooms"] or room <= session.reached

    def JobRect(self, room):
        column, row = divmod(room, ROOMS_PER_FLOOR)
        return pygame.Rect(30 + column * 142, 86 + row * 45, 136, 40)

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        if self.page != "jobs" or currentScene.GetSystemByClass(CurtainSystem).closing:
            return
        if self.justOpened:
            self.justOpened = False
            return
        menus = currentScene.GetSystemByClass(MenuSystem)
        self.row = (self.row + AnyKey(pygame.K_DOWN, pygame.K_s) - AnyKey(pygame.K_UP, pygame.K_w)) % ROOMS_PER_FLOOR
        self.column = (self.column + AnyKey(pygame.K_RIGHT, pygame.K_d) - AnyKey(pygame.K_LEFT, pygame.K_a)) % len(FLOORS)
        if AnyKey(pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
            Play("uimove")
        mouse = menus.lastMouse
        hovered = next((r for r in range(len(ROOMS)) if self.JobRect(r).collidepoint(mouse)), None)
        if hovered is not None and (menus.clicked or mouse != self.lastMouse):
            self.column, self.row = divmod(hovered, ROOMS_PER_FLOOR)
        self.lastMouse = mouse
        if AnyKey(pygame.K_ESCAPE, pygame.K_BACKSPACE) or menus.clicked and pygame.Rect(190, 282, 100, 22).collidepoint(mouse):
            Play("uipick")
            self.Main()
        elif AnyKey(pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER) or menus.clicked and hovered is not None:
            room = self.column * ROOMS_PER_FLOOR + self.row
            if self.Unlocked(room):
                Play("uipick")
                session.run = Run(room, overtime=True)
                self.GoTo("room")
            else:
                Play("bump")

    # ------------------------------------------------------------ drawing
    def Draw(self, target, stage):
        target.blit(art.Get("title_house"), (0, 0))
        # Something goes from window to window with a light
        walk = self.time * 0.55
        lit = int(walk) * 7 % len(WINDOWS)
        shown = walk % 1 < 0.72
        for index, spot in enumerate(WINDOWS):
            bright = index == lit and shown
            target.blit(art.Get("window_lit" if bright else "window_dark"), spot)
            if bright:
                sill = pygame.Rect(spot[0] + 1, spot[1] + 1, 12, 18)
                t = (walk % 1) / 0.72
                figure = art.Frame("tenant", int(self.time * 5) % 4, 2, 32, 48)
                shade = pygame.mask.from_surface(figure).to_surface(setcolor=(30, 20, 30, 255), unsetcolor=(0, 0, 0, 0))
                target.set_clip(sill)
                target.blit(shade, (sill.x - 26 + int(t * 34), sill.y + 1))
                target.set_clip(None)
                glow = art.Get("light_small")
                target.blit(glow, (spot[0] + 7 - 55, spot[1] + 10 - 55), special_flags=pygame.BLEND_RGB_ADD)
        if self.page == "main":
            DrawFirmVan(target, 318, 224)
            beam = art.Get("light_small")
            target.blit(beam, (412, 220), special_flags=pygame.BLEND_RGB_ADD)
        fog = art.Get("fog")
        for speed, height in ((9, 214), (-6, 238)):
            x = int(self.time * speed) % 480
            target.blit(fog, (x, height))
            target.blit(fog, (x - 480, height))

    def DrawPage(self, target, stage):
        if self.page == "main":
            bob = round(math.sin(self.time * 1.3) * 1.5)
            pixelfont.Draw(target, "GRUBB", 32, 25 + bob, art.BONE, 3, "left", art.INK)
            target.blit(art.Get("logo"), (28, 50 + bob))
            pixelfont.Draw(target, "Night removals. No questions.", 36, 141, art.MAUVE, 1, "left", art.INK)
            if session.bestPay:
                pixelfont.Draw(target, f"Best takings: {session.bestPay} shillings", 36, 304, art.MAUVE, 1, "left", art.INK)
        elif self.page == "howto":
            art.Panel(target, (24, 14, 432, 264))
            pixelfont.Draw(target, "HOW TO PLAY", 240, 22, art.LAMP, 1, "center", art.INK)
            for index, (icon, text) in enumerate(HOWTO):
                y = 38 + index * 35
                if icon == "tenant":
                    target.blit(art.Frame("tenant", int(self.time * 4) % 4, 0, 32, 48), (38, y - 2), (0, 0, 32, 34))
                elif icon == "hands":
                    pulse = int(self.time * 4) % 2
                    for sx in (-1, 1):
                        for sy in (-1, 1):
                            cx, cy = 54 + sx * (10 - pulse), y + 16 + sy * (10 - pulse)
                            pygame.draw.line(target, art.ROSE, (cx, cy), (cx - sx * 4, cy))
                            pygame.draw.line(target, art.ROSE, (cx, cy), (cx, cy - sy * 4))
                else:
                    picture = art.Get(icon)
                    target.blit(picture, (54 - picture.get_width() // 2, y + 16 - picture.get_height() // 2 - (4 if icon == "item_crate" else 0)))
                pixelfont.DrawWrapped(target, text, 82, y + 6, 362, art.BONE)
            pixelfont.Draw(target, "Move: WASD or arrows    SPACE: stand still    Z: tea    R: room again", 240, 252, art.LAMP, 1, "center")
            pixelfont.Draw(target, "H: ask Dad what to do    ESC: pause", 240, 264, art.LAMP, 1, "center")
        elif self.page == "jobs":
            self.DrawJobs(target)

    def DrawJobs(self, target):
        art.Panel(target, (18, 24, 444, 252))
        pixelfont.Draw(target, "JOB LIST", 240, 33, art.LAMP, 2, "center", art.INK)
        pixelfont.Draw(target, "Overtime: go back for the stamps you missed. All five sons, full flask.", 240, 55, art.MAUVE, 1, "center")
        for column, floor in enumerate(FLOORS):
            pixelfont.Draw(target, floor["name"], 98 + column * 142, 71, art.BONE, 1, "center")
        for number, room in enumerate(ROOMS):
            rect = self.JobRect(number)
            chosen = divmod(number, ROOMS_PER_FLOOR) == (self.column, self.row)
            unlocked = self.Unlocked(number)
            pygame.draw.rect(target, art.DUSK if chosen else art.PLUM, rect)
            pygame.draw.rect(target, art.LAMP if chosen else (92, 78, 100), rect, 1)
            title = room["name"] if unlocked else "- - -"
            pixelfont.Draw(target, title, rect.centerx, rect.y + 7, (art.LAMP if chosen else art.BONE) if unlocked else (92, 78, 100), 1, "center")
            if unlocked:
                got = session.bestStamps.get(str(number), [False] * 3)
                for index, stamp in enumerate(STAMPS):
                    box = pygame.Rect(rect.x + 8 + index * 42, rect.y + 23, 36, 9)
                    pygame.draw.rect(target, art.ROSE if got[index] else art.INK, box)
                    pixelfont.Draw(target, stamp[0], box.centerx, box.y + 1, art.INK if got[index] else (92, 78, 100), 1, "center")
        pixelfont.Draw(target, "P: prompt   U: unaided   A: alive", 240, 265, art.MAUVE, 1, "center")
        art.Panel(target, (190, 284, 100, 18))
        pixelfont.Draw(target, "ESC: back", 240, 289, art.LAMP, 1, "center")
