"""Turns key presses into metal type: picking a word, setting its letters, dropping sorts and casting new ones."""
import pygame

from engine.ecs import EntitySystem
from game.components.guest import WAITING, ARRIVING
from game.core.gfx import *
from game.core.keys import Keys, LETTER_KEYS
from game.core.save import Save
from game.core.sound import Play
from game.data.shop import TAB_LIMIT


class Job:
    """The word in the composing stick."""
    def __init__(self, guest, word):
        self.guest = guest          # GuestComponent
        self.word = word
        self.sources = []           # Where each set letter came from: sort, blank or free
        self.typos = 0
        self.droppedAt = -1         # Only the first wrong key at each position drops a sort

    def Next(self):
        return self.word[len(self.sources)]


CASTER_IDLE, CASTER_CHOOSE, CASTER_BUSY = 0, 1, 2


class TypingSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.scene = None
        self.job = None
        self.caster = CASTER_IDLE
        self.castLetter = None
        self.castTime = 0
        self.wanted = None          # A letter the player tried to set but had none of
        self.message = ""
        self.messageColor = PAPER
        self.messageTime = 0
        self.jolt = 0               # Shakes the stick after a wrong key
        self._lastLetterAt = None
        self._choosing = 0          # Seconds spent choosing the next word

    def OnEnable(self, currentScene):
        self.scene = currentScene

    @property
    def run(self):
        return self.scene.run

    def Say(self, text, color=PAPER, seconds=2.6):
        self.message, self.messageColor, self.messageTime = text, color, seconds

    def Update(self, currentScene):
        if currentScene.paused:
            self._lastLetterAt = None
            return
        dt = self.game.deltaTime
        self.messageTime -= dt
        self.jolt = max(0, self.jolt - dt * 5)
        if self.caster == CASTER_BUSY:
            self.castTime -= dt
            if self.castTime <= 0:
                self._FinishCast()
        if not currentScene.open:
            return
        if self.job or self.caster != CASTER_IDLE or not any(g and g.state == WAITING for g in currentScene.seats):
            self._choosing = 0
        else:
            self._choosing += dt
        for key in Keys.down:
            if key in LETTER_KEYS:
                self._Letter(LETTER_KEYS[key])
            elif key == pygame.K_TAB:
                self._Tab()
            elif key == pygame.K_BACKSPACE:
                if self.caster == CASTER_CHOOSE:
                    self.caster = CASTER_IDLE
                elif self.job:
                    self.Cancel()
                    Play("print")

    # -------- Letters

    def _Letter(self, letter):
        if self.caster == CASTER_CHOOSE:
            self._Cast(letter)
        elif self.job:
            self._SetLetter(letter)
        else:
            self._PickWord(letter)

    def _PickWord(self, letter):
        for guest in self.scene.seats:
            if guest and guest.state in (WAITING, ARRIVING):
                for word in guest.words:
                    if word[0] == letter:
                        if not self._InCase(letter):
                            return
                        if 0.5 < self._choosing < 25 and guest.guest.kind != "nell":
                            Save.Set("secondsToRead", Save.Get("secondsToRead") * 0.85 + self._choosing * 0.15)
                        self.job = Job(guest, word)
                        self._lastLetterAt = None
                        self._Place()
                        return
        Play("empty", 0.4)      # Not the start of any word. No harm done.

    def _SetLetter(self, letter):
        job = self.job
        if letter == job.Next():
            if self._InCase(letter):
                self._LearnSpeed()
                self._Place()
            return
        # A wrong key
        run = self.run
        job.typos += 1
        run.typos += 1
        run.typosTonight += 1
        run.streak = 0
        run.version += 1
        self.jolt = 1
        self._lastLetterAt = None
        Play("typo")
        self.scene.effects.Shake(2)
        if job.droppedAt != len(job.sources) and run.stock[letter] > 0:
            job.droppedAt = len(job.sources)
            self.scene.DropSort(letter, fetched=run.Has("cat"))

    def _InCase(self, letter):
        run = self.run
        if run.stock[letter] > 0 or run.blanks > 0:
            return True
        self.wanted = letter
        self._lastLetterAt = None   # Waiting for the caster is not slow typing
        Play("empty")
        self.jolt = 0.6
        if self.caster == CASTER_BUSY and self.castLetter == letter:
            self.Say(f"{letter} is still in the caster...", GOLD)
        else:
            self.Say(f"OUT OF {letter}!  TAB casts {run.RushAmount()} more for ${run.RushPrice(letter)}", (255, 150, 120), 4)
        return False

    def _Place(self):
        """Moves the next letter of the word from the case to the stick."""
        job, run = self.job, self.run
        letter = job.Next()
        source = run.Take(letter)
        self.wanted = None
        self._AddToStick(letter, source)
        run.letters += 1
        run.lettersTonight += 1
        Play("clack")
        i = len(job.sources) - 1
        if run.Has("pairs") and i + 1 < len(job.word) and job.word[i + 1] == letter and (i == 0 or job.word[i - 1] != letter):
            self._AddToStick(letter, "free")
        if len(job.sources) == len(job.word):
            self.job = None
            self.messageTime = 0
            self.scene.FinishWord(job)

    def _AddToStick(self, letter, source):
        job = self.job
        self.scene.FlyToStick(letter, len(job.sources), len(job.word), source)
        job.sources.append(source)

    def _LearnSpeed(self):
        now = self.game.frameStartTime
        if self._lastLetterAt is not None:
            taken = max(0.05, now - self._lastLetterAt)
            if taken < 4:       # Longer than that and they were doing something else
                Save.Set("secondsPerLetter", Save.Get("secondsPerLetter") * 0.94 + taken * 0.06)
        self._lastLetterAt = now

    def Cancel(self):
        """Puts a half-set word back in the case."""
        job, self.job = self.job, None
        for letter, source in zip(job.word, job.sources):
            self.run.Give(letter, source)
        self.wanted = None
        self.messageTime = 0
        self.scene.ReturnFromStick(job)

    # -------- The rush caster

    def _Tab(self):
        if self.caster == CASTER_BUSY:
            self.Say(f"The caster is busy with {self.castLetter}.", GOLD, 1.5)
        elif self.caster == CASTER_CHOOSE:
            self.caster = CASTER_IDLE
        elif self.wanted:
            self._Cast(self.wanted)
        else:
            self.caster = CASTER_CHOOSE
            Play("click")

    def _Cast(self, letter):
        run = self.run
        price = run.RushPrice(letter)
        self.caster = CASTER_IDLE
        # Somebody whose guests never leave could get stuck, so their tab has no end.
        if run.money - price < TAB_LIMIT and self.scene.patienceScale is not None:
            Play("denied")
            self.Say("Your tab is full. No more casting tonight.", (255, 150, 120))
            return
        run.money -= price
        run.spentRush += price
        run.version += 1
        self.caster = CASTER_BUSY
        self.castLetter = letter
        self.castTime = 0.5 if run.Has("caster") else 1.1
        self.messageTime = 0
        Play("cast")
        self.scene.CastEffect(letter, price)

    def _FinishCast(self):
        run = self.run
        amount = run.RushAmount()
        run.stock[self.castLetter] += amount
        run.version += 1
        self.caster = CASTER_IDLE
        self.scene.CastDone(self.castLetter, amount)
        if self.wanted == self.castLetter:
            self.wanted = None
            self.Say(f"{amount} fresh sorts of {self.castLetter}!", GOLD, 1.5)
