"""After closing: the receipt for the night, and the rent."""
from game.core.run import Run
from game.core.sound import Play
from game.core.topbar import Money
from game.data.shop import NIGHTS, LATE_RENT_FLOAT
from game.scenes.basescene import *
from game.systems.continuesystem import ContinueSystem

LINE_TIME = 0.32


class LedgerScene(BaseScene):
    music = "music_foundry"
    background = "bg_shop"
    canPause = False

    def GameSystems(self):
        return [ContinueSystem()]

    def Build(self):
        run = self.run = Run.current
        info = run.NightInfo()
        scrap = (run.hellbox + 1) // 2
        opening = run.money - run.earned - run.tips + run.spentRush
        run.money += scrap - info.rent
        self.failed = run.money < 0
        self.late = self.failed and not run.lateRent and run.candles > 1
        run.score += run.earned + run.tips + run.trueTonight * 5 + run.candles * 5
        run.seen += [g for g in run.guests if g not in run.seen]
        self.rows = [("Left in the till", Money(opening), PAPER_INK),
                     (f"{run.servedTonight} words sold", f"+${run.earned}", PAPER_INK),
                     ("Tips", f"+${run.tips}", PAPER_INK)]
        if run.spentRush:
            self.rows.append(("Rush casting", f"-${run.spentRush}", RED_DARK))
        if scrap:
            self.rows.append((f"Hell box scrap ({run.hellbox})", f"+${scrap}", PAPER_INK))
        self.rows += [("Rent", f"-${info.rent}", RED_DARK), None,
                      ("IN THE TILL", Money(run.money), PAPER_INK if run.money >= 0 else RED), None,
                      ("True words", f"{run.trueTonight} of {run.servedTonight}", GHOST_DARK),
                      ("Guests who gave up", str(run.missedTonight), RED_DARK if run.missedTonight else GHOST_DARK),
                      ("Wrong keys", str(run.typosTonight), GHOST_DARK),
                      ("Your setting speed", f"{round(60 / (Save.Get('secondsPerLetter') * 5))} words a minute", GHOST_DARK)]
        if self.late:
            self.failed = False
            run.lateRent = True
            run.candles -= 1
            run.money = LATE_RENT_FLOAT
        self.shown = 0
        self.time = -0.3
        self.AddPanel("Receipt", (190, 10, 262, 342), self.DrawReceipt, lambda: self.shown, 20)

    def Update(self):
        super().Update()
        self.time += self.game.deltaTime
        if self.shown <= len(self.rows) and self.time > (self.shown + 1) * LINE_TIME:
            self.shown += 1
            if self.shown <= len(self.rows) and self.rows[self.shown - 1]:
                Play("print")
            if self.shown == len(self.rows) + 1:
                Play("lose" if self.failed else "candleout" if self.late else "stamp")
                self.effects.Shake(4)

    def Next(self):
        run = self.run
        if self.shown <= len(self.rows):
            self.time = len(self.rows) * LINE_TIME * 2
            self.shown = len(self.rows)
            return
        Play("click")
        from game.scenes.endingscene import EndingScene
        from game.scenes.foundryscene import FoundryScene
        if self.failed or run.night == len(NIGHTS):
            run.outcome = "evicted" if self.failed else "won"
            self.GoTo(EndingScene)
            return
        run.night += 1
        run.ResetNight()
        run.BookGuests()
        Save.Set("run", run.ToDict())
        Save.Store()
        self.GoTo(FoundryScene)

    def DrawReceipt(self, surface):
        Paper(surface, (0, 0, 258, 338))
        for x in range(0, 258, 8):      # Torn edge
            pygame.draw.polygon(surface, (0, 0, 0, 0), [(x, 338), (x + 4, 332), (x + 8, 338), (x + 8, 342), (x, 342)])
        Text(surface, "QUOIN & CO.", 129, 14, RED_DARK, "big", 0.5)
        Text(surface, f"Night {self.run.night}: {self.run.NightInfo().title}", 129, 30, FADED, align=0.5)
        y = 50
        for i, row in enumerate(self.rows[:self.shown]):
            if row is None:
                pygame.draw.line(surface, PAPER_DARK, (18, y + 3), (240, y + 3))
                y += 9
                continue
            label, value, color = row
            big = "big" if label == "IN THE TILL" else "small"
            Text(surface, label, 18, y, color, big)
            Text(surface, value, 240, y, color, big, 1)
            left, right = 18 + TextWidth(label, big) + 6, 240 - TextWidth(value, big) - 6
            for x in range(left, right, 5):
                surface.set_at((x, y + 6), PAPER_DARK)
            y += 18
        if self.shown > len(self.rows):
            text, color = ("RENT UNPAID", RED) if self.failed else ("RENT LATE", RED) if self.late else ("RENT PAID", GREEN)
            stamp = TextSurface(text, color, "big", 2)
            holder = pygame.Surface((stamp.get_width() + 12, stamp.get_height() + 10), pygame.SRCALPHA)
            pygame.draw.rect(holder, color, holder.get_rect(), 2)
            holder.blit(stamp, (6, 7))
            surface.blit(holder, (129 - holder.get_width() // 2, 262))
            if self.late:
                Text(surface, f"He empties the till, leaves ${LATE_RENT_FLOAT} and", 129, 236, RED_DARK, align=0.5)
                Text(surface, "pockets a candle. He won't be so kind again.", 129, 247, RED_DARK, align=0.5)
            x = KeyCap(surface, "ENTER", 96, 308)
            Text(surface, "Continue", x + 6, 311)
