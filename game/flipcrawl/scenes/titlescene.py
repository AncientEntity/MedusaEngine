"""The main menu: play, how to play, options, records and the way back to the arcade."""
import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.ecs import EntitySystem
from game.arcade.launcher import OpenArcade
from game.flipcrawl import assets, difficulty, pixelfont
from game.flipcrawl.audio import Music, MusicSystem, Sfx
from game.flipcrawl.relics import HEROES, CURSES
from game.flipcrawl.savedata import save
from game.flipcrawl.scenes.basescene import SafeScene
from game.flipcrawl.settings import *
from game.flipcrawl.systems.camera import CameraSystem
from game.flipcrawl.systems.hud import TimeText
from game.flipcrawl.systems.menu import MenuSystem, MenuComponent, TransitionSystem, Item, SettingsItems

TITLE = "FLIPCRAWL"


class LogoSystem(EntitySystem):
    """The ball hops along the letters of the title, and each one it lands on bounces."""
    def __init__(self):
        super().__init__()
        self._letters = []          # [entity, x, home y, speed, offset]
        self._ball = None
        self._time = 0.0
        self._from = 0
        self._to = 0

    def OnEnable(self, currentScene):
        x = 126
        for i, char in enumerate(TITLE):
            face = self._Letter(char)
            width = face.get_width()
            entity = currentScene.CreateEntity("Letter", [x + width / 2, 62], [SpriteRenderer(face, 10)])
            self._letters.append([entity, x + width / 2, 62.0, 0.0, 0.0])
            x += width - 1
        self._ball = SpriteRenderer(assets.Frame("ball_" + save["hero"], 0, 16), 12)
        currentScene.CreateEntity("TitleBall", [0, 0], [self._ball])

    @staticmethod
    def _Letter(char):
        """A chunky letter with a bevel, scaled from the pixel font."""
        glyph = pixelfont.Render(char, Pal.GOLD, 4)
        w, h = glyph.get_size()
        surface = pygame.Surface((w + 4, h + 6), pygame.SRCALPHA)
        def Layer(color, dx, dy):
            surface.blit(pixelfont.Render(char, color, 4), (dx, dy))
        for dx in (0, 1, 2, 3):
            for dy in (0, 2, 4, 6):
                Layer(Pal.BLACK, dx, dy)
        Layer(Pal.WINE, 2, 5)
        Layer(Pal.ORANGE, 2, 3)
        Layer(Pal.GOLD, 2, 2)
        shine = pixelfont.Render(char, Pal.WHITE, 4)
        surface.blit(shine, (2, 2), (0, 0, w, 6))
        return surface

    def Update(self, currentScene):
        dt = min(0.05, self.game.deltaTime)
        self._time += dt / 0.42
        if self._time >= 1:
            self._time -= 1
            self._from = self._to
            self._to = (self._to + 1) % len(TITLE)
            self._letters[self._from][3] = 70.0
        for letter in self._letters:
            letter[3] += (-letter[4] * 260 - letter[3] * 9) * dt
            letter[4] += letter[3] * dt
            letter[0].position[1] = letter[2] + letter[4]
        a, b = self._letters[self._from], self._letters[self._to]
        t = self._time
        height = 26 if self._to else 40
        x = a[1] + (b[1] - a[1]) * t
        y = 35 + a[4] * (1 - t) - height * 4 * t * (1 - t)
        self._ball.parentEntity.position[:] = [x, y]
        self._ball.sprite = assets.Frame("ball_" + save["hero"], int(currentScene.age * 14) % 16, 16)
        currentScene.age += dt


class TitleScene(SafeScene):
    def __init__(self):
        super().__init__()
        self.name = "Title"
        self.age = 0.0
        self.menu = MenuSystem()
        self.menu.veiled = False
        self.transition = TransitionSystem()
        self.systems = [LogoSystem(), self.menu, self.transition, MusicSystem(), CameraSystem()]

    def Init(self):
        super().Init()
        camera = self.systems[-1]
        self.CreateEntity("Sky", [200, 160], [SpriteRenderer(assets.Picture("title"), 0)])
        camera.homeX = VIEW_W / 2
        tag = TextRenderer("A roguelike where every flip is a turn", 8, pixelfont.PixelFont())
        tag.SetColor(Pal.BONE)
        self.CreateEntity("Tagline", [46, -64], [tag])
        Music("title")
        self.OpenMain()

    # ------------------------------------------------------------ screens
    def OpenMain(self):
        def Paint(surface, menu):
            if save["bestScore"]:
                pixelfont.Write(surface, f"Best  {save['bestScore']:,}", menu.width // 2, 6, Pal.GOLD, 0.5)
        items = [Item("Climb the tower", self.OpenHeroes), Item("How to play", self.OpenHelp),
                 Item("Options", self.OpenOptions), Item("Records", self.OpenRecords), Item("All games", lambda: OpenArcade(self.game))]
        self.menu.Open(MenuComponent("", items, width=150, top=12 if save["bestScore"] else 0, x=46, y=30, paint=Paint))

    def OpenOptions(self):
        self.menu.Open(MenuComponent("Options", SettingsItems() + [Item("Back", self.menu.Back)], width=196, x=46, y=30,
                                     onBack=self.menu.Back))

    def OpenRecords(self):
        def Paint(surface, menu):
            rows = [("Best score", f"{save['bestScore']:,}"), ("Highest room", f"{save['bestRoom']} of 15"),
                    ("Tower beaten", f"{save['wins']} times"),
                    ("Fastest win", TimeText(save["bestTime"]) if save["bestTime"] else "-"),
                    ("Runs", str(save["runs"])), ("Monsters slain", f"{save['kills']:,}"),
                    ("Heroes", f"{len(save['unlocked'])} of {len(HEROES)}")]
            for i, (name, value) in enumerate(rows):
                pixelfont.Write(surface, name, 18, 30 + i * 12, Pal.STONE)
                pixelfont.Write(surface, value, menu.width - 18, 30 + i * 12, Pal.WHITE, 1)
        self.menu.Open(MenuComponent("Records", [Item("Back", self.menu.Back)], width=196, top=90, x=46, y=30,
                                     onBack=self.menu.Back, paint=Paint))

    def OpenHelp(self):
        pages = [
            ("The climb", [
                ("ball_knight", "A wizard has turned you into a pinball. Climb his tower, room by room."),
                ("skeleton", "Hit monsters with the ball. Clear a room and its doors open: aim for the one you want."),
                ("ui_heart", "Falling down the drain costs a heart. So does a monster crossing the red line."),
            ]),
            ("Every flip is a turn", [
                ("hourglass", "Monsters only move when you press a flipper. Each press is one turn."),
                ("longarm", "HOLD a flipper to catch the ball. Holding is free. Let go, and dots show your aim as it rolls."),
                ("archer", "Dots over a monster count the turns until it acts. A red ! means it will strike."),
            ]),
            ("Tricks", [
                ("bumper", "Bumpers charge the ball. Charge adds damage, breaks shields and cuts through crowds."),
                ("boots", "Nudge the table to save a falling ball. You get 3 in each room."),
                ("gargoyle", "Gargoyles guard the side lanes, and throw you back once per ball."),
            ]),
        ]
        state = {"page": 0}

        def Icon(name):
            if name.startswith("ball_"):
                return assets.Frame(name, 0, 16).GetSprite()
            if name == "bumper":
                return assets.Frame(name, 0, 20).GetSprite()
            if name.startswith("ui_"):
                return assets.Surface(name)
            if name in ("skeleton", "archer"):
                return assets.Monster(name, 0).GetSprite()
            return assets.Icon(name).GetSprite()

        def Paint(surface, menu):
            title, rows = pages[state["page"]]
            pixelfont.Write(surface, title, menu.width // 2, 28, Pal.TEAL, 0.5)
            for i, (icon, text) in enumerate(rows):
                y = 44 + i * 42
                surface.fill(Pal.BLACK, (12, y, 30, 30))
                surface.fill(Pal.DUSK, (13, y + 1, 28, 28))
                image = Icon(icon)
                surface.blit(image, (27 - image.get_width() // 2, y + 15 - image.get_height() // 2))
                for j, line in enumerate(pixelfont.Wrap(text, menu.width - 66)):
                    pixelfont.Write(surface, line, 50, y + j * 10, Pal.BONE)
            keys = "A / D or arrows or mouse: flippers      W / Up: nudge"
            pixelfont.Write(surface, keys, menu.width // 2, 172, Pal.GOLD, 0.5)

        def Turn(step):
            state["page"] = (state["page"] + step) % len(pages)
        self.menu.Open(MenuComponent("How to play", [
            Item(lambda: f"< Page {state['page'] + 1} of {len(pages)} >", lambda: Turn(1), Turn),
            Item("Back", self.menu.Back)], width=300, top=158, y=30, onBack=self.menu.Back, paint=Paint))

    def OpenHeroes(self):
        names = list(HEROES)
        state = {"index": names.index(save["hero"])}

        def Name():
            return names[state["index"]]

        def Choose(step):
            state["index"] = (state["index"] + step) % len(names)
            if Name() in save["unlocked"]:
                save["hero"] = Name()

        def Curse(step):
            save["curse"] = (save["curse"] + step) % (save["maxCurse"] + 1)

        def Start():
            if Name() not in save["unlocked"]:
                Sfx("deny")
                return
            save.Save()
            from game.flipcrawl.scenes.dungeonscene import DungeonScene
            self.transition.Leave(lambda: self.game.LoadScene(DungeonScene))

        def Paint(surface, menu):
            info = HEROES[Name()]
            unlocked = Name() in save["unlocked"]
            middle = menu.width // 2
            surface.fill(Pal.BLACK, (middle - 28, 28, 56, 56))
            surface.fill(Pal.DUSK, (middle - 27, 29, 54, 54))
            image = pygame.transform.scale(assets.Frame("ball_" + Name(), 0, 16).GetSprite(), (48, 48))
            if not unlocked:
                image = image.copy()
                image.fill((40, 34, 60), special_flags=pygame.BLEND_RGB_MULT)
            surface.blit(image, (middle - 24, 32))
            pixelfont.Write(surface, info["name"] if unlocked else "Locked", middle, 90, Pal.WHITE, 0.5)
            text = info["text"] if unlocked else info["unlock"] + " to unlock."
            for i, line in enumerate(pixelfont.Wrap(text, menu.width - 30)):
                pixelfont.Write(surface, line, middle, 102 + i * 10, Pal.FOG, 0.5)
            hearts = info["hearts"] + difficulty.Current().hearts
            for i in range(hearts):
                surface.blit(assets.Surface("ui_heart"), (middle - hearts * 5 + i * 10, 124))

        items = [Item(lambda: f"<  {HEROES[Name()]['name'] if Name() in save['unlocked'] else '???'}  >", Start, Choose)]
        if save["maxCurse"]:
            items.append(Item(lambda: f"<  Curse {save['curse']}: {CURSES[save['curse']]}  >", None, Curse))
        items += [Item("Begin the climb", Start), Item("Back", self.menu.Back)]
        menu = MenuComponent("Choose your hero", items, width=210, top=112, x=46, y=26, onBack=self.menu.Back, paint=Paint)
        menu.index = len(items) - 2
        self.menu.Open(menu)
