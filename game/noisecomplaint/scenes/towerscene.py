"""Pick a neighbour. The block gets quieter as you go."""
import pygame

from engine.ecs import EntitySystem
from game.noisecomplaint import assets, controls, pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.opponents import OPPONENTS, FINAL
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save, session
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.scenes.titlescene import CREAM, DIM, DrawWindows, FLOORS, GOLD, INK, RacketSystem
from game.noisecomplaint.systems.menusystem import DIFFICULTIES, Panel
from game.noisecomplaint.systems.rendering import CanvasComponent
from engine.input import Input
from engine.systems.renderer import RenderingSystem

GRADE_COLORS = {"S": (255, 214, 96), "A": (130, 240, 170), "B": (120, 190, 255), "C": (220, 170, 240), "D": (190, 180, 200)}


class TowerSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        target = min(save["beaten"] + 1, FINAL)
        self.floor = FLOORS.index(target)
        self.age = 0.0
        self.mouseWasDown = True

    @property
    def index(self):
        return FLOORS[self.floor]

    @property
    def locked(self):
        return self.index > save["beaten"] + 1

    def OnEnable(self, currentScene):
        currentScene.CreateEntity("Windows", [0, 0], [CanvasComponent(lambda t: DrawWindows(t, self.floor), 1)])
        currentScene.CreateEntity("Card", [0, 0], [CanvasComponent(self.Draw, 100)])

    def Update(self, currentScene):
        self.age += conductor.realDelta
        if currentScene.transition.busy:
            return
        step = controls.Down("down") - controls.Down("up")
        mouse, down = RenderingSystem.instance.mouse, Input.MouseButtonPressed(0)
        clicked, self.mouseWasDown = down and not self.mouseWasDown, down
        go = controls.Confirm() and self.age > 0.1
        if step:
            self.floor = (self.floor + step) % len(FLOORS)
            Sfx("move")
        if clicked and 260 < mouse[0] < 450 and 24 < mouse[1] < 262:
            floor = max(0, min(4, int((mouse[1] - 24) // 47)))
            go = floor == self.floor
            if not go:
                Sfx("move")
            self.floor = floor
        elif clicked and pygame.Rect(14, 14, 232, 214).collidepoint(mouse):
            go = True
        if controls.Cancel():
            from game.noisecomplaint.scenes.titlescene import TitleScene
            Sfx("back")
            currentScene.transition.Go(TitleScene)
        elif go:
            if self.locked:
                Sfx("miss")
                currentScene.effects.Shake(3)
                return
            Sfx("ok")
            session.opponent = self.index
            from game.noisecomplaint.scenes.storyscene import StoryScene
            currentScene.transition.Go(StoryScene)

    def Draw(self, target):
        opponent = OPPONENTS[self.index]
        Panel(target, (14, 14, 232, 214))
        beaten = save["beaten"] >= self.index
        if self.locked:
            pixelfont.Draw(target, f"FLAT {opponent.flat}", 130, 34, DIM, 2, 0.5, INK)
            pixelfont.Draw(target, "?", 130, 84, DIM, 8, 0.5, INK)
            home = self.index == FINAL
            for i, line in enumerate(("YOUR OWN FLAT. YOUR OWN BED.", "NOT WHILE THAT RACKET IS ON.") if home else ("YOU CAN'T HEAR THIS ONE YET", "OVER THE ONE DOWNSTAIRS.")):
                pixelfont.Draw(target, line, 130, 168 + i * 12, CREAM, 1, 0.5)
        else:
            portrait = assets.Image(f"fighters/{opponent.key}_portrait")
            frame = pygame.Rect(24, 24, 88, 76)
            pygame.draw.rect(target, INK, frame)
            pygame.draw.rect(target, tuple(int(c * 0.5) for c in opponent.color), frame.inflate(-4, -4))
            target.blit(portrait, (26, 26))
            name = opponent.name if pixelfont.Width(opponent.name, 2) < 120 else opponent.name.replace("YOUR ", "")
            scale = 2 if pixelfont.Width(name, 2) < 122 else 1
            pixelfont.Draw(target, name, 120, 28, opponent.color, scale, 0, INK)
            pixelfont.Draw(target, f"FLAT {opponent.flat}", 120, 48, CREAM)
            for i, line in enumerate(pixelfont.Wrap(opponent.noise, 116)):
                pixelfont.Draw(target, line, 120, 62 + i * 11, DIM)
            for i, line in enumerate(pixelfont.Wrap(opponent.blurb, 206)):
                pixelfont.Draw(target, line, 26, 112 + i * 12, CREAM)
            if opponent.reward:
                pixelfont.Draw(target, "TEACHES" if not beaten else "TAUGHT YOU", 26, 146, DIM)
                pixelfont.Draw(target, {"stomp": "OOM-PAH-PAH", "drop": "THE DROP", "demolition": "DEMOLITION", "lullaby": "LULLABY"}[opponent.reward]
                               if beaten else "A NEW RIFF", 100, 146, GOLD)
            best = save["grades"].get(opponent.key)
            if best:
                pixelfont.Draw(target, "BEST", 26, 166, DIM)
                pixelfont.Draw(target, best[0], 100, 160, GRADE_COLORS[best[0]], 3, 0, INK, bold=True)
                pixelfont.Draw(target, f"{best[1]} PTS", 126, 168, CREAM)
            pulse = conductor.Pulse(2)
            pixelfont.Draw(target, "ENTER: KNOCK ON THE DOOR" if self.index != FINAL else "ENTER: GO HOME", 130, 208, GOLD if pulse > 0.3 else CREAM, 1, 0.5, INK)
        pixelfont.Draw(target, f"W/S: FLOOR   ESC: MENU   {DIFFICULTIES[save['difficulty']]}", 16, 240, DIM, 1, 0, INK)


class TowerScene(BaseScene):
    def __init__(self):
        super().__init__("Tower", "menu", [TowerSystem(), RacketSystem()])

    def Build(self):
        self.Backdrop("tower_dawn" if save["finished"] else "tower")
