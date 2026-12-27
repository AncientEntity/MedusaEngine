import random

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game import assets, session
from game.course import BLUE, RED
from game.holes import HOLES
from game.systems.ballsystem import BALL_NAMES, ABOUT
from game.systems.soundsystem import SoundSystem
from game.ui import Group, BuildSettings

FALL_TIME = 2.4


def NewBall(index):
    """The ball that this hole unlocks, if any."""
    if index == 0:
        return None
    fresh = [kind for kind in HOLES[index].balls if kind not in HOLES[index - 1].balls]
    return fresh[0] if fresh else None


class MatchSystem(EntitySystem):
    """Runs a hole from its opening card to its result, and the pause menu."""
    def __init__(self):
        super().__init__()
        self.group = None           # Pause menu or card on show
        self.banner = None
        self.bannerTime = 0.0
        self.fallen = None
        self.fallTime = 0.0
        self.boom = 0.0
        self.scene = None

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.group = Group(currentScene)
        self.banner = Group(currentScene)
        self.ShowIntro()

    # ------------------------------------------------------------ Cards

    def ShowIntro(self):
        hole, group = self.scene.hole, self.group
        fresh = NewBall(session.holeIndex)
        group.Panel(0, 0, 330, 176 if fresh else 146, "paper")
        top = -72 if fresh else -57
        group.Label(f"Hole {session.holeIndex + 1}", 0, top, assets.BROWN, shadow=False)
        group.Label(hole.name, 0, top + 18, assets.INK, 20, shadow=False)
        for i, line in enumerate(hole.intro):
            group.Label(line, 0, top + 42 + i * 12, assets.BROWN, shadow=False)
        group.Label(f"Rival: {hole.rival}     Par {hole.par}", 0, top + 72, assets.INK, shadow=False)
        if fresh:
            group.Picture(assets.Frames("icons", 20, 20)[list(BALL_NAMES).index(fresh)], -144, top + 94)
            group.Label(f"New: {BALL_NAMES[fresh]} ball", -128, top + 90, (150, 74, 40), align=0, shadow=False)
            group.Label(ABOUT[fresh], -128, top + 101, assets.BROWN, align=0, shadow=False)
        group.Button("Tee off", 0, 68 if fresh else 50, self.Begin)

    def Begin(self):
        self.group.Clear()
        self.scene.phase = "play"
        SoundSystem.Play("star", 0.5)

    def Announce(self, title, line=""):
        self.banner.Clear()
        self.banner.Label(title, 0, -96, assets.GOLD, 30)
        if line:
            self.banner.Label(line, 0, -72)
        self.bannerTime = 3.0

    # ------------------------------------------------------------ Pause

    def Pause(self):
        self.scene.paused = True
        SoundSystem.UpdateVolume(0.4)
        self.ShowPause()

    def ShowPause(self):
        group = self.group
        group.Clear()
        group.Panel(0, 6, 190, 176)
        group.Label("Paused", 0, -60, assets.GOLD, 20)
        group.Button("Resume", 0, -28, self.Resume, 140)
        group.Button("Restart hole", 0, 0, self.Restart, 140)
        group.Button("Settings", 0, 28, self.ShowSettings, 140)
        group.Button("Main menu", 0, 56, self.ToMenu, 140)

    def ShowSettings(self):
        self.group.Clear()
        BuildSettings(self.group, self.ShowPause)

    def Resume(self):
        self.group.Clear()
        self.scene.paused = False
        SoundSystem.UpdateVolume()

    # ------------------------------------------------------------ Leaving

    def Go(self, module, name):
        import importlib            # Scenes import each other, so look them up late
        self.scene.curtain.Leave(getattr(importlib.import_module(module), name))

    def Restart(self):
        self.Go("game.scenes.battlescene", "BattleScene")

    def Next(self):
        session.holeIndex += 1
        self.Restart()

    def ToMenu(self):
        self.Go("game.scenes.menuscene", "MenuScene")

    def ToCard(self):
        self.Go("game.scenes.scorecardscene", "ScorecardScene")

    # ------------------------------------------------------------ Running and ending

    def Update(self, currentScene : Scene):
        if self.bannerTime > 0 and not currentScene.paused:
            self.bannerTime -= self.game.deltaTime
            if self.bannerTime <= 0:
                self.banner.Clear()
        if (Input.KeyDown(pygame.K_ESCAPE) or Input.KeyDown(pygame.K_p)) and not currentScene.curtain.Busy():
            if currentScene.paused:
                self.Resume()
            elif currentScene.phase == "play":
                self.Pause()
        if currentScene.phase == "intro" and (Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_SPACE)):
            self.Begin()
        if currentScene.phase == "falling":
            self.Fall(currentScene)

    def NestFell(self, scene, nest):
        scene.phase = "falling"
        scene.winner = BLUE + RED - nest.team
        scene.timeScale = 0.35
        self.fallen = nest
        self.fallTime = FALL_TIME
        SoundSystem.SetMusic(None)

    def Fall(self, scene):
        dt = self.game.deltaTime if not scene.paused else 0
        self.fallTime -= dt
        self.boom -= dt
        x, y = self.fallen.parentEntity.position
        if self.boom <= 0 and self.fallTime > 0.5:
            self.boom = 0.22
            px, py = x + random.uniform(-20, 20), y + random.uniform(-14, 12)
            scene.effects.Shake(6)
            scene.effects.Ring(px, py, 3, 26, (255, 236, 150), 0.4)
            scene.effects.Burst(px, py, [assets.GOLD, assets.CREAM, (164, 120, 80), assets.TEAM_COLORS[self.fallen.team]], 26, 100, 150, 1.0, 3)
            SoundSystem.Play("queenhit", 0.8)
        if self.fallTime <= 0:
            scene.phase = "over"
            self.ShowResult(scene)

    def ShowResult(self, scene):
        won = scene.winner == BLUE
        me, hole, group = scene.commanders[BLUE], scene.hole, self.group
        SoundSystem.SetMusic("win" if won else "lose", loop=False)
        group.Panel(0, 0, 340, 230, "paper")
        minutes = f"{int(scene.clock) // 60}:{int(scene.clock) % 60:02d}"
        if won:
            stars = [True, me.strokes <= hole.par, scene.nests[BLUE].health >= 60]
            best = session.Record(hole, sum(stars), me.strokes, scene.clock)
            last = session.holeIndex == len(HOLES) - 1
            group.Label("Hole won!" if not last else "The links are yours!", 0, -92, (60, 120, 70), 20, shadow=False)
            group.Label(f"{hole.rival} concedes the hole." if not last else "Queen Vermilion hands over her crown and her ball.", 0, -72, assets.BROWN, shadow=False)
            for i, (star, text) in enumerate(zip(stars, ("Win the hole", f"Par {hole.par} or better", "Keep your nest above 60%"))):
                y = -48 + i * 18
                group.Label("\u2605", -92, y, (214, 140, 30) if star else (206, 184, 150), 20, shadow=False)
                group.Label(text, -74, y + 1, assets.INK if star else (150, 124, 104), align=0, shadow=False)
            group.Label(f"{me.strokes} strokes: {session.ScoreName(me.strokes, hole.par)}" + ("  (best yet)" if best else ""), 0, 14, (150, 74, 40), shadow=False)
            for i in range(sum(stars)):
                scene.effects.Burst(320 + (i - 1) * 60, 120, [assets.GOLD, assets.CREAM], 20, 90, 160, 1.2)
        else:
            group.Label("Nest lost", 0, -92, (176, 52, 44), 20, shadow=False)
            group.Label(f"{hole.rival} plays through.", 0, -72, assets.BROWN, shadow=False)
            for i, line in enumerate(self.Advice(scene)):
                group.Label(line, 0, -42 + i * 13, assets.INK, shadow=False)
            group.Label(f"{me.strokes} strokes", 0, 14, (150, 74, 40), shadow=False)
        group.Label(f"Time {minutes}    Hatched {me.hatched}    Lost {me.lost}    Balls holed {me.sunk}", 0, 32, assets.BROWN, shadow=False)
        if won and session.holeIndex < len(HOLES) - 1:
            group.Button("Next hole", 0, 62, self.Next, 200)
        elif won:
            group.Button("Scorecard", 0, 62, self.ToCard, 200)
        else:
            group.Button("Try again", 0, 62, self.Restart, 200)
        group.Button("Play again" if won else "Scorecard", -52, 90, self.Restart if won else self.ToCard, 96)
        group.Button("Main menu", 52, 90, self.ToMenu, 96)

    def Advice(self, scene):
        me = scene.commanders[BLUE]
        tips = []
        if me.sunk == 0:
            tips.append("Try holing balls in cups: it takes them at once.")
        if me.hatched < 12:
            tips.append("More brood balls early on would have helped.")
        if not any(cup.owner == BLUE for cup in scene.structures.cups):
            tips.append("Every cup you hold brews more dew.")
        tips.append("Beetles run twice as fast on grass you have mown.")
        tips.append("Beetles in front of the nest stop incoming balls.")
        return tips[:3]
