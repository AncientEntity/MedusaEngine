import random

import pygame

from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene
from game.constants import CAT_POSITION, CORAL, CREAM, INK, LAVENDER, MUSTARD, ORDER_HUD, SCREEN_WIDTH
from game.prefabs.stitchprefabs import ShowSurface
from game.prefabs.uiprefabs import CreateLabel
from game.runstate import RunState
from game.scenes.stitchscene import StitchScene
from game.systems.choicesystem import ChoiceSystem

LOST_LINES = ["The cat is awake. So are you.", "It is sitting on your face now.", "It would like breakfast. Immediately.",
              "Something in the kitchen just fell over.", "It is staring at a wall and yelling."]
WON_LINES = ["Six in the morning. The cat slept through."]


class ResultsSystem(EntitySystem):
    """Leaves the finished quilt alone for a moment before writing the results over it."""
    def __init__(self):
        super().__init__([])
        self._shown = False

    def Update(self, currentScene : Scene):
        if not self._shown and currentScene.time > 2.2:
            self._shown = True
            currentScene.ShowResults()


class MorningScene(StitchScene):
    """How it went, laid over the quilt that was made, seen in daylight for the first time."""
    lastRun = None

    def __init__(self):
        self.choices = ChoiceSystem()
        run = MorningScene.lastRun or RunState()
        super().__init__(run, picture=run.quilt, extraSystems=(self.choices, ResultsSystem()))
        self.name = "Morning"
        self.needles.threadLength = 230
        self.needles.canDash = False
        self.cats.invincible = True

    def Start(self):
        run = self.run
        run.yarnTime = 0
        assets.Instantiate("cat", self, position=list(CAT_POSITION))
        assets.Instantiate("needle", self, position=[-40, 40])
        self.quilt.SetLight(2)
        self.cats.forceAwake = not run.won
        self.sound.Play("meow", 0.7)

    def ShowResults(self):
        run = self.run
        self.sound.Play("select", 0.6)
        self._Band(-68, 44)
        self._Band(66, 48)
        CreateLabel(self, "GOOD MORNING" if run.won else f"AWAKE AT {run.hourName}", (0, -76), 16, MUSTARD if run.won else CORAL)
        CreateLabel(self, WON_LINES[0] if run.won else random.choice(LOST_LINES), (0, -58), 8, CREAM)

        CreateLabel(self, f"SCORE {run.score}" + ("  NEW BEST!" if run.newBest else ""), (0, 50), 8, MUSTARD)
        CreateLabel(self, f"{run.caught} SEWN   BEST LOOP {run.bestLoop}   QUILT {round(run.coverage * 100)}% DONE", (0, 62), 8, CREAM)
        note = "SAVED NINE IN ONE STITCH" if run.savedNine else "TIP: NINE IN ONE LOOP DOES SOMETHING SPECIAL"
        if run.unlockedLieIn:
            note = "LIE-IN UNLOCKED: SEE HOW LATE IT CAN SLEEP"
        CreateLabel(self, note, (0, 83), 8, LAVENDER)

        from game.scenes.menuscene import MenuScene
        from game.scenes.nightscene import LieInScene, NightScene
        again = self.AddWord("AGAIN", (-108, 14), lambda: self.Leave(LieInScene if run.endless else NightScene))
        self.AddWord("MENU", (108, 14), lambda: self.Leave(MenuScene))
        self.choices.hint = again

    def _Band(self, y, height):
        band = pygame.Surface((SCREEN_WIDTH, height), pygame.SRCALPHA)
        band.fill(INK + (215,))
        for x in range(3, SCREEN_WIDTH, 8):
            band.fill(LAVENDER, (x, 2 if y > 0 else height - 3, 4, 1))
        self.CreateEntity("Band", [0, y], [ShowSurface(band, ORDER_HUD - 5, True)])

    def AddWord(self, text, position, onChosen):
        label = CreateLabel(self, text, position, 16, CREAM, screenSpace=False)
        return self.choices.Create(self, text, position, (label._render.get_width() // 2 + 2, 11), onChosen)

    def Leave(self, scene):
        self.fade.Close(lambda: self.game.LoadScene(scene))
