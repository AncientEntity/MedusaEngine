import math

from engine.ecs import Scene
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem
from engine.tools.platform import IsHeadless
from game import assets, prefabs, session
from game.components.battlecomponents import CommanderComponent
from game.course import Course, WIDTH, HEIGHT, BLUE, RED
from game.systems.ballsystem import BallSystem
from game.systems.beetlesystem import BeetleSystem, CombatSystem
from game.systems.effectssystem import EffectsSystem
from game.systems.hudsystem import HudSystem
from game.systems.matchsystem import MatchSystem
from game.systems.mowersystem import MowerSystem
from game.systems.overlaysystem import OverlaySystem
from game.systems.playersystem import PlayerSystem
from game.systems.rivalsystem import RivalSystem
from game.systems.soundsystem import SoundSystem
from game.systems.structuresystem import StructureSystem, GUARDS
from game.systems.transitionsystem import TransitionSystem
from game.systems.turfsystem import TurfSystem
from game.systems.tutorialsystem import TutorialSystem
from game.ui import ClickSystem, SetUpRenderer

TOP_BAR, BOTTOM_BAR = 24, 48


class BattleScene(Scene):
    """One hole. Systems share it through the attributes set here."""
    def __init__(self):
        super().__init__()
        self.hole = session.Hole()
        self.name = self.hole.name
        _, income, think, error, self.lineShown = session.Handicap()

        self.course = Course(self.hole)
        self.phase = "intro"        # intro, play, falling (a nest is collapsing), over
        self.paused = False
        self.timeScale = 1.0
        self.clock = 0.0
        self.winner = None
        self.mushrooms = []         # [x, y, renderer, seconds left of squash]

        self.turf = TurfSystem()
        self.effects = EffectsSystem()
        self.balls = BallSystem()
        self.beetles = BeetleSystem()
        self.combat = CombatSystem()
        self.structures = StructureSystem()
        self.match = MatchSystem()
        brain = dict(self.hole.brain)
        self.rival = RivalSystem(RED, {**brain, "think": brain["think"] * think, "error": brain["error"] * error})
        self.rivalIncome = brain["income"] * income
        self.mower = MowerSystem() if self.hole.mower else None
        self.player = PlayerSystem()
        self.tutorial = TutorialSystem() if self.hole.tutorial and not session.tutorialDone else None
        self.curtain = TransitionSystem()

        self.systems = [SetUpRenderer(), SoundSystem("skirmish" if session.holeIndex < 3 else "war"), self.turf, UISystem(), ClickSystem(),
                        self.match, self.player, self.rival, self.beetles, self.combat, self.balls, self.structures]
        if self.mower:
            self.systems.append(self.mower)
        if self.tutorial:
            self.systems.append(self.tutorial)
        self.systems += [self.effects, OverlaySystem(), HudSystem(), self.curtain]

        self.commanders = {}
        self.nests = {}

    def Init(self):
        for team, symbol, income in ((BLUE, "A", 1.0), (RED, "B", self.rivalIncome)):
            commander = CommanderComponent(team, income)
            self.commanders[team] = commander
            self.CreateEntity("Commander", [0, 0], [commander])
            x, y = self.hole.Find(symbol)[0]
            self.nests[team] = prefabs.CreateNest(self, team, x, y)
            commander.tee = (x, y)
        for x, y in self.hole.Find("c"):
            prefabs.CreateCup(self, x, y)
        for i, (x, y, _, kind) in enumerate(self.course.obstacles):
            renderer = prefabs.CreateObstacle(self, x, y, kind, i)
            if kind == "mushroom":
                self.mushrooms.append([x, y, renderer, 0.0])
        super().Init()
        self.effects.home = [WIDTH / 2, HEIGHT / 2 + (BOTTOM_BAR - TOP_BAR) / 2]
        for nest in self.nests.values():
            x, y = nest.parentEntity.position
            self.Mow(x, y, 30, nest.team)
            side = 1 if nest.team == BLUE else -1
            for i in range(GUARDS):
                prefabs.CreateBeetle(self, nest.team, x + side * 32, y + (i - (GUARDS - 1) / 2) * 11, 0 if side > 0 else math.pi)

    def Delta(self):
        """Seconds of game time this frame: none while paused."""
        return 0.0 if self.paused or self.phase in ("intro", "over") else self.game.deltaTime * self.timeScale

    def Update(self):
        if self.phase == "play":
            self.clock += self.Delta()
        for mushroom in self.mushrooms:
            if mushroom[3] > 0:
                mushroom[3] -= self.game.deltaTime
                mushroom[2].sprite = assets.Frames("mushroom", 26, 26)[1 if mushroom[3] > 0 and int(mushroom[3] * 20) % 2 == 0 else 0]
        super().Update()

    def Mow(self, x, y, radius, team):
        self.course.Mow(x, y, radius, team)
        self.turf.Cut(x, y, radius, team)

    def BounceMushroom(self, x, y):
        nearest = min(self.mushrooms, key=lambda m: (m[0] - x) ** 2 + (m[1] - y) ** 2)
        nearest[3] = 0.3

    def Announce(self, title, line=""):
        self.match.Announce(title, line)

    def NestFell(self, nest):
        self.match.NestFell(self, nest)
