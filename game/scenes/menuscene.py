import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.ui import UISystem
from game import assets, session
from game.holes import BALL_ORDER
from game.prefabs import ORDER_COURSE, ORDER_GROUND, ORDER_TEE
from game.systems.ballsystem import ABOUT, BALL_NAMES, COSTS
from game.systems.soundsystem import SoundSystem
from game.systems.transitionsystem import TransitionSystem
from game.ui import SetUpRenderer, ClickSystem, Group, CreateCanvas, BuildSettings, SCREEN_WIDTH, SCREEN_HEIGHT


class FireflySystem(EntitySystem):
    """A few lights drifting over the grass, and the name bobbing gently."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.time = 0.0
        self.flies = [[random.uniform(0, SCREEN_WIDTH), random.uniform(190, 350), random.uniform(0, 9)] for _ in range(34)]
        self.logo = None

    def OnEnable(self, currentScene : Scene):
        self.canvas = CreateCanvas(currentScene, "Fireflies", ORDER_GROUND)

    def Update(self, currentScene : Scene):
        self.time += self.game.deltaTime
        surface = self.canvas.surface
        surface.fill((0, 0, 0, 0))
        for fly in self.flies:
            fly[0] = (fly[0] + math.cos(self.time * 0.5 + fly[2] * 3) * 9 * self.game.deltaTime + 3 * self.game.deltaTime) % SCREEN_WIDTH
            fly[1] += math.sin(self.time * 0.9 + fly[2] * 5) * 7 * self.game.deltaTime
            glow = math.sin(self.time * 1.7 + fly[2] * 4)
            if glow > 0:
                pygame.draw.circle(surface, (246, 226, 120, int(60 * glow)), (fly[0], fly[1]), 4)
                surface.fill((255, 246, 180, int(255 * glow)), (round(fly[0]) - 1, round(fly[1]) - 1, 2, 2))
        if self.logo:
            self.logo.position[1] = -118 + math.sin(self.time * 1.3) * 2.4


class MenuSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.scene = None
        self.back = None        # What Escape does

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.group = Group(currentScene)
        self.ShowTitle()

    def Update(self, currentScene : Scene):
        if Input.KeyDown(pygame.K_ESCAPE) and self.back:
            self.back()

    def ShowTitle(self):
        group = self.group
        group.Clear()
        self.back = None
        self.scene.fireflies.logo = group.Picture(assets.Image("logo"), 0, -118, ORDER_TEE)
        group.Label("Real-time golf warfare", 0, -58)
        for i, (text, action) in enumerate((("Play", self.Play), ("How to play", self.ShowHelp), ("Settings", self.ShowSettings), ("Quit", self.game.Quit))):
            group.Button(text, 0, -26 + i * 28, action, 140, 24)
        if session.records:
            group.Label(f"\u2605 {session.TotalStars()} of 18", 0, 92, assets.GOLD)

    def Play(self):
        from game.scenes.battlescene import BattleScene
        from game.scenes.scorecardscene import ScorecardScene
        if session.records or session.tutorialDone:
            self.scene.curtain.Leave(ScorecardScene)
        else:                   # First time: straight to the first hole
            session.holeIndex = 0
            self.scene.curtain.Leave(BattleScene)

    def ShowSettings(self):
        self.group.Clear()
        self.scene.fireflies.logo = None
        self.back = self.ShowTitle
        BuildSettings(self.group, self.ShowTitle)

    def ShowHelp(self, page=0):
        group = self.group
        group.Clear()
        self.scene.fireflies.logo = None
        self.back = self.ShowTitle
        group.Panel(0, 0, 500, 316, "paper")
        ink, brown = assets.INK, assets.BROWN
        def Row(picture, y, title, *lines):
            group.Picture(picture, -214, y)
            group.Label(title, -190, y - 11 if len(lines) == 2 else y - 6, (150, 74, 40), align=0, shadow=False)
            for i, line in enumerate(lines):
                group.Label(line, -190, y + (1 if len(lines) == 2 else 6) + i * 12, brown, align=0, shadow=False)
        if page == 0:
            group.Label("Every order is a golf shot", 0, -136, ink, 20, shadow=False)
            Row(assets.Frames("driver_blue", 27, 27)[0], -104, "Swing", "Left-drag back from your nest, a tee or a cup you own, and let go.", "Right-click while dragging to cancel. Q or the wheel swaps Roll and Chip.")
            for i, kind in enumerate(BALL_ORDER):
                Row(assets.Frames("icons", 20, 20)[i], -64 + i * 28, f"{i + 1}. {BALL_NAMES[kind]} ball, {COSTS[kind]} dew", ABOUT[kind])
            Row(assets.Frames("boulders", 28, 26)[0], 56, "The lie", "Balls roll far on mown grass and short in the rough. Sand stops them.", "Water swallows them. Boulders and mushrooms bounce them.")
            group.Button("The war", 170, 134, lambda: self.ShowHelp(1), 110)
        else:
            group.Label("Every shot is an order", 0, -136, ink, 20, shadow=False)
            Row(assets.Frames("beetle_blue", 17, 17)[14], -102, "Beetles", "Right-click sends them all. Left-drag on open ground, or click, to pick some.", "They fight whatever they meet, and run twice as fast on your mown grass.")
            Row(assets.Frames("flag_blue", 22, 32)[0], -58, "Cups", "Each cup brews dew and is a place to swing from.", "Hole a ball to claim it at once, or stand beetles beside it. New ones are capped a while.")
            Row(assets.Image("tee_blue"), -14, "Tees", "Runner balls leave one where they stop. Beetles and balls can knock them down.", "Rolling over the rival's grass makes it yours.")
            Row(assets.Frames("queen_red", 30, 30)[0], 30, "Win", "Break the rival nest. A holed ball takes a fifth of its health, then it shuts a while.", "Storm it with beetles too: a crowd standing in front stops balls.")
            Row(assets.Text("\u2605", (214, 140, 30), 20, None), 74, "Stars", "Win, stay within par, and keep your nest above 60%.", "After five minutes everyone earns double dew.")
            group.Button("The golf", 170, 134, lambda: self.ShowHelp(0), 110)
        group.Button("Back", -170, 134, self.ShowTitle, 110)


class MenuScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Menu"
        self.curtain = TransitionSystem()
        self.fireflies = FireflySystem()
        self.systems = [SetUpRenderer(), SoundSystem("menu"), UISystem(), ClickSystem(), self.fireflies, MenuSystem(), self.curtain]

    def Init(self):
        Group(self).Picture(assets.Image("title"), 0, 0, ORDER_COURSE)
        super().Init()
        if session.settings["fullscreen"] and not session.fullscreenApplied:
            from game.ui import ToggleFullscreen
            ToggleFullscreen(self.game)
        session.fullscreenApplied = True
