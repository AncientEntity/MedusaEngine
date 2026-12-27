import pygame

from engine.ecs import EntitySystem
from game.noisecomplaint import assets, pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.opponents import OPPONENTS
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import session
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.scenes.titlescene import CREAM, DIM, GOLD, INK
from game.noisecomplaint.scenes.towerscene import GRADE_COLORS, TowerScene
from game.noisecomplaint.systems.menusystem import Entry, MenuComponent, Panel


class TallySystem(EntitySystem):
    """Counts the numbers in one at a time, then stamps the grade."""
    def __init__(self):
        super().__init__([])
        self.age = 0.0
        self.rows = 0
        self.stamped = False

    def Update(self, currentScene):
        self.age += conductor.realDelta
        rows = min(6, int((self.age - 0.5) / 0.16))
        if rows > self.rows:
            self.rows = rows
            Sfx("move")
        if self.age > 1.75 and not self.stamped:
            self.stamped = True
            won = session.result["won"]
            Sfx("stamp")
            Sfx("win" if won else "back")
            currentScene.effects.Shake(4)
            if session.result["learned"]:
                Sfx("unlock")


class ResultsScene(BaseScene):
    def __init__(self):
        self.result = session.result
        self.opponent = OPPONENTS[session.opponent]
        self.tally = TallySystem()
        super().__init__("Results", "menu", [self.tally])

    def Build(self):
        self.Backdrop(self.opponent.room)
        self.Canvas("Report", self.Draw, 100)
        menu = MenuComponent(396, 218, 16, 0.5)
        self.CreateEntity("Menu", [0, 0], [menu])
        won = self.result["won"]
        entries = [Entry("CONTINUE" if won else "TRY AGAIN", self.Next if won else self.Again)]
        entries += [Entry("REMATCH", self.Again)] if won else []
        entries.append(Entry("BACK TO THE BLOCK", lambda: self.transition.Go(TowerScene)))
        menu.Open(entries if not (won and not self.result["final"]) else entries[:2])

    def Next(self):
        from game.noisecomplaint.scenes.endingscene import EndingScene
        self.transition.Go(EndingScene if self.result["final"] else TowerScene)

    def Again(self):
        from game.noisecomplaint.scenes.fightscene import FightScene
        self.transition.Go(FightScene)

    def Draw(self, target):
        result, stats = self.result, self.result["stats"]
        won = result["won"]
        veil = pygame.Surface((480, 270))
        veil.fill((20, 12, 34))
        veil.set_alpha(140)
        target.blit(veil, (0, 0))
        pixelfont.Draw(target, "COMPLAINT RESOLVED" if won else "COMPLAINT DISMISSED", 240, 12, GOLD if won else (255, 120, 110), 3, 0.5, INK, bold=True, shadow=INK)
        # What they had to say about it
        Panel(target, (12, 42, 456, 44))
        portrait = assets.Image(f"fighters/{self.opponent.key}_portrait")
        target.blit(portrait, (16, 42), (0, 14, 84, 41))
        lines = pixelfont.Wrap(self.opponent.defeat if won else self.opponent.victory, 340)
        for i, line in enumerate(lines):
            pixelfont.Draw(target, line, 108, 60 - (len(lines) - 1) * 6 + i * 12, CREAM)
        Panel(target, (12, 92, 210, 170))
        rows = (("ON THE BEAT", f"{round(stats.accuracy * 100)}%"), ("PERFECT HITS", str(stats.perfect)), ("ATTACKS ANSWERED", f"{stats.answered}/{stats.faced}"),
                ("PARRIES", str(stats.parries)), ("RIFFS PLAYED", str(stats.riffs)), ("BEST FLOW", str(stats.bestFlow)))
        for i, (name, value) in enumerate(rows[:self.tally.rows]):
            pixelfont.Draw(target, name, 24, 104 + i * 18, DIM)
            pixelfont.Draw(target, value, 210, 104 + i * 18, CREAM, 1, 1)
        if not self.tally.stamped:
            return
        pygame.draw.line(target, (122, 98, 168), (24, 212), (210, 212))
        if won:
            pixelfont.Draw(target, "GRADE", 24, 232, DIM)
            pixelfont.Draw(target, result["grade"], 84, 221, GRADE_COLORS[result["grade"]], 4, 0.5, INK, bold=True, shadow=INK)
            pixelfont.Draw(target, f"{stats.score} PTS", 210, 224, GOLD, 1, 1)
            if result["best"]:
                pixelfont.Draw(target, "NEW BEST!", 210, 240, (130, 240, 170), 1, 1)
        else:
            pixelfont.Draw(target, "THE NOISE GOES ON.", 117, 230, DIM, 1, 0.5)
        riff = result["learned"]
        Panel(target, (232, 92, 236, 112))
        if riff:
            pixelfont.Draw(target, "NEW RIFF", 350, 101, DIM, 1, 0.5)
            pixelfont.Draw(target, riff.name, 350, 114, GOLD, 2, 0.5, INK)
            self.DrawPattern(target, riff, 350, 146)
            for i, line in enumerate(pixelfont.Wrap(riff.note, 220)):
                pixelfont.Draw(target, line, 350, 170 + i * 11, CREAM, 1, 0.5)
        else:
            if won:
                self.DrawBreakdown(target, stats)
                return
            tips = ("MARKS ON THE TOP LINE ARE THEIRS.", "ANSWER EVERY ONE TO MAKE THEM DIZZY.", "GUARD ON THE BEAT TO PARRY.", "RIFFS HIT FAR HARDER THAN MASHING.", "A FULL NERVE BAR IS WASTED NERVE.")
            pixelfont.Draw(target, "HOUSE RULES", 350, 104, GOLD, 2, 0.5, INK)
            for i, line in enumerate(tips):
                pixelfont.Draw(target, line, 350, 128 + i * 14, CREAM, 1, 0.5)

    @staticmethod
    def DrawBreakdown(target, stats):
        """What the grade was made of, so the next attempt has something to aim at."""
        pixelfont.Draw(target, "HOW YOU WERE JUDGED", 350, 101, GOLD, 1, 0.5, INK)
        parts = (("TIMING", stats.accuracy), ("DEFENCE", stats.defence), ("HEALTH LEFT", stats.hpLeft / 0.7), ("RIFFS", stats.riffs / 6))
        for i, (name, value) in enumerate(parts):
            y = 118 + i * 20
            value = max(0, min(1, value))
            pixelfont.Draw(target, name, 244, y, DIM)
            pygame.draw.rect(target, INK, (322, y - 1, 134, 9), border_radius=2)
            pygame.draw.rect(target, GRADE_COLORS["A" if value > 0.85 else "B" if value > 0.6 else "C"], (323, y, round(132 * value), 7), border_radius=2)

    @staticmethod
    def DrawPattern(target, riff, x, y):
        from game.noisecomplaint import controls
        left = x - riff.length * 20 / 2
        lit = int(conductor.beat * 2) % (riff.length + 3)
        for i, c in enumerate(riff.pattern):
            box = pygame.Rect(round(left + i * 20), y, 17, 17)
            if c == ".":
                target.fill(DIM, (box.centerx - 2, box.centery - 1, 4, 3))
                continue
            pygame.draw.rect(target, INK, box.inflate(2, 2), border_radius=4)
            pygame.draw.rect(target, GOLD if i == lit else (206, 190, 230), box, border_radius=8 if c == "P" else 3)
            pixelfont.Draw(target, controls.KeyName("punch" if c == "P" else "kick")[:1], box.centerx + 1, y + 5, INK, 1, 0.5, bold=True)
