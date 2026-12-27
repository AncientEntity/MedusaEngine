"""The doorstep. Politeness is attempted."""
import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from engine.input import Input
from game.noisecomplaint import assets, controls, pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.opponents import FINAL, OPPONENTS
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import session
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.scenes.titlescene import CREAM, DIM, GOLD, INK
from game.noisecomplaint.systems.menusystem import Panel
from game.noisecomplaint.systems.rendering import CanvasComponent
from game.noisecomplaint.systems.transition import TransitionSystem

SPEED = 38      # Letters per second


class DialogueSystem(EntitySystem):
    """lines: [(speaker key, text)]. Calls onDone after the last one."""
    def __init__(self, lines, onDone, onLine=None):
        super().__init__([])
        self.lines, self.onDone, self.onLine = lines, onDone, onLine
        self.index = 0
        self.shown = 0.0
        self.delay = 0.0
        self.mouseWasDown = True
        self.done = False

    def OnEnable(self, currentScene):
        currentScene.CreateEntity("Dialogue", [0, 0], [CanvasComponent(self.Draw, 100)])

    def Update(self, currentScene):
        if self.done or currentScene.GetSystemByClass(TransitionSystem).busy:
            return
        if self.delay > 0:
            self.delay -= conductor.realDelta
            return
        text = self.lines[self.index][1]
        before = int(self.shown)
        self.shown = min(len(text), self.shown + conductor.realDelta * SPEED)
        if int(self.shown) // 3 != before // 3:
            Sfx("blip", 0.7)
        down = Input.MouseButtonPressed(0)
        clicked, self.mouseWasDown = down and not self.mouseWasDown, down
        if Input.KeyDown(pygame.K_ESCAPE):
            self.done = True
            self.onDone()
        elif controls.Confirm() or clicked:
            if self.shown < len(text):
                self.shown = len(text)
            elif self.index + 1 < len(self.lines):
                self.index += 1
                self.shown = 0.0
                Sfx("move")
                if self.onLine:
                    self.onLine(self.index)
            else:
                self.done = True
                self.onDone()

    def Draw(self, target):
        if self.delay > 0 or not self.lines:
            return
        speaker, text = self.lines[self.index]
        left = speaker == "nod"
        Panel(target, (10, 194, 460, 70))
        portrait = assets.Image(f"fighters/{speaker}_portrait") if speaker else None
        if portrait:
            x = 14 if left else 382
            target.blit(portrait if left else pygame.transform.flip(portrait, True, False), (x, 189))
        name = "" if not speaker else "WILMA" if left else next(o.name for o in OPPONENTS if o.key == speaker)
        x, width = (104, 350) if left else (24, 350)
        if not speaker:
            x, width = 28, 424
        color = (150, 206, 250) if left else next((o.color for o in OPPONENTS if o.key == speaker), GOLD)
        pixelfont.Draw(target, name, x, 202, color, 1, 0, INK)
        used = 0
        for i, line in enumerate(pixelfont.Wrap(text, width // 2)):
            part = line[:max(0, int(self.shown) - used)]
            used += len(line) + 1
            pixelfont.Draw(target, part, x, 216 + i * 18, CREAM, 2)
        if self.shown >= len(text) and pygame.time.get_ticks() % 800 < 500:
            pixelfont.Draw(target, "ENTER", 372 if not left else 458, 252, DIM, 1, 1)


class StoryScene(BaseScene):
    def __init__(self):
        self.opponent = OPPONENTS[session.opponent]
        self.home = session.opponent == FINAL
        lines = list(self.opponent.intro)
        self.dialogue = DialogueSystem(lines, self.Fight, self.OnLine)
        self.dialogue.delay = 0.9
        super().__init__("Doorstep", "menu", [self.dialogue])

    def Build(self):
        self.Backdrop("bedroom" if self.home else "corridor")
        nod = assets.Fighter("nod")
        self.CreateEntity("Wilma", [-74, 50], [SpriteRenderer(nod.Get("idle0", 1), 20)]).GetComponent(SpriteRenderer).offset = nod.Offset(1)
        sprites = assets.Fighter(self.opponent.key)
        self.neighbour = SpriteRenderer(sprites.Get("idle0", -1), 10)
        self.neighbour.offset = sprites.Offset(-1)
        self.neighbour.enabled = False
        self.CreateEntity("Neighbour", [4 if not self.home else 40, 48], [self.neighbour])
        if not self.home:
            self.Canvas("Knocks", self.DrawKnock, 90)
            self.Canvas("Door", self.DrawDoor, 5)
            Sfx("knock")

    def OnLine(self, index):
        if index == 1:          # The door opens on their first line
            self.neighbour.enabled = True
            Sfx("slam" if self.home else "guard")
            self.effects.Shake(3)

    def DrawKnock(self, target):
        if self.dialogue.delay > 0:
            for i in range(3):
                if self.dialogue.delay < 0.85 - i * 0.22:
                    pixelfont.Draw(target, "KNOCK", 162 + i * 78, 46 - (i % 2) * 16, GOLD, 2, 0.5, INK, bold=True)

    def DrawDoor(self, target):
        """Light spills out when somebody answers."""
        if self.neighbour.enabled:
            pygame.draw.rect(target, tuple(int(c * 0.55) for c in self.opponent.color), (199, 39, 92, 143))
            pygame.draw.rect(target, INK, (199, 39, 92, 143), 1)
            pygame.draw.rect(target, (126, 56, 60), (199, 39, 12, 143))

    def Fight(self):
        from game.noisecomplaint.scenes.fightscene import FightScene
        self.transition.Go(FightScene)
