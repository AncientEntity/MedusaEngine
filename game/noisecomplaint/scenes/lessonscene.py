"""The tutorial: ten short exercises against a pillow, each one finished by doing it."""
import pygame

from engine.ecs import EntitySystem
from game.noisecomplaint import controls, pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.components.match import Attack, Opening, Phrase
from game.noisecomplaint.opponents import OPPONENTS, RIFFS
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.scenes.fightscene import FightScene
from game.noisecomplaint.systems.combatsystem import CombatSystem
from game.noisecomplaint.systems.hudsystem import HudSystem
from game.noisecomplaint.systems.menusystem import Panel
from game.noisecomplaint.systems.rendering import CanvasComponent

CREAM, DIM, GOLD, GREEN, INK = (250, 246, 236), (168, 156, 190), (255, 214, 96), (130, 240, 170), (27, 18, 38)


class Step:
    def __init__(self, title, lines, goal, event=None, test=None, bar=None, ghosts=None, start=None):
        self.title, self.lines, self.goal = title, lines, goal
        self.event, self.test = event, test
        self.bar = bar                  # What the pillow plays, over and over
        self.ghosts = ghosts            # What you are asked to play
        self.start = start


def Steps():
    k = controls.KeyName
    punch, kick, guard, duck, hop, sup = k("punch"), k("kick"), k("guard"), k("down"), k("up"), k("super")
    return [
        Step("CAN'T SLEEP?", (f"WARM UP ON THE PILLOW. WALK UP TO IT WITH {k('left')} AND {k('right')}.", "TAP ON THE BEAT TO DASH."), 1, "near"),
        Step("PUNCH ON THE BEAT", (f"PRESS {punch} EACH TIME A MARK CROSSES THE LINE BELOW.", "OFF THE BEAT, YOU JUST FLAIL."), 6, "hit", lambda kind, grade: kind == "P", ghosts="P.P.P.P."),
        Step("KICKS ARE SLOW AND STRONG", (f"PRESS {kick} ON THE BEAT.", "A KICK REACHES FURTHER BUT TAKES A WHOLE BEAT."), 4, "hit", lambda kind, grade: kind == "K", ghosts="K...K..."),
        Step("THE TOP LINE IS THEIRS", ("RED MARK: A HIGH SWING LANDS WHEN IT HITS THE LINE.", f"HOLD {duck} TO DUCK UNDER IT."), 3, "dodge", lambda kind: kind == "high", bar="H...H..."),
        Step("HOP THE LOW ONES", ("BLUE MARK: A LOW SWING.", f"PRESS {hop} JUST BEFORE IT LANDS."), 3, "dodge", lambda kind: kind == "low", bar="L...L..."),
        Step("PARRY", (f"TAP {guard} EXACTLY ON THE BEAT TO PARRY ANY SWING.", f"JUST HOLDING {guard} GUARDS, BUT IT STILL STINGS."), 3, "parry", bar="H...L..."),
        Step("GRABS", ("YELLOW MARK: A GRAB. IT GOES THROUGH YOUR GUARD.", f"HIT THEM FIRST: {punch} OR {kick} JUST BEFORE IT LANDS."), 2, "counter", bar="....G..."),
        Step("RIFFS", ("THESE ARE YOUR SPECIAL MOVES. NO JOYSTICK CIRCLES, JUST A RHYTHM:", "DING... DONG... BANG! PLAY THE MARKS, NOTHING ELSE BETWEEN."), 2, "riff", ghosts="P.P.K..."),
        Step("READ THEIR HANDS", ("BETWEEN SWINGS THEY GUARD. HANDS HIGH STOP PUNCHES,", "HANDS LOW STOP KICKS. HIT WHERE THE HANDS AREN'T."), 4, "hit", bar="stance"),
        Step("YOUR LAST NERVE", (f"FIGHTING WELL FILLS THE NERVE BAR. WHEN IT'S FULL, PRESS {sup},", f"THEN KNOCK WITH {punch}: SHAVE AND A HAIRCUT... TWO BITS!"), 1, "superdone",
             start=lambda match: setattr(match, "nerve", 100.0)),
    ]


class LessonSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.index = 0
        self.count = 0
        self.nextAt = None          # Wall-clock pause between steps
        self.finished = False

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.steps = Steps()
        currentScene.GetSystemByClass(CombatSystem).lesson = self.On
        currentScene.GetSystemByClass(HudSystem).showRiffs = False
        currentScene.CreateEntity("Lesson", [0, 0], [CanvasComponent(self.Draw, 55)])

    @property
    def step(self):
        return self.steps[self.index]

    def On(self, event, *args):
        if self.nextAt is not None or self.finished:
            return
        step = self.step
        if event == step.event and (not step.test or step.test(*args)):
            self.count += 1
            if self.count >= step.goal:
                self.nextAt = 1.0
                Sfx("ok")
                self.scene.effects.Word("NICE!", self.scene.player.x, 128, GREEN, 2, 1.0)

    def Advance(self):
        match = self.scene.match
        self.index += 1
        self.count = 0
        self.nextAt = None
        if self.index >= len(self.steps):
            self.index = len(self.steps) - 1
            self.count = self.step.goal
            self.finished = True
            self.scene.effects.Banner("READY!", 1.6, color=GOLD)
            Sfx("win")
            self.scene.SkipLesson()
            return
        match.ClearFrom(conductor.tick + 0.5)
        match.plannedTo = conductor.NextBar(3)
        self.scene.foe.stance = None
        self.scene.GetSystemByClass(HudSystem).showRiffs = self.step.event == "riff"
        if self.step.start:
            self.step.start(match)

    def Update(self, currentScene):
        match = currentScene.match
        if match.paused or self.finished:
            return
        if match.phase == "intro":
            match.phase = "fight"
            match.plannedTo = 8
        if self.nextAt is not None:
            if match.super is None:
                self.nextAt -= conductor.realDelta
                if self.nextAt <= 0:
                    self.Advance()
            return
        step, tick = self.step, conductor.tick
        if step.event == "near" and currentScene.enemy.x - currentScene.player.x < 66:
            self.On("near")
        if step.event == "superdone" and not match.super and match.nerve < 100:
            match.nerve = 100.0         # Fluffed it? Have another go
        if step.bar == "stance":
            currentScene.foe.stance = "high" if int(tick // 16) % 2 == 0 else "low"
        while match.plannedTo < tick + 18:
            start = match.plannedTo
            match.plannedTo += conductor.ticksPerBar
            if step.ghosts:
                opening = Opening(start, start + 8)
                opening.checked = True
                opening.ghosts = [(start + i, c, None) for i, c in enumerate(step.ghosts) if c != "."]
                match.openings.append(opening)
            elif step.bar and step.bar != "stance":
                for i, c in enumerate(step.bar):
                    if c != ".":
                        attack = Attack(start + i, c)
                        attack.phrase = Phrase()
                        match.attacks.append(attack)

    def Draw(self, target):
        step = self.step
        width = max(pixelfont.Width(line) for line in step.lines) + 28
        box = pygame.Rect(0, 48, max(width, 230), 56)
        box.centerx = 240
        Panel(target, box)
        pixelfont.Draw(target, step.title, 240, 54, GOLD, 1, 0.5, INK, bold=True)
        for i, line in enumerate(step.lines):
            pixelfont.Draw(target, line, 240, 67 + i * 11, CREAM, 1, 0.5)
        done = self.nextAt is not None or self.finished
        for i in range(step.goal):
            x = 240 + (i - (step.goal - 1) / 2) * 12
            pygame.draw.circle(target, INK, (x, 95), 5)
            pygame.draw.circle(target, GREEN if done or i < self.count else (84, 70, 104), (x, 95), 3)
        pixelfont.Draw(target, f"{self.index + 1}/{len(self.steps)}", box.right - 8, 54, DIM, 1, 1)


class LessonScene(FightScene):
    def __init__(self):
        super().__init__(OPPONENTS[0], [LessonSystem()])
        self.name = "Lesson"

    def Build(self):
        super().Build()
        self.match.scripted = True
        self.match.riffs = [RIFFS["doorbell"]]

    def SkipLesson(self):
        from game.noisecomplaint.scenes.towerscene import TowerScene
        save["lessonDone"] = True
        save.Write()
        self.transition.Go(TowerScene)
