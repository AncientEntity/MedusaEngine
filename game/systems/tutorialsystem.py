import math

import pygame

from engine.ecs import EntitySystem, Scene
from game import assets, session
from game.course import BLUE
from game.prefabs import ORDER_HUD
from game.ui import CreateCanvas
from game.systems.soundsystem import SoundSystem

STEPS = [
    ("Drag back from your nest, then let go.", "Like a slingshot: the further you pull, the harder you hit."),
    ("A stopped runner ball becomes a tee. Play on from it.", "Drop a ball into a cup to claim it. Go easy: fast balls skip over."),
    ("Cups brew dew, and dew buys balls. Press 2: brood ball.", "Hit it anywhere. Four beetles hatch where it stops."),
    ("Right-click to send your beetles.", "They run on grass you have mown, and take any cup they stand beside."),
    ("Now win: hole balls in the red nest, or storm it.", "Five holed balls fell a nest, but beetles in the way stop them."),
]


class TutorialSystem(EntitySystem):
    """Teaches the first hole one step at a time. The rival sleeps until the player knows the basics."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.step = 0
        self.stepTime = 0.0
        self.time = 0.0

    def OnEnable(self, currentScene : Scene):
        self.canvas = CreateCanvas(currentScene, "Tutorial", ORDER_HUD, 0, -137, 372, 34)
        self.canvas.renderer.enabled = False
        currentScene.rival.asleep = True

    def Done(self, scene):
        me = scene.commanders[BLUE]
        return (me.strokes >= 1 and me.cooldown <= 0,
                any(cup.owner == BLUE for cup in scene.structures.cups),
                me.hatched > 0,
                scene.player.ordered > 0,
                self.stepTime > 14)[self.step]

    def Update(self, currentScene : Scene):
        renderer = self.canvas.renderer
        dt = currentScene.Delta()
        renderer.enabled = self.step < len(STEPS) and currentScene.phase == "play" and not currentScene.paused
        if self.step >= len(STEPS) or currentScene.phase != "play" or dt <= 0:
            return
        self.time += dt
        self.stepTime += dt
        me = currentScene.commanders[BLUE]
        if self.step < 2:           # Nobody should run dry while learning to putt
            me.dew = max(me.dew, 20)
        if self.step == 2:
            me.dew = max(me.dew, 25)
        if self.Done(currentScene):
            self.step += 1
            self.stepTime = 0.0
            SoundSystem.Play("star", 0.6)
            if self.step == 4:
                currentScene.rival.asleep = False
                currentScene.effects.Say(*currentScene.nests[3 - BLUE].parentEntity.position, "Zzz... huh?", assets.CREAM, 10, 2.5)
            if self.step == len(STEPS):
                session.tutorialDone = True
                session.Save()
                renderer.enabled = False
                return
        self.Draw()

    def Draw(self):
        surface = self.canvas.surface
        surface.fill((0, 0, 0, 0))
        surface.blit(assets.Slice("paper", 372, 34), (0, 0))
        title, line = STEPS[self.step]
        bounce = max(0.3 - self.stepTime, 0) * 20
        assets.DrawText(surface, title, 186, 6 - bounce, assets.INK, 10, 0.5, None)
        assets.DrawText(surface, line, 186, 18, assets.BROWN, 10, 0.5, None)
        for i in range(len(STEPS)):
            pygame.draw.circle(surface, (214, 140, 30) if i <= self.step else (206, 184, 150), (356 + 0, 6 + i * 5), 1.5)
