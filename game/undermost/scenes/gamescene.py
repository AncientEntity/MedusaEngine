import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.input import Input
from game.undermost.assets import Art, CREAM, DIM, GOLD, INK, MINT, PANEL, PANEL_LIGHT, RED, Text
from game.undermost.components.gamecomponents import PlayerComponent
from game.undermost.constants import *
from game.undermost.scenes.basescene import BaseScene
from game.undermost.settings import Settings
from game.undermost.sound import Sound
from game.undermost.systems.buildsystem import BuildSystem
from game.undermost.systems.camerasystem import CameraSystem
from game.undermost.systems.citizensystem import CitizenSystem
from game.undermost.systems.citysystem import CitySystem
from game.undermost.systems.fxsystem import FxSystem
from game.undermost.systems.hudsystem import HudSystem
from game.undermost.systems.lightsystem import LightSystem
from game.undermost.systems.magmasystem import MagmaSystem
from game.undermost.systems.menusystem import HelpPage, Item, MenuSystem, Page, Panel, SettingsPage
from game.undermost.systems.objectivesystem import HINTS, ObjectiveSystem
from game.undermost.systems.playersystem import PlayerSystem
from game.undermost.systems.rendering import PointerSystem
from game.undermost.systems.worldsystem import WorldSystem
from game.undermost.world import World


class RunState:
    """Everything about one attempt."""
    def __init__(self, difficulty):
        self.difficulty = difficulty
        self.stone, self.iron, self.glow = 0, 2, 0
        self.stage = 0          # Seals opened
        self.boons = []
        self.time = 0.0
        self.won = False
        self.over = False
        self.saved = 0
        self.dug = self.built = self.lost = self.burnt = self.rescued = self.deaths = self.cooled = self.scaffolds = 0

    def Score(self):
        score = self.saved * 150 + self.stage * 500 + self.dug + self.rescued * 40
        if self.won:
            score += 1000 + max(0, int(1200 - self.time)) * 2
        return int(score * DIFFICULTIES[self.difficulty][2])


class GameScene(BaseScene):
    def __init__(self):
        super().__init__()
        self.name = "Shaft"
        self.world = World()
        self.run = RunState(int(Settings.values["difficulty"]))
        self.magmaY = MAGMA_START_ROW * TILE
        self.magmaAwake = False
        self.stall = 0.0            # Seconds the magma stays put
        self.cameraTarget = None
        self.toasts = []            # [text, color, seconds left, total]
        self.hintsSeen = set()
        self.banner = None
        self.hurtFlash = 0.0
        self.endTimer = 0.0
        self.newBest = False

        self.pointer = PointerSystem()
        self.menu = MenuSystem()
        self.playerSystem = PlayerSystem()
        self.build = BuildSystem()
        self.worldSystem = WorldSystem()
        self.magma = MagmaSystem()
        self.city = CitySystem()
        self.objectives = ObjectiveSystem()
        self.fx = FxSystem()
        self.hud = HudSystem()
        self.systems = [self.pointer, self.menu, self.hud, self.playerSystem, self.build, self.worldSystem, self.magma, self.city,
                        CitizenSystem(), self.objectives, self.fx, CameraSystem(), LightSystem(), self.rendering]
        self.player = None

    def Init(self):
        self.player = self.CreateEntity("Digger", [18 * TILE, START_FLOOR * TILE - 7],
                                        [SpriteRenderer(Art.Sprite("player_idle0"), DRAW_PLAYER), PlayerComponent()])
        super().Init()
        house = self.city.Build("house", 11, START_FLOOR - 2, BLUEPRINTS["house"].cost)
        self.city.Build("farm", 13, START_FLOOR - 2, BLUEPRINTS["farm"].cost)
        for i in range(4):
            citizen = self.city.AddCitizen(house.x * TILE + 6 + i * 7, START_FLOOR * TILE - 5, house)
            citizen.at = house
        Sound.Music("music_work", "music_heat")
        self.Banner("Undermost", "Lead the lowest town in the world up to the sky.")

    # ---------------------------------------------------------------- messages
    def Toast(self, text, color=CREAM, seconds=4.0):
        for toast in self.toasts:
            if toast[0] == text:
                toast[2] = max(toast[2], seconds - 0.2)
                return
        self.toasts.append([text, color, seconds, seconds])
        del self.toasts[:-3]

    def Hint(self, name):
        if name not in self.hintsSeen:
            self.hintsSeen.add(name)
            self.Toast(HINTS[name], MINT, 7.5)

    def Banner(self, title, subtitle):
        self.banner = [title, subtitle, 3.6, 3.6]

    # ---------------------------------------------------------------- flow
    def Update(self):
        if Input.KeyDown(pygame.K_ESCAPE) or Input.KeyDown(pygame.K_p):
            self.OnEscape()
        if self.frozen and not self.menu.pages: # The last menu was closed
            self.frozen = False
        super().Update()
        if self.dt and not self.run.won and not self.run.over and not self.city.citizens:
            self.Lose()
        if self.dt and self.run.won:
            self.Celebrate()

    def OnEscape(self):
        if self.IsFading() or self.run.over:
            return
        if self.build.tool and not self.menu.pages:
            self.build.tool = None
        elif not self.menu.pages:
            if not self.run.won:
                self.Pause()
        elif self.menu.pages[-1].back:
            self.menu.Back()

    def Pause(self):
        self.frozen = True
        Sound.Play("click", 0.7)
        items = [Item("Resume", self.menu.Back), Item("Restart", self.Restart), Item("How to play", lambda: self.menu.Open(HelpPage(self.menu, 320, 170))),
                 Item("Settings", lambda: self.menu.Open(SettingsPage(self.menu, 320, 170, withDifficulty=False))), Item("Main menu", self.ToMenu)]
        self.menu.Open(Page(items, 320 - 70, 138, 140, lambda target, time: Panel(target, (320 - 92, 98, 184, 158), "Paused"), 170, back=True))

    def Restart(self):
        self.FadeTo(GameScene)

    def ToMenu(self):
        from game.undermost.scenes.menuscene import MenuScene
        self.FadeTo(MenuScene)

    def OfferBoons(self):
        if self.run.won or self.run.over:
            return
        choices = random.sample([b for b in BOONS if b not in self.run.boons], 3)
        self.frozen = True
        self.build.tool = None
        Sound.Play("boon", 0.9)
        def Take(name):
            self.run.boons.append(name)
            self.menu.Back()
            Sound.Play("boon", 0.7)
            player = self.playerSystem.player
            if name == "hide":
                player.maxHearts += 2
                player.hearts = player.maxHearts
            elif name == "strangers":
                for i in range(3):
                    self.city.AddCitizen(self.player.position[0] + i * 6 - 6, self.player.position[1])
            self.city.Refresh()
            self.Toast(f"{BOONS[name][0]}: {BOONS[name][1].lower()} {BOONS[name][2]}", GOLD)
        page = Page([], 0, 0, 0, None, 175, cards=True)
        page.items = [Item(BOONS[name][0], lambda name=name: Take(name)) for name in choices]
        def DrawCards(target, time):
            Text.Draw(target, "The old builders left a gift", (320, 78), GOLD, scale=2, align="center")
            Text.Draw(target, "Choose one", (320, 100), CREAM, align="center")
            for i, (item, name) in enumerate(zip(page.items, choices)):
                focused = i == page.focus
                x, y = item.rect.x, item.rect.y - (4 if focused else 0)
                title, one, two, icon = BOONS[name]
                pygame.draw.rect(target, INK, (x, y + 4, 118, 130), border_radius=7)
                pygame.draw.rect(target, (74, 52, 60) if focused else PANEL, (x, y, 118, 130), border_radius=7)
                pygame.draw.rect(target, GOLD if focused else (84, 70, 110), (x, y, 118, 130), 2 if focused else 1, border_radius=7)
                pygame.draw.circle(target, PANEL_LIGHT, (x + 59, y + 40), 22)
                art = Art.Get("ic_" + icon)
                art = pygame.transform.scale(art, (art.get_width() * 3, art.get_height() * 3))
                target.blit(art, (x + 59 - art.get_width() // 2, y + 40 - art.get_height() // 2))
                Text.Draw(target, title, (x + 59, y + 74), GOLD, align="center")
                Text.Draw(target, one, (x + 59, y + 92), CREAM, align="center")
                Text.Draw(target, two, (x + 59, y + 104), CREAM, align="center")
        page.draw = DrawCards
        self.menu.Open(page)

    # ---------------------------------------------------------------- endings
    def Win(self):
        run = self.run
        run.won = True
        run.saved = len(self.city.citizens)
        self.toasts.clear()
        self.build.tool = None
        self.cameraTarget = 60
        Sound.Music("music_dawn")
        self.player.position[:] = [(DOOR_LEFT - 1.5) * TILE, SURFACE_ROW * TILE - 7]
        self.playerSystem.player.velocity[:] = [0, 0]
        renderer = self.player.GetComponent(SpriteRenderer)
        renderer.sprite, renderer.enabled = Art.Sprite("player_idle0"), True
        for citizen in self.city.citizens: # They come up through the door one by one
            citizen.path = []
            citizen.cheering = True
            citizen.parentEntity.position[:] = [-100, SURFACE_ROW * TILE - 5]
        self.arrivals = self.city.citizens[:]
        random.shuffle(self.arrivals)

    def Celebrate(self):
        self.endTimer += self.dt
        shown = self.run.saved - len(self.arrivals)
        if self.arrivals and self.endTimer > 1.2 + shown * 0.16:
            citizen = self.arrivals.pop()
            spots = [x for x in range(24, FIELD_W - 20, 9) if not (DOOR_LEFT - 2.5) * TILE < x < (DOOR_RIGHT + 1.4) * TILE]
            x = spots[(shown * 17 + 5) % len(spots)]
            citizen.parentEntity.position[:] = [x, SURFACE_ROW * TILE - 5]
            self.fx.Sparks(x, SURFACE_ROW * TILE - 6, 7)
            Sound.Play("arrive", 0.6)
        if not self.arrivals and self.endTimer > 3.4 + self.run.saved * 0.16 and not self.run.over:
            self.Finish()

    def Lose(self):
        self.run.saved = 0
        Sound.Music("music_ash", loops=0)
        self.Finish()

    def Finish(self):
        run, best = self.run, Settings.best
        run.over = True
        score = run.Score()
        self.newBest = score > best["score"]
        best["runs"] += 1
        best["wins"] += run.won
        if self.newBest:
            best["score"], best["saved"], best["time"] = score, run.saved, int(run.time)
        Settings.Save()
        self.frozen = not run.won # Keep the dawn moving behind the results
        self.toasts.clear()
        self.banner = None
        left = 320 if not run.won else 256
        self.menu.Open(Page([Item("Dig again" if not run.won else "Go again", self.Restart), Item("Main menu", self.ToMenu)], left - 70, 278, 140,
                            lambda target, time: self.DrawResults(target, left), 0 if run.won else 185))

    def DrawResults(self, target, center):
        run = self.run
        Panel(target, (center - 150, 34, 300, 294))
        Text.Draw(target, "Undermost sees the sky" if run.won else "The Kiln takes Undermost", (center, 46), GOLD if run.won else RED, scale=2, align="center")
        if run.won:
            line = f"{run.saved} people stand in the morning light."
        else:
            row = max(0, int(self.player.position[1] // TILE) - SURFACE_ROW)
            line = f"The last lamp went out {row} metres below the grass."
        Text.Draw(target, line, (center, 68), CREAM, align="center")
        minutes, seconds = divmod(int(run.time), 60)
        rows = [("People saved" if run.won else "Seals raised", run.saved if run.won else f"{run.stage} of 3"), ("Time", f"{minutes}:{seconds:02d}"),
                ("Lost miners found", run.rescued), ("Buildings raised", run.built), ("Buildings burnt", run.burnt), ("People lost", run.lost),
                ("Rock dug", run.dug), ("Magma", DIFFICULTIES[run.difficulty][0])]
        for i, (name, value) in enumerate(rows):
            y = 90 + i * 15
            if i % 2 == 0:
                target.fill((40, 33, 56), (center - 120, y - 3, 240, 14))
            Text.Draw(target, name, (center - 112, y), DIM)
            Text.Draw(target, str(value), (center + 112, y), CREAM, align="right")
        Text.Draw(target, "Score", (center - 112, 222), GOLD, scale=2)
        Text.Draw(target, str(run.Score()), (center + 112, 222), GOLD, scale=2, align="right")
        text = "A new best!" if self.newBest else f"Best {int(Settings.best['score'])}"
        Text.Draw(target, text, (center, 252), MINT if self.newBest else DIM, align="center")

