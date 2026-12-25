"""The rules of a night: tickets, the clock, lives, winning and losing."""
import random

from engine.ecs import EntitySystem, Scene
from game import sound
from game.components.actors import DogComponent
from game.constants import AMBER, LIME, MINT, RED, TileCentre
from game.content.levels import ENDLESS_DOGS, ENDLESS_MENU
from game.content.recipes import DISHES, Contains, DishFor
from game.savedata import save

LAST_CALL = 30          # Seconds left when the clock starts to hurry you
ENDLESS_BONUS = 38      # Seconds each dish buys in the all-nighter
ENDLESS_BONUS_MIN = 22


class Ticket:
    def __init__(self, dish):
        self.dish = dish
        self.age = 0.0
        self.servedTimer = None     # Counts down once served, while it flies off


class NightSystem(EntitySystem):
    def __init__(self, level):
        super().__init__([])
        self.level = level
        self.queue = list(level.orders)
        self.tickets = []
        self.clock = float(level.clock)
        self.elapsed = 0.0
        self.lives = level.lives
        self.served = 0
        self.score = 0
        self.caught = 0
        self.seen = 0
        self.chases = 0
        self.naps = 0
        self.isOver = False
        self.result = None          # Filled in when the night ends
        self.nextTicket = 0.4
        self.lifeFlash = 0.0
        self.clockFlash = 0.0

    # ---- Tickets ----

    def OpenTickets(self):
        return [ticket for ticket in self.tickets if ticket.servedTimer is None]

    def IsWanted(self, dish):
        return any(ticket.dish == dish for ticket in self.OpenTickets())

    def NeedsMore(self, contents):
        """True if nobody ordered this pan as it is, but somebody ordered what it's on the way to becoming."""
        dish = DishFor(contents)
        if dish is None or self.IsWanted(dish):
            return False
        return any(Contains(DISHES[ticket.dish].ingredients, contents) for ticket in self.OpenTickets())

    def NextOrder(self):
        if not self.level.endless:
            return self.queue.pop(0) if self.queue else None
        menu = [dishes for served, dishes in ENDLESS_MENU if self.served >= served][-1]
        onRail = [ticket.dish for ticket in self.OpenTickets()]
        fresh = [dish for dish in menu if dish not in onRail]
        return random.choice(fresh or menu)

    def Remaining(self):
        return len(self.queue) + len(self.OpenTickets())

    def Serve(self, cat, station):
        dish = cat.item.name
        ticket = next(ticket for ticket in self.OpenTickets() if ticket.dish == dish)
        ticket.servedTimer = 0.7
        cat.item = None
        cat.squash = 1.0
        self.served += 1
        points = DISHES[dish].points
        self.score += points
        position = TileCentre(*station.tile)
        scene = self.scene
        scene.fx.Say(cat.parentEntity.position, f"+{points}", LIME)
        scene.fx.Burst(position, 18, AMBER, 70)
        scene.fx.Burst(position, 10, MINT, 50)
        scene.fx.Ring(position, 30, AMBER)
        scene.fx.Shake(1.5)
        scene.HitStop(0.07)
        scene.servedFlash = 1.0
        sound.Play("serve", 0.9)
        if self.level.endless:
            bonus = max(ENDLESS_BONUS_MIN, ENDLESS_BONUS - self.served) + (8 if points >= 220 else 0)
            self.clock = min(self.clock + bonus, 180)
            self.clockFlash = 1.0
            scene.fx.Say((position[0] + 34, position[1] + 24), f"+{bonus}s", AMBER)
            if self.served in [served for served, _ in ENDLESS_DOGS[1:]]:
                scene.Announce("Another dog clocks in...")
                sound.Play("bark_low", 0.5)
        elif self.Remaining() == 0:
            self.Win()

    # ---- Ending ----

    def Win(self):
        paws = 1 + (self.caught == 0) + (self.elapsed <= self.level.par)
        bonus = int(self.clock) * 2 + self.lives * 50 + (150 if self.chases == 0 else 0)
        self.score += bonus
        self.End(True, "served", paws)

    def Lose(self, reason):
        self.End(False, reason, 0)

    def End(self, isWin, reason, paws):
        if self.isOver:
            return
        self.isOver = True
        self.result = {"win": isWin, "reason": reason, "paws": paws, "score": self.score, "time": self.elapsed,
                       "best": False}
        if self.level.endless:
            self.result["best"] = save.RecordEndless(self.score, self.served)
        elif isWin:
            self.result["best"] = self.scene.RecordWin(paws, self.elapsed, self.score)
        sound.Loop("sizzle", 0)
        sound.Duck(3.5)
        sound.Play("win" if isWin else "lose", 0.9)
        self.scene.NightOver()

    def LoseLife(self):
        self.lives -= 1
        self.caught += 1
        self.lifeFlash = 1.0

    # ---- Every frame ----

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene

    def Update(self, currentScene : Scene):
        delta = self.game.deltaTime
        self.lifeFlash = max(0.0, self.lifeFlash - delta)
        self.clockFlash = max(0.0, self.clockFlash - delta)
        for ticket in self.tickets[:]:
            ticket.age += delta
            if ticket.servedTimer is not None:
                ticket.servedTimer -= delta
                if ticket.servedTimer <= 0:
                    self.tickets.remove(ticket)
        if self.isOver or currentScene.isIntro:
            return

        self.nextTicket -= delta
        if self.nextTicket <= 0 and len(self.OpenTickets()) < self.level.atOnce:
            dish = self.NextOrder()
            if dish:
                self.tickets.append(Ticket(dish))
                sound.Play("ticket", 0.6)
                self.nextTicket = 0.8

        if self.level.endless:
            for dog in currentScene.waitingDogs[:]:
                needed = next(served for served, count in ENDLESS_DOGS if count > dog[0])
                if self.served >= needed:
                    currentScene.waitingDogs.remove(dog)
                    currentScene.SpawnDog(*dog[1:])

        before = self.clock
        self.elapsed += delta
        self.clock -= delta
        if self.clock <= LAST_CALL and int(before) != int(self.clock):
            sound.Play("tick", 0.35 + (0.3 if self.clock < 10 else 0))
            if int(before) == LAST_CALL:
                currentScene.Announce("Dawn in 30 seconds!")
        if self.clock <= 0:
            self.clock = 0
            self.Lose("dawn")
