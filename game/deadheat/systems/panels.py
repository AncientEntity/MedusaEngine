"""Full screen panels: briefing, clue cards, the notebook, results and pause. The world stops while one is open."""
import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.deadheat import pixelfont as pf
from game.deadheat.carart import CarSprites
from game.deadheat.citymap import *
from game.deadheat.components.car import CAR_KINDS
from game.deadheat.controls import Controls
from game.deadheat.palette import *
from game.deadheat.portraits import Portrait
from game.deadheat.save import Save
from game.deadheat.sound import Audio, SoundSystem
from game.deadheat.systems.rendering import CanvasComponent, NoirRenderingSystem
from game.deadheat.systems.world import ORDER_FADE, ORDER_PANEL, WorldArt
from game.deadheat.ui import *


class Panel:
    """update gets called with real time while on top. The panels under it are not drawn unless seeThrough is set."""
    seeThrough = False

    def __init__(self):
        self.age = 0.0
        self.stack = None

    def Update(self, dt, mouse):
        pass

    def Draw(self, target):
        pass

    def Close(self):
        self.stack.Pop(self)


class PanelSystem(EntitySystem):
    def __init__(self, clock):
        super().__init__()
        self.removeOnHeadless = True
        self.clock = clock
        self.panels = []
        self.fade = 1.0        # 1 is shut, 0 is open
        self.fadeGoal = 0.0
        self.whenShut = None

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        currentScene.CreateEntity("Panels", [0, 0], [CanvasComponent(self.Draw, ORDER_PANEL)])
        currentScene.CreateEntity("Blinds", [0, 0], [CanvasComponent(self.DrawBlinds, ORDER_FADE)])

    def Push(self, panel):
        panel.stack = self
        self.panels.append(panel)
        self.clock.stopped = True
        return panel

    def Pop(self, panel):
        if panel in self.panels:
            self.panels.remove(panel)
        self.clock.stopped = bool(self.panels)

    def Clear(self):
        self.panels.clear()
        self.clock.stopped = False

    def Cut(self, func):
        """Shut the blinds, run func out of sight, and open them again."""
        if self.whenShut is None:
            self.whenShut = func
            self.fadeGoal = 1.0
            Audio.Play("blinds", 0.5)

    def Update(self, currentScene : Scene):
        dt = min(self.game.deltaTime, 0.05)
        self.fade += max(-dt * 3.4, min(dt * 3.4, self.fadeGoal - self.fade))
        if self.whenShut and self.fade >= 1:
            func, self.whenShut = self.whenShut, None
            self.fadeGoal = 0.0
            func()
        sound = currentScene.GetSystemByClass(SoundSystem)
        if sound:
            sound.duck = 0.55 if any(isinstance(p, PausePanel) for p in self.panels) else 1.0
            if self.clock.stopped:
                sound.engine, sound.screech = None, 0.0
        if self.panels:
            top = self.panels[-1]
            top.age += dt
            if self.whenShut is None and self.fade < 0.4:
                top.Update(dt, currentScene.GetSystemByClass(NoirRenderingSystem).mouse)

    def Draw(self, target, camera):
        first = len(self.panels) - 1
        while first > 0 and self.panels[first].seeThrough:
            first -= 1
        for panel in self.panels[max(0, first):]:
            panel.Draw(target)

    def DrawBlinds(self, target, camera):
        if self.fade > 0.01:
            slat = 24
            for i in range(15):
                part = min(1, max(0, self.fade * 1.6 - i * 0.04))
                if part > 0:
                    target.fill(INK, (0, i * slat, 640, math.ceil(slat * part)))


# ---------------------------------------------------------------------------------------------------------- menus
def VolumeItems():
    def SetMusic(v):
        Save.music = v
        Save.Write()

    def SetSound(v):
        Save.sound = v
        Save.Write()
    return [("MUSIC", lambda: Save.music, SetMusic), ("SOUND", lambda: Save.sound, SetSound)]


class PausePanel(Panel):
    seeThrough = True

    def __init__(self, title, restartLabel, onRestart, onMenu):
        super().__init__()
        self.title = title
        self.menu = Menu([("RESUME", self.Close), (restartLabel, onRestart), ("HOW TO PLAY", lambda: self.stack.Push(HelpPanel())),
                          *VolumeItems(), ("QUIT TO MENU", onMenu)], 250, 142)

    def Update(self, dt, mouse):
        if Controls.Back() and self.age > 0.1:
            self.Close()
            return
        self.menu.Update(mouse, dt)

    def Draw(self, target):
        Dim(target, 185)
        pf.Draw(target, "ENGINE OFF", 320, 82, AMBER, 4, "center", INK)
        pf.Draw(target, self.title, 320, 118, FOG, 1, "center")
        self.menu.Draw(target)


class HelpPanel(Panel):
    """One screen: what you do, and which keys do it."""
    def Update(self, dt, mouse):
        if self.age > 0.2 and (Controls.Confirm() or Controls.Back() or Controls.clicked):
            Audio.Play("paper", 0.6)
            Save.seenHelp = True
            Save.Write()
            self.Close()

    def Draw(self, target):
        Dim(target, 235)
        pf.Draw(target, "HOW A CASE GOES", 320, 18, AMBER, 3, "center", INK)
        steps = [("1", "CHASE LEADS", "Drive through the pins before the evidence is gone. Fast roads, few minutes.", "habit"),
                 ("2", "CROSS THEM OFF", "Each clue fits some suspects and not others. Cross off the ones it can't be.", "log"),
                 ("3", "BREAK THE ALIBI", "Every suspect was seen too far away, too late. Take their car and beat their time.", "finish")]
        for i, (number, title, text, icon) in enumerate(steps):
            x = 26 + i * 200
            Paper(target, (x, 52, 188, 118), CREAM)
            target.blit(pygame.transform.scale(Icon(icon), (48, 48)), (x + 10, 60))
            pf.Draw(target, number, x + 160, 62, RED, 4)
            pf.Draw(target, title, x + 10, 114, INK)
            pf.DrawWrapped(target, text, x + 10, 127, 170, SEPIA)
        rows = [("WASD", "or ARROWS: drive"), ("SPACE", "handbrake: slide round corners to build NERVE"),
                ("SHIFT", "spend NERVE on a burst of speed"), ("TAB", "notebook: map, clues, and who you accuse"),
                ("1-5", "cross a suspect off"), ("ESC", "pause")]
        for i, (key, text) in enumerate(rows):
            KeyCap(target, key, 60 + (i % 2) * 270, 190 + (i // 2) * 22, text)
        pf.DrawWrapped(target, "If your lap is too slow, either you drove it badly or you have the wrong person. Working out which is the job.",
                       110, 266, 420, AMBER, 1, "center")
        KeyRow(target, [("ENTER", "back")], 320, 324)


class BriefPanel(Panel):
    def __init__(self, case, number, onDone):
        super().__init__()
        self.case, self.number, self.onDone = case, number, onDone

    def Update(self, dt, mouse):
        text = len(self.case.brief)
        if int(self.age * 70) < text and int(self.age * 70) % 4 == 0 and int((self.age - dt) * 70) != int(self.age * 70):
            Audio.Play("type", 0.25)
        if Controls.Confirm() or Controls.clicked:
            if self.age * 70 < text:
                self.age = text / 70 + 0.01
            elif self.age > 0.4:
                Audio.Play("paper", 0.7)
                self.Close()
                self.onDone()

    def Draw(self, target):
        case = self.case
        target.fill((16, 17, 32))
        for i in range(0, 760, 38):
            pygame.draw.line(target, (22, 24, 44), (i, 0), (i - 120, 360), 12)
        slide = max(0, 1 - self.age * 4)
        x = 20 - int(slide * 200)
        Paper(target, (x, 14, 350, 160), CREAM)
        pf.Draw(target, self.number, x + 12, 24, SEPIA)
        pf.Draw(target, case.title, x + 12, 38, INK, 2)
        pf.Draw(target, "VICTIM: " + case.victim, x + 12, 60, RED_DARK)
        pf.DrawWrapped(target, case.brief, x + 12, 78, 328, INK, letters=int(self.age * 70), spacing=12)
        DrawMap(target, 388, 18, WorldArt.Get(), case)
        for i, suspect in enumerate(case.suspects):
            rise = max(0, 1 - max(0, self.age - 0.25 - i * 0.1) * 5)
            SuspectCard(target, suspect, CardX(i, len(case.suspects)), 208 + int(rise * 170), i + 1, False)
        if self.age * 70 > len(case.brief) or self.age > 2:
            KeyRow(target, [("ENTER", "get in the car")], 195, 186)


class CluePanel(Panel):
    seeThrough = True

    def __init__(self, director, clue):
        super().__init__()
        self.director, self.clue = director, clue

    def Update(self, dt, mouse):
        d = self.director
        number = Controls.Number()
        if Controls.clicked and self.age > 0.3:
            for i in range(len(d.case.suspects)):
                if pygame.Rect(CardX(i, len(d.case.suspects)), 200, CARD_W, CARD_H).collidepoint(mouse):
                    number = i
        if number is not None and number < len(d.case.suspects):
            d.ToggleCross(number)
        elif self.age > 0.55 and (Controls.Confirm() or Controls.Notebook()):
            Audio.Play("paper", 0.6)
            wantsMap = Controls.Notebook()
            self.Close()
            d.ClueClosed()
            if wantsMap and not self.stack.panels:
                self.stack.Push(NotebookPanel(d))

    def Draw(self, target):
        Dim(target, 170)
        clue, case = self.clue, self.director.case
        drop = max(0, 1 - self.age * 7)
        y = 34 - int(drop * 200)
        Paper(target, (130, y, 380, 118), CREAM)
        pygame.draw.rect(target, PAPER, (140, y + 10, 64, 64))
        pygame.draw.rect(target, SEPIA, (140, y + 10, 64, 64), 1)
        target.blit(pygame.transform.scale(Icon(clue.icon), (48, 48)), (148, y + 18))
        pf.Draw(target, clue.title, 216, y + 12, RED_DARK, 2)
        pf.DrawWrapped(target, clue.text, 216, y + 36, 284, INK, spacing=13)
        pf.Draw(target, f"CLUE {len(self.director.found)} OF {len(case.clues) + len(case.file)}", 140, y + 100, SEPIA)
        if clue.shortcuts:
            Stamp(target, "SHORT CUT", 460, y + 104, RED, 1, self.age - 0.35, -6)
        pf.Draw(target, "Whose way to the body goes past it? TAB has the map." if clue.shortcuts else "Who does it fit? Cross off the ones it can't be.", 320, 168, CREAM, 1, "center", INK)
        for i, suspect in enumerate(case.suspects):
            SuspectCard(target, suspect, CardX(i, len(case.suspects)), 200 + int(max(0, 1 - self.age * 5) * 180), i + 1, i in self.director.crossed)
        KeyRow(target, [("1-" + str(len(case.suspects)), "cross off"), ("TAB", "map"), ("SPACE", "drive on")], 320, 340)


class NotebookPanel(Panel):
    """The map, the clues and the suspects together. This is where you accuse someone."""
    def __init__(self, director, forced=""):
        super().__init__()
        self.director, self.forced = director, forced
        d = director
        left = [i for i in range(len(d.case.suspects)) if i not in d.crossed]
        self.index = d.accused if d.accused is not None else (left[0] if left else 0)

    def Update(self, dt, mouse):
        d = self.director
        count = len(d.case.suspects)
        move = Controls.MoveX()
        if move:
            self.index = (self.index + move) % count
            Audio.Play("tick", 0.5)
        number = Controls.Number()
        if number is not None and number < count:
            self.index = number
            d.ToggleCross(number)
        if Controls.clicked:
            for i in range(count):
                if pygame.Rect(CardX(i, count), 200, CARD_W, CARD_H).collidepoint(mouse):
                    if i == self.index:
                        self.Accuse()
                        return
                    self.index = i
                    Audio.Play("tick", 0.5)
        if Controls.Enter() and self.age > 0.25:
            self.Accuse()
        elif (Controls.Notebook() or Controls.Back()) and self.age > 0.15:
            if self.forced:
                Audio.Play("deny", 0.5)
            else:
                Audio.Play("paper", 0.6)
                self.Close()

    def Accuse(self):
        Audio.Play("select", 0.8)
        self.stack.Push(PlanPanel(self.director, self.index))

    def Draw(self, target):
        d, case = self.director, self.director.case
        target.fill((58, 40, 42))
        for i in range(0, 640, 64):
            pygame.draw.line(target, (50, 34, 38), (i, 0), (i, 360), 3)
        DrawMap(target, 12, 8, WorldArt.Get(), case, d.known, [l.parentEntity.position for l in d.OpenLeads() if not l.ride], d.crossed, self.index,
                d.playerPosition())
        Paper(target, (264, 5, 368, 188), CREAM)
        pf.Draw(target, case.title, 274, 12, INK)
        pf.Draw(target, f"ATTEMPTS {d.lapsLeft}", 622, 12, RED_DARK, 1, "right")
        y = 27
        spacing = 11
        if not d.found:
            pf.DrawWrapped(target, "No clues yet. You could accuse someone on a hunch. People have.", 274, y, 346, SEPIA)
        for clue in d.found:
            target.blit(Chip(clue.icon, 12), (274, y - 2))
            y = pf.DrawWrapped(target, clue.text, 291, y, 334, INK if clue.pos else SEPIA, spacing=spacing) + 3
        if self.forced:
            pf.Draw(target, self.forced, 448, 182, RED, 1, "center")
        for i, suspect in enumerate(case.suspects):
            SuspectCard(target, suspect, CardX(i, len(case.suspects)), 206, i + 1, i in d.crossed, i == self.index, 6 if i == self.index else 0)
        keys = [("< >", "choose"), ("1-" + str(len(case.suspects)), "cross off"), ("ENTER", "accuse")]
        if not self.forced:
            keys.append(("TAB", "keep driving"))
        KeyRow(target, keys, 320, 345)


class PlanPanel(Panel):
    """Read the alibi, look at the map, and decide whether to drive it."""
    seeThrough = True

    def __init__(self, director, index):
        super().__init__()
        self.director, self.index = director, index

    def Update(self, dt, mouse):
        if self.age < 0.25:
            return
        if Controls.Confirm() or (Controls.clicked and pygame.Rect(150, 40, 340, 280).collidepoint(mouse)):
            Audio.Play("select", 1)
            self.director.BeginLap(self.index)
        elif Controls.Back() or Controls.Notebook() or Controls.clicked:
            self.Close()

    def Draw(self, target):
        Dim(target, 170)
        case, s = self.director.case, self.director.case.suspects[self.index]
        Paper(target, (150, 40, 340, 272), CREAM)
        pygame.draw.rect(target, INK, (163, 53, 98, 114))
        target.blit(pygame.transform.scale(Portrait(s.face, s.colour), (96, 112)), (164, 54))
        pf.Draw(target, s.name, 274, 54, INK, 1)
        pf.Draw(target, s.role, 274, 66, SEPIA)
        pf.DrawWrapped(target, f"\"{s.line}\"", 274, 82, 206, INK)
        car, colour = s.driven
        frame = CarSprites(car, colour)[int(self.age * 14) % 64]
        target.blit(frame, (270, 116))
        swapped = s.driven != (s.car, s.colour) and any(c.icon == "log" for c in self.director.found)
        pf.Draw(target, f"{colour} {'SALOON' if car == 'CLEANER' else car}" + (" (SWAPPED)" if swapped else ""), 326, 132, INK)
        blurb = "Black, quick, and stinks of bleach." if car == "CLEANER" else CAR_KINDS[car]["blurb"]
        pf.Draw(target, blurb, 326, 144, SEPIA)
        y = 178
        stops = case.Stops(s)
        labels = ["SEEN AT"] + (["THEN"] if case.via else []) + ["BODY AT"]
        for label, node in zip(labels, stops):
            pf.Draw(target, label, 166, y, SEPIA)
            pf.Draw(target, PLACES[node][0], 220, y, RED_DARK)
            y += 14
        pf.Draw(target, "COULD THEY MAKE IT IN", 166, y + 8, INK)
        pf.Draw(target, f"{s.window:.1f}s", 166, y + 20, RED, 3)
        pf.Draw(target, f"ATTEMPTS LEFT: {self.director.lapsLeft}", 474, y + 26, SEPIA, 1, "right")
        how = [c for c in case.clues if c.shortcuts]
        if any(c in self.director.found for c in how):
            pf.Draw(target, "SHORT CUTS: " + ", ".join(SHORTCUTS[k]["name"] for k in self.director.known), 166, y + 48, INK)
        else:
            pf.Draw(target, "You still don't know HOW it was driven. By road, it looks slow.", 320, y + 48, RED, 1, "center")
        KeyRow(target, [("ENTER", "drive it"), ("ESC", "think again")], 320, 294, INK)


class LapFailPanel(Panel):
    seeThrough = True

    def __init__(self, director, index, over, text):
        super().__init__()
        self.director, self.text, self.over = director, text, over
        name = director.case.suspects[index].name.split()[-1]
        self.menu = Menu([(f"DRIVE {name}'S LAP AGAIN", lambda: director.BeginLap(index)), ("BACK TO THE NOTEBOOK", self.Think)], 320, 250, INK, 20, "center", active=AMBER)

    def Think(self):
        self.Close()
        self.stack.Push(NotebookPanel(self.director, "THE LEADS HAVE GONE COLD. ACCUSE SOMEONE."))

    def Update(self, dt, mouse):
        if self.age > 0.8:
            self.menu.Update(mouse, dt)

    def Draw(self, target):
        Dim(target, 140)
        Paper(target, (150, 60, 340, 240), CREAM)
        Stamp(target, "ALIBI HOLDS", 320, 100, STEEL, 3, self.age - 0.15, -6)
        if self.over is not None:
            pf.Draw(target, f"+{self.over:.1f}s", 320, 134, RED, 3, "center")
        pf.DrawWrapped(target, self.text, 180, 168, 280, INK, 1, "center", spacing=13)
        n = self.director.lapsLeft
        pf.Draw(target, f"{n} ATTEMPT{'S' if n != 1 else ''} LEFT", 320, 220, RED_DARK, 1, "center")
        if self.age > 0.8:
            self.menu.Draw(target)


class SolvedPanel(Panel):
    seeThrough = True

    def __init__(self, director, index, margin, stars, notes, onDone):
        super().__init__()
        self.director, self.suspect, self.margin, self.stars, self.notes, self.onDone = director, director.case.suspects[index], margin, stars, notes, onDone
        self.page = 0
        self.rung = 0

    def Update(self, dt, mouse):
        due = int(max(0, self.age - 0.9) / 0.35) if self.page == 0 else 0
        if self.page == 0 and self.rung < min(due, self.stars):
            self.rung += 1
            Audio.Play("star", 0.8)
        if (Controls.Confirm() or Controls.clicked) and self.age > (1.2 if self.page == 0 else 0.4):
            Audio.Play("paper", 0.6)
            self.page += 1
            self.age = 0
            if self.page > (1 if self.director.case.reveal else 0):
                self.Close()
                self.onDone()

    def Draw(self, target):
        Dim(target, 190)
        s, case = self.suspect, self.director.case
        if self.page == 0:
            Paper(target, (110, 34, 420, 262), CREAM)
            pygame.draw.rect(target, INK, (127, 51, 98, 114))
            target.blit(pygame.transform.scale(Portrait(s.face, s.colour), (96, 112)), (128, 52))
            pf.Draw(target, s.name, 242, 54, INK, 2 if pf.Width(s.name, 2) < 280 else 1)
            pf.DrawWrapped(target, f"\"{s.confession}\"", 242, 78, 274, SEPIA, letters=int(self.age * 60), spacing=13)
            pf.Draw(target, f"WITH {self.margin:.1f}s TO SPARE", 242, 132, RED_DARK, 2)
            for i, (label, won) in enumerate(self.notes):
                x = 130 + i * 132
                shown = won and self.rung > sum(1 for _, w in self.notes[:i] if w)
                self._Star(target, x + 60, 202, AMBER if shown else PAPER_DARK, 15 if shown else 12)
                pf.Draw(target, label, x + 60, 224, INK if shown else PAPER_DARK, 1, "center")
            Stamp(target, "ALIBI BROKEN", 320, 262, RED, 3, self.age - 0.25, -5)
        else:
            Paper(target, (110, 80, 420, 190), CREAM)
            y = 96
            letters = int(self.age * 80)
            for line in case.reveal:
                y = pf.DrawWrapped(target, line, 130, y, 380, INK, letters=letters, spacing=13) + 12
                letters -= len(line)
        KeyRow(target, [("ENTER", "go on")], 320, 312)

    @staticmethod
    def _Star(target, x, y, colour, size):
        points = [(x + math.sin(i * math.pi / 5) * (size if i % 2 == 0 else size * 0.45), y - math.cos(i * math.pi / 5) * (size if i % 2 == 0 else size * 0.45)) for i in range(10)]
        pygame.draw.polygon(target, INK, [(px + 2, py + 2) for px, py in points])
        pygame.draw.polygon(target, colour, points)


class ChoicePanel(Panel):
    """A headline, a few lines and some choices. Used for every kind of ending."""
    seeThrough = True

    def __init__(self, stamp, colour, lines, items, face=None):
        super().__init__()
        self.stamp, self.colour, self.lines, self.face = stamp, colour, lines, face
        self.menu = Menu(items, 320, 252 - max(0, len(items) - 2) * 10, INK, 20, "center")

    def Update(self, dt, mouse):
        if self.age > 0.6:
            self.menu.Update(mouse, dt)

    def Draw(self, target):
        Dim(target, 200)
        Paper(target, (120, 46, 400, 256), CREAM)
        Stamp(target, self.stamp, 320, 88, self.colour, 3, self.age - 0.1, -5)
        y = 124
        for line in self.lines:
            y = pf.DrawWrapped(target, line, 150, y, 340, INK, 1, "center", spacing=13) + 5
        self.menu.Draw(target)


class EndingPanel(Panel):
    LINES = ["Mabel Price drove the black car for eleven years. She sent you to every body, and then she sent herself.",
             "They found four hundred violet drops in the boot, and a stopwatch.",
             "Port Medusa sleeps a little better. Somebody else is on the radio now. He gets the addresses wrong.",
             "You keep the stopwatch."]

    def __init__(self, onDone):
        super().__init__()
        self.onDone = onDone

    def Update(self, dt, mouse):
        if (Controls.Confirm() or Controls.clicked) and self.age > 2:
            if self.age < 15:
                self.age = 15
            else:
                self.onDone()

    def Draw(self, target):
        target.fill((12, 12, 24))
        for i in range(0, 760, 38):
            pygame.draw.line(target, (18, 19, 38), (i, 0), (i - 120, 360), 14)
        face = Portrait({"skin": 0, "hair": "white", "woman": True, "style": "curls", "headset": True, "coat": "plum"}, "RED")
        pygame.draw.rect(target, CREAM, (56, 70, 154, 178))
        target.blit(pygame.transform.scale(face, (144, 168)), (61, 75))
        Stamp(target, "CASE CLOSED", 132, 262, RED, 2, self.age - 0.8, -8)
        letters = int(self.age * 34)
        y = 62
        for line in self.LINES:
            y = pf.DrawWrapped(target, line, 240, y, 350, CREAM, letters=letters, spacing=14) + 14
            letters -= len(line)
        if self.age > 11:
            pf.Draw(target, "DEAD HEAT", 415, 238, AMBER, 4, "center", RED_DARK)
            total = sum(Save.stars.values())
            pf.Draw(target, f"STARS {total} OF 15", 415, 276, FOG, 1, "center")
        if self.age > 13:
            KeyRow(target, [("ENTER", "the city still needs you")], 415, 306)
