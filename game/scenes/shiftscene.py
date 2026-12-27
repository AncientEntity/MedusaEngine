"""The night shift, where guests come in and words are set."""
import random

from game.components.guest import *
from game.core.caseview import CaseCells
from game.core.ghostart import Icon, Frame
from game.core.run import Run
from game.core.save import Save, PATIENCE
from game.core.sound import Play
from game.core.topbar import DrawTopBar
from game.data.guests import GUESTS, NELL_LINE
from game.data.shop import *
from game.scenes.basescene import *
from game.systems.guestsystem import GuestSystem
from game.systems.typingsystem import TypingSystem, CASTER_BUSY, CASTER_CHOOSE

SEAT_W = 200
CARD_Y, CARD_H = 113, 103
STICK = (132, 220, 376, 32)
CASE = (132, 255, 376, 102)
CELL_W, CELL_H = 37, 33
LEFT_PANEL = (6, 222, 120, 134)
RIGHT_PANEL = (514, 222, 120, 134)
HELLBOX = (100, 336)
HINT_RED = (255, 150, 120)


class ShiftScene(BaseScene):
    music = "music_shift"
    background = "bg_shop"
    canPause = True

    def GameSystems(self):
        self.typing = TypingSystem()
        self.guestSystem = GuestSystem()
        return [self.typing, self.guestSystem]

    def Build(self):
        self.run = Run.current
        self.run.ResetNight()
        self.run.streak = 0
        self.patienceScale = PATIENCE[Save.Get("patience")]
        self.queue = [GUESTS[i] for i in self.run.guests]
        self.seats = [None] * (3 if self.run.Has("stool") else 2)
        self.open = False
        self.over = False
        self.intro = 0
        self.catAwake = 0

        run = self.run
        self.AddPanel("Top Bar", (0, 0, W, 20), lambda s: DrawTopBar(s, run, self.QueueText()),
                      lambda: (run.version, run.money, run.candles, self.QueueText()), 40)
        for seat in range(len(self.seats)):
            x = self.SeatX(seat)
            self.AddPanel(f"Bubble {seat}", (x, 22, SEAT_W, 88), lambda s, seat=seat: self.DrawBubble(s, seat),
                          lambda seat=seat: self.BubbleKey(seat), 15)
            self.AddPanel(f"Card {seat}", (x, CARD_Y - 4, SEAT_W + 2, CARD_H + 4), lambda s, seat=seat: self.DrawCard(s, seat),
                          lambda seat=seat: self.CardKey(seat), 30)
        self.AddPanel("Stick", STICK, self.DrawStick, self.StickKey, 32)
        self.AddPanel("Case", CASE, self.DrawCase, lambda: (run.version, Save.Get("layout"), self.NextLetter(), self.typing.wanted), 32)
        self.AddPanel("Caster", LEFT_PANEL, self.DrawCaster,
                      lambda: (run.version, self.typing.caster, self.typing.wanted, int(self.typing.castTime * 12)), 32)
        self.AddPanel("Streak", RIGHT_PANEL, self.DrawStreak, lambda: (run.version, run.streak, run.trueTotal, self.CatFrame()), 32)
        self.banner = self.AddPanel("Banner", (0, 118, W, 84), self.DrawBanner, order=100)

    def Ready(self):
        Play("bell")

    def SeatX(self, seat):
        if len(self.seats) == 2:
            return (102, 338)[seat]
        return (10, 220, 430)[seat]

    def Update(self):
        super().Update()
        if self.paused:
            return
        dt = self.game.deltaTime
        self.catAwake = max(0, self.catAwake - dt)
        if self.intro is not None:
            self.intro += dt
            if self.intro > 2.6:
                self.open = True
                self.intro = None
                self.banner.enabled = False

    # -------- What typing does to the world

    def Cells(self):
        return CaseCells(CASE[0], CASE[1], CELL_W, CELL_H, CASE[2])

    def NextLetter(self):
        return self.typing.job.Next() if self.typing.job else None

    def StickSlot(self, index, length):
        return STICK[0] + (STICK[2] - length * 18) // 2 + index * 18, STICK[1] + 6

    def SortSurface(self, letter, source="sort"):
        surface = pygame.Surface((17, 20), pygame.SRCALPHA)
        colors = {"blank": (WOOD_HI, WOOD_LIGHT), "free": (GOLD, (158, 104, 44))}.get(source, (LEAD_LIGHT, LEAD))
        Sort(surface, letter, 0, 0, face=colors[0], body=colors[1])
        return surface

    def FlyToStick(self, letter, index, length, source):
        cell = self.Cells()[letter]
        x, y = self.StickSlot(index, length)
        start = (LEFT_PANEL[0] + 60, LEFT_PANEL[1] + 70) if source == "blank" else (cell[0] + 14, cell[1] + 14)
        self.effects.Fly(self.SortSurface(letter, source), start, (x + 9, y + 10), 0.13, 10)

    def ReturnFromStick(self, job):
        cells = self.Cells()
        for i, letter in enumerate(job.word[:len(job.sources)]):
            x, y = self.StickSlot(i, len(job.word))
            self.effects.Fly(self.SortSurface(letter), (x + 9, y + 10), (cells[letter][0] + 14, cells[letter][1] + 14), 0.2, 8, i * 0.02)

    def DropSort(self, letter, fetched):
        """A slip of the finger. The cat brings it back, otherwise it is only worth its metal."""
        run = self.run
        cell = self.Cells()[letter]
        start = (cell[0] + 18, cell[1] + 16)
        if fetched:
            self.catAwake = 1.2
            if random.random() < 0.3:
                Play("meow")
            cat = (590, 340)
            self.effects.Fly(self.SortSurface(letter), start, cat, 0.3, 26,
                             onDone=lambda: self.effects.Fly(self.SortSurface(letter), cat, start, 0.3, 26))
            return
        run.stock[letter] -= 1
        run.hellbox += 1
        self.effects.Fly(self.SortSurface(letter), start, HELLBOX, 0.35, 30)
        self.effects.Float(f"-{letter}", start[0], start[1] - 12, HINT_RED, "big", duration=0.8)

    def KnockSort(self, guest):
        run = self.run
        letters = [c for c in LETTERS if run.stock[c] > 0]
        Play("knock")
        self.effects.Shake(4)
        x = self.SeatX(guest.seat)
        self.effects.Float("KNOCK!", x + 30, 50, (206, 170, 240), "big", duration=0.7)
        if not letters:
            return
        letter = random.choices(letters, [run.stock[c] for c in letters])[0]
        run.stock[letter] -= 1
        run.hellbox += 1
        run.version += 1
        cell = self.Cells()[letter]
        self.effects.Fly(self.SortSurface(letter), (cell[0] + 18, cell[1] + 16), HELLBOX, 0.6, 60)
        self.effects.Burst(cell[0] + 18, cell[1] + 16, LEAD_LIGHT, 6)

    def CastEffect(self, letter, price):
        self.effects.Float(f"-${price}", LEFT_PANEL[0] + 60, LEFT_PANEL[1] + 20, HINT_RED, "big", duration=1)
        for i in range(3):
            self.effects.Burst(LEFT_PANEL[0] + 20, LEFT_PANEL[1] + 14, GOLD, 5, 50, -20, 0.6)

    def CastDone(self, letter, amount):
        cell = self.Cells()[letter]
        for i in range(amount):
            self.effects.Fly(self.SortSurface(letter), (LEFT_PANEL[0] + 24, LEFT_PANEL[1] + 20), (cell[0] + 18, cell[1] + 16), 0.35, 30, i * 0.07)

    def LoseCandle(self, why):
        run = self.run
        if self.over:
            return
        run.candles -= 1
        run.version += 1
        Play("candleout")
        self.effects.Shake(6)
        x = W - 76 + max(0, run.candles) * 16
        self.effects.Burst(x, 10, LEAD_LIGHT, 16, 40, -30, 1)
        self.typing.Say(why + " One candle goes out.", HINT_RED, 3)
        if run.candles <= 0:
            self.over = True
            self.open = False
            run.outcome = "dark"
            from game.scenes.endingscene import EndingScene
            self.GoTo(EndingScene)

    def FinishWord(self, job):
        """The word is complete: print it and let the guest go."""
        run, guest = self.run, job.guest
        isNell = guest.guest.kind == "nell"
        isTrue = job.word == guest.guest.true
        clean = job.typos == 0
        x = self.SeatX(guest.seat)

        Play("stamp")
        self.effects.Shake(3 if not isTrue else 5)
        printed = TextSurface(job.word, RED, "big", 2, outline=PAPER)
        slotX = STICK[0] + STICK[2] // 2
        self.effects.Fly(printed, (slotX, STICK[1] + 10), (x + 26, 80), 0.55, 40)
        self.effects.Burst(slotX, STICK[1] + 16, RED, 18, 90, 120, 0.6, 30)

        base = run.WordPrice(job.word, guest.guest.kind)
        if isTrue or isNell:
            base *= 2
        streak = round(base * run.StreakBonus())
        tip = round(base * 0.25 * guest.Fraction()) if guest.patience is not None else round(base * 0.1)
        if clean:
            run.streak += 1
            run.bestStreak = max(run.bestStreak, run.streak)
        total = base + streak + tip
        run.money += total
        run.earned += base + streak
        run.tips += tip
        run.version += 1
        self.effects.Float(f"+${total}", x + 100, 108, GOLD, "big", 0.25, 1.5)
        Play("coin", 0.8)

        if isNell:
            guest.lineIndex += 1
            Play("near")
            if guest.lineIndex < len(NELL_LINE):
                guest.words = [NELL_LINE[guest.lineIndex]]
                return
        else:
            run.served += 1
            run.servedTonight += 1
        guest.state = SERVED
        guest.mood = "happy"
        guest.time = 0
        Play("ascend")
        if isTrue:
            run.trueTonight += 1
            run.trueTotal += 1
            self.effects.Float("TRUE WORD", x + 100, 134, WHITE, "big", 0.35, 1.6)
            Play("true")
            self.effects.Burst(x + 26, 74, GOLD, 26, 90, 40, 1)
            if run.trueTotal % TRUE_WORDS_PER_CANDLE == 0 and run.candles < MAX_CANDLES:
                run.candles += 1
                Play("candlelit")
                self.effects.Burst(W - 76 + (run.candles - 1) * 16, 10, GOLD, 24, 60, 30, 1)
                self.typing.Say("Four true words: a candle relights itself.", GOLD, 3)
        elif not isNell:
            self.effects.Float("It will do.", x + 100, 134, PAPER, "small", 0.35, 1.6)

    def CloseShop(self):
        if self.over:
            return
        self.over = True
        self.open = False
        from game.scenes.ledgerscene import LedgerScene
        self.GoTo(LedgerScene)

    # -------- Drawing

    def QueueText(self):
        waiting = len(self.queue)
        if self.run.HasNell() and not self.guestSystem.nellCame:
            return f"{waiting} outside, and Nell"
        return f"{waiting} waiting outside" if waiting else "Nobody waiting outside"

    def BubbleKey(self, seat):
        guest = self.seats[seat]
        return guest and (guest.guest.id, guest.state, guest.state == ARRIVING and guest.time > 0.35, guest.lineIndex)

    def DrawBubble(self, surface, seat):
        guest = self.seats[seat]
        if not guest or guest.state in (SERVED, LEAVING) or (guest.state == ARRIVING and guest.time <= 0.35):
            return
        if guest.guest.kind == "nell":
            says = ["There you are. One line for me, love, and then you'll have the shop to yourself.",
                    "Lovely and even. I taught you that.",
                    "I always liked that word.",
                    "Nearly home."][min(3, guest.lineIndex // 3)]
        else:
            says = guest.guest.says
        lines = Wrap(says, 132)
        height = len(lines) * 10 + 19
        top = max(0, (84 - height) // 2)
        Paper(surface, (54, top, 144, height), WHITE, GHOST_MID)
        pygame.draw.polygon(surface, WHITE, [(55, top + height // 2 - 4), (47, top + height // 2 + 2), (55, top + height // 2 + 4)])
        color = {"hasty": (190, 92, 40), "polter": (118, 66, 170), "noble": (150, 100, 30)}.get(guest.guest.kind, GHOST_DARK)
        Text(surface, guest.guest.name, 60, top + 5, color)
        tag = {"hasty": "in a hurry", "polter": "knocks!", "noble": "pays x2"}.get(guest.guest.kind)
        if tag:
            Text(surface, tag, 192, top + 5, color, align=1)
        for i, line in enumerate(lines):
            Text(surface, line, 60, top + 16 + i * 10, PAPER_INK)

    def CardKey(self, seat):
        guest = self.seats[seat]
        if not guest or guest.state in (SERVED, LEAVING):
            return None
        job = self.typing.job
        mine = job and job.guest is guest
        return (guest.guest.id, guest.lineIndex, int(guest.Fraction() * 188), self.run.version, bool(job), mine and len(job.sources),
                guest.Fraction() < 0.3 and int(guest.time * 5) % 2)

    def DrawCard(self, surface, seat):
        guest = self.seats[seat]
        if not guest or guest.state in (SERVED, LEAVING):
            return
        job = self.typing.job
        mine = bool(job and job.guest is guest)
        top = 0 if mine else 4
        if mine:
            pygame.draw.rect(surface, GOLD, (0, top, SEAT_W, CARD_H))
        Paper(surface, (1, top + 1, SEAT_W - 2, CARD_H - 2))
        # Patience, as a burning fuse
        fraction = guest.Fraction()
        pygame.draw.rect(surface, PAPER_DARK, (6, top + 5, 188, 4))
        if guest.patience is not None:
            color = GREEN if fraction > 0.55 else (214, 150, 50) if fraction > 0.3 else RED
            if fraction < 0.3 and int(guest.time * 5) % 2:
                color = RED_DARK
            pygame.draw.rect(surface, color, (6, top + 5, max(1, int(188 * fraction)), 4))
        if guest.guest.kind == "nell":
            self.DrawNellCard(surface, guest, top)
            return

        before, after = guest.guest.line.split("____")
        blank = "______"
        if mine:
            blank = job.word[:len(job.sources)] + "_" * (len(job.word) - len(job.sources))
        lines = Wrap(before + blank + after, 186)
        y = top + (14 if len(lines) > 1 else 19)
        for line in lines:
            Text(surface, line, SEAT_W // 2, y, PAPER_INK, align=0.5)
            y += 10
        for i, word in enumerate(guest.words):
            self.DrawWord(surface, guest, word, top + 37 + i * 21, job, mine)

    def DrawWord(self, surface, guest, word, y, job, mine):
        active = mine and job.word == word
        dim = bool(job) and not active
        pygame.draw.rect(surface, WHITE if active else (PAPER if dim else (249, 238, 210)), (6, y, 188, 19))
        pygame.draw.rect(surface, RED if active else PAPER_DARK, (6, y, 188, 19), 1)
        typed = len(job.sources) if active else 0
        missing = self.run.Missing(word[typed:])
        if self.run.blanks:
            missing = set(sorted(missing)[self.run.blanks:])
        x = 12
        for i, char in enumerate(word):
            width = TextWidth(char, "big")
            if i < typed:
                Text(surface, char, x, y + 5, RED, "big")
            elif guest.smudges.get(word) == i:
                pygame.draw.ellipse(surface, INK, (x - 1, y + 4, width + 1, 11))
                pygame.draw.rect(surface, INK, (x + 2, y + 3, 3, 14))
            else:
                isMissing = i - typed in missing
                color = (212, 150, 128) if isMissing else (FADED if dim else PAPER_INK)
                Text(surface, char, x, y + 5, color, "big")
                if isMissing:
                    pygame.draw.line(surface, RED, (x, y + 16), (x + width - 1, y + 16))
                if i == 0 and not job:      # The key that picks this word
                    pygame.draw.line(surface, GREEN if not isMissing else RED, (x, y + 16), (x + width - 1, y + 16))
                    pygame.draw.line(surface, GREEN if not isMissing else RED, (x, y + 17), (x + width - 1, y + 17))
            if active and i == typed:
                pygame.draw.line(surface, GOLD, (x, y + 16), (x + width - 1, y + 16))
                pygame.draw.line(surface, GOLD, (x, y + 17), (x + width - 1, y + 17))
            x += width + 1
        price = str(self.run.WordPrice(word, guest.guest.kind))
        right = Text(surface, price, 180, y + 6, FADED if dim else PAPER_INK, align=1)
        Coin(surface, 183, y + 6)

    def DrawNellCard(self, surface, guest, top):
        job = self.typing.job
        typed = len(job.sources) if job else 0
        rows, row, width = [], [], 0
        for i, word in enumerate(NELL_LINE):
            w = TextWidth(word) + 6
            if width + w > 188:
                rows.append((row, width))
                row, width = [], 0
            row.append((i, word))
            width += w
        rows.append((row, width))
        y = top + 15
        for row, width in rows:
            x = SEAT_W // 2 - width // 2 + 3
            for i, word in row:
                Text(surface, word, x, y, RED if i < guest.lineIndex else PAPER_INK if i == guest.lineIndex else FADED)
                if i == guest.lineIndex:
                    pygame.draw.line(surface, GOLD, (x, y + 9), (x + TextWidth(word) - 1, y + 9))
                x += TextWidth(word) + 6
            y += 12
        self.DrawWord(surface, guest, guest.words[0], top + 58, job, bool(job))
        rest = self.run.Missing("".join(guest.words[0][typed:]) + "".join(NELL_LINE[guest.lineIndex + 1:]))
        letters = "".join(guest.words[0][typed:]) + "".join(NELL_LINE[guest.lineIndex + 1:])
        short = "".join(sorted({letters[i] for i in rest}))
        Text(surface, f"Still short of: {short}" if short else "Every letter is in the case.", SEAT_W // 2, top + 85,
             RED if short else GREEN, align=0.5)

    def Hint(self):
        typing, run = self.typing, self.run
        if typing.messageTime > 0:
            return typing.message, typing.messageColor
        if typing.caster == CASTER_CHOOSE:
            return f"CASTER: press the letter you need. TAB to cancel.", GOLD
        if typing.job or not self.open:
            return "", PAPER
        if not any(self.seats):
            return ("The bell over the door will ring..." if self.queue else "That was the last of them."), GHOST_MID
        if run.night == 1:
            return {0: "Read the story, then type the word that fits.", 1: "Each letter leaves your case. BACKSPACE puts a word back.",
                    2: "The true word pays double. The others still pay.", 3: "Short of a letter? Press TAB, then the letter."
                    }.get(run.servedTonight, "Its first letter picks a word."), PAPER
        return "Its first letter picks a word.", GHOST_MID

    def StickKey(self):
        job = self.typing.job
        return self.Hint(), job and (job.word, len(job.sources)), int(self.typing.jolt * 10), \
            job and int(self.game.frameStartTime * 3) % 2

    def DrawStick(self, surface):
        jolt = int(self.typing.jolt * 10) % 3 - 1 if self.typing.jolt > 0.05 else 0
        pygame.draw.rect(surface, INK, (0, 0, STICK[2], 31))
        pygame.draw.rect(surface, LEAD_DARK, (1, 1, STICK[2] - 2, 29))
        pygame.draw.rect(surface, (44, 44, 62), (4, 3, STICK[2] - 8, 25))
        pygame.draw.rect(surface, GOLD, (4, 28, STICK[2] - 8, 1))
        job = self.typing.job
        text, color = self.Hint()
        if text:
            Text(surface, text, STICK[2] // 2 + jolt, 12, color, align=0.5)
            return
        if not job:
            return
        x0, y0 = self.StickSlot(0, len(job.word))
        x0, y0 = x0 - STICK[0] + jolt, y0 - STICK[1]
        for i, char in enumerate(job.word):
            x = x0 + i * 18
            if i < len(job.sources):
                surface.blit(self.SortSurface(char, job.sources[i]), (x, y0))
            else:
                blink = i == len(job.sources) and int(self.game.frameStartTime * 3) % 2
                pygame.draw.rect(surface, GOLD if blink else LEAD, (x, y0, 17, 20), 1)
                if i == len(job.sources) and job.guest.smudges.get(job.word) != i:
                    Text(surface, char, x + 8, y0 + 5, LEAD_LIGHT, "big", 0.5)

    def DrawCase(self, surface):
        run = self.run
        WoodPanel(surface, (0, 0, CASE[2], CASE[3]), WOOD_DARK)
        nextLetter = self.NextLetter()
        job = self.typing.job
        if job and job.guest.smudges.get(job.word) == len(job.sources):
            nextLetter = None       # No giving away what is under the blot
        for letter, (cx, cy) in self.Cells().items():
            x, y = cx - CASE[0] + 1, cy - CASE[1] + 2
            count = run.stock[letter]
            wanted = letter == self.typing.wanted
            pygame.draw.rect(surface, INK, (x, y, CELL_W - 2, CELL_H - 2))
            pygame.draw.rect(surface, (120, 52, 56) if wanted else (36, 24, 36), (x + 1, y + 1, CELL_W - 4, CELL_H - 4))
            if count:
                for back in range(min(3, count) - 1, 0, -1):    # A little pile of them
                    pygame.draw.rect(surface, INK, (x + 3 + back * 2, y + 7 - back * 2, 17, 20), 1)
                    pygame.draw.rect(surface, LEAD, (x + 4 + back * 2, y + 8 - back * 2, 15, 18))
                Sort(surface, letter, x + 3, y + 7)
            else:
                Text(surface, letter, x + 11, y + 13, (112, 74, 84), "big", 0.5)
            color = RED if count == 0 else (244, 170, 90) if count < 3 else PAPER
            Text(surface, str(count), x + CELL_W - 5, y + 21, color if count else (255, 120, 100), align=1)
            if letter == nextLetter:
                pygame.draw.rect(surface, GOLD, (x, y, CELL_W - 2, CELL_H - 2), 2)

    def DrawCaster(self, surface):
        typing, run = self.typing, self.run
        WoodPanel(surface, (0, 0, LEFT_PANEL[2], LEFT_PANEL[3]), WOOD_DARK)
        busy, choose = typing.caster == CASTER_BUSY, typing.caster == CASTER_CHOOSE
        if choose:
            pygame.draw.rect(surface, GOLD, (3, 3, 114, 52), 1)
        surface.blit(Icon("caster"), (8, 7))
        Text(surface, "Rush caster", 34, 8, GOLD)
        if busy:
            total = 0.5 if run.Has("caster") else 1.1
            Text(surface, f"Casting {typing.castLetter}...", 34, 19, PAPER)
            pygame.draw.rect(surface, INK, (8, 38, 104, 6))
            pygame.draw.rect(surface, (255, 150, 60), (9, 39, int(102 * (1 - typing.castTime / total)), 4))
        else:
            x = KeyCap(surface, "TAB", 34, 19)
            Text(surface, "+ letter", x + 4, 22, PAPER)
            Text(surface, f"{run.RushAmount()} sorts, {'normal' if run.Has('caster') else 'double'} price", 8, 40, PAPER_DARK)
        pygame.draw.line(surface, WOOD, (6, 58), (114, 58))
        if run.Has("blanks"):
            surface.blit(Icon("blanks"), (8, 62))
            Text(surface, f"Blank sorts: {run.blanks}", 34, 69, PAPER if run.blanks else FADED)
        else:
            x = KeyCap(surface, "BACKSPACE", 8, 64)
            Text(surface, "undo", x + 5, 67, PAPER_DARK)
        # The hell box, where broken type goes
        pygame.draw.rect(surface, INK, (72, 104, 42, 24))
        pygame.draw.rect(surface, WOOD_LIGHT, (73, 107, 40, 20))
        pygame.draw.rect(surface, WOOD, (74, 108, 38, 18))
        rng = random.Random(3)
        for i in range(min(run.hellbox, 14)):
            pygame.draw.rect(surface, rng.choice([LEAD, LEAD_LIGHT, LEAD_DARK]), (75 + rng.randrange(30), 105 - i // 4 * 2 - rng.randrange(3), 7, 5))
        Text(surface, "Hell box", 8, 104, PAPER_DARK)
        Text(surface, f"{run.hellbox} dropped", 8, 116, HINT_RED if run.hellbox else FADED)

    def CatFrame(self):
        if not self.run.Has("cat"):
            return None
        return 4 if self.catAwake > 0 else int(self.game.frameStartTime * 1.5) % 4

    def DrawStreak(self, surface):
        run = self.run
        WoodPanel(surface, (0, 0, RIGHT_PANEL[2], RIGHT_PANEL[3]), WOOD_DARK)
        Text(surface, "Clean words", 8, 8, GOLD)
        Text(surface, f"+{round(run.StreakBonus() * 100)}%", 112, 8, PAPER if run.streak else FADED, align=1)
        for i in range(STREAK_MAX):
            pygame.draw.rect(surface, INK, (8 + i * 21, 20, 19, 9))
            pygame.draw.rect(surface, RED if i < run.streak else (36, 24, 36), (9 + i * 21, 21, 17, 7))
        Text(surface, "True words", 8, 38, GOLD)
        for i in range(TRUE_WORDS_PER_CANDLE):
            pygame.draw.rect(surface, INK, (8 + i * 21, 50, 19, 9))
            pygame.draw.rect(surface, GOLD if i < run.trueTotal % TRUE_WORDS_PER_CANDLE else (36, 24, 36), (9 + i * 21, 51, 17, 7))
        surface.blit(Icon("candle"), (93, 42))
        rent = run.NightInfo().rent
        Text(surface, f"Rent tonight ${rent}", 8, 72, PAPER if run.money >= rent else HINT_RED)
        frame = self.CatFrame()
        if frame is None:
            Text(surface, "ESC to pause", 60, 114, FADED, align=0.5)
        else:
            surface.blit(Frame("cat", frame, 44), (68, 100))
            Text(surface, "Serif", 34, 116, FADED)

    def DrawBanner(self, surface):
        info = self.run.NightInfo()
        pygame.draw.rect(surface, INK, (0, 0, W, 84))
        pygame.draw.rect(surface, RED, (0, 3, W, 78))
        pygame.draw.rect(surface, RED_DARK, (0, 77, W, 4))
        title = TextSurface(info.title.upper(), WHITE, "big", 2, outline=RED_DARK)
        Text(surface, f"NIGHT {self.run.night}", W // 2, 11, GOLD, align=0.5)
        surface.blit(title, (W // 2 - title.get_width() // 2, 23))
        Text(surface, info.blurb, W // 2, 59, WHITE, align=0.5)
