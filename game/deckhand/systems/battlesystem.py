"""The turn: fish for your cards, throw them, then the monster answers."""
import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.cards import Card, SPECIES
from game.deckhand.constants import *
from game.deckhand.core import Clock, DrawComponent, Fx, Wipe
from game.deckhand.monsters import HAZARD_TEXT, MONSTERS
from game.deckhand.run import Run
from game.deckhand.save import Save

MONSTER_X, MONSTER_Y = 412, 68
HAND_MAX = 6


class Flight:
    """A fish in the air."""
    def __init__(self, card, start, end, duration, onEnd, height=60, spin=0, scaleTo=1):
        self.card, self.start, self.end, self.duration, self.onEnd = card, start, end, duration, onEnd
        self.height, self.spin = height, spin
        self.t = 0.0


class BattleSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.phase = "intro"        # intro, fish, throw, monster, won, lost
        self.timer = 0.0
        self.turn = 0
        self.casts = self.energy = 0
        self.maxEnergy = 3
        self.block = 0
        self.hand = []
        self.flights = []
        self.queue = []             # Thrown fish waiting to leave the hand: [delay, function]
        self.monsterQueue = []
        self.nextCasts = 0
        self.hull = 0
        self.ghostHull = 0.0
        self.monsterFlash = 0.0
        self.monsterLunge = 0.0
        self.monsterKnock = 0.0
        self.attackPose = 0.0
        self.hullFlash = 0.0
        self.banner = None          # [text, small text, time left]
        self.hint = ""
        self.hintTime = 0.0
        self.tutorial = None
        self.fallen = 0.0
        self.throwAge = 0.0
        self.idleTime = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.battle = self
        self.run = Run.current
        run = self.run
        self.monsterId = run.monsterId
        self.monster = MONSTERS[self.monsterId]
        self.hp = self.maxHp = run.MonsterHp()
        self.ghostHp = 1.0
        self.shell = 0
        self.fury = 0
        self.venom = self.weak = self.expose = 0
        self.moveIndex = 0
        self.raging = False
        self.stolen = []
        self.pending = {}           # Hazards for the coming turn
        self.sprite = SpriteRenderer(gfx.SpriteFrames(f"monsters/{self.monsterId}", 5)[0], drawOrder=ORDER_MONSTER)
        self.monsterEntity = currentScene.CreateEntity(self.monster.name, [MONSTER_X + 90, MONSTER_Y], [self.sprite])
        self.ResetTurnCounters()
        for card in run.deck:
            card.rest, card.gone, card.belly, card.temporary = 0, False, [], False
        if run.Has("foghorn"):
            self.weak = 3
        self.Say(self.monster.name, self.monster.intro, 2.2)
        self.timer = 2.0
        if run.fight == 0 and "tutorial" not in Save.data["hints"]:
            self.tutorial = "cast"

    def ResetTurnCounters(self):
        self.thrownIds = {}
        self.lastThrown = None
        self.firstCast = True
        self.firstThrow = True
        self.firstHit = True
        self.turnDamage = 0

    def Say(self, text, small="", time=1.3):
        self.banner = [text, small, time, time]

    def Hint(self, text, time=7.0):
        self.hint, self.hintTime = text, time

    # ---- the first voyage explains itself one line at a time
    TUTORIAL = {
        "cast": "HOLD the mouse to sink your hook. LET GO to reel up. Touch a fish to catch it.",
        "bait": "Got one! Bigger fish will SWALLOW what's on your hook. Go back down and feed one!",
        "fed": "GULP! Throw the big one and everything in its belly flies too, for free.",
        "throw": "Click fish to THROW them. {dmg} hurts, {block} protects. Costs {energy}. Check what the monster does next!",
        "end": "Fish you keep stay in your bucket. Thrown ones rest a turn. Press E to end your turn.",
    }

    def Tutorial(self, step):
        if self.tutorial is None:
            return
        order = list(self.TUTORIAL)
        if order.index(step) >= order.index(self.tutorial):
            self.tutorial = step
            self.Hint(self.TUTORIAL[step], 999)

    def Update(self, currentScene):
        dt = Clock.dt
        run = self.run
        self._Animate(dt)
        if dt <= 0:
            return
        run.time += dt
        self.throwAge += dt
        self.hintTime -= dt
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        for flight in self.flights[:]:
            flight.t += dt / flight.duration
            if flight.t >= 1:
                self.flights.remove(flight)
                if flight.onEnd:
                    flight.onEnd(flight)
        if self.queue:
            self.queue[0][0] -= dt
            if self.queue[0][0] <= 0:
                self.queue.pop(0)[1]()
        phase = self.phase
        if phase == "intro":
            self.timer -= dt
            if self.timer <= 0:
                self.StartTurn()
        elif phase == "fish":
            if self.casts <= 0 and currentScene.hook.state == "idle" and not self.flights:
                self.timer -= dt
                if self.timer <= 0:
                    self.StartThrowing()
        elif phase == "throw":
            # With an empty bucket there is nothing left to decide
            self.idleTime = 0 if self.hand or self.queue or self.flights else self.idleTime + dt
            if self.idleTime > .9:
                self.EndTurn()
        elif phase == "monster":
            self._MonsterTurn(dt)
        elif phase in ("won", "lost"):
            self.timer -= dt
            if self.timer <= 0 and not Wipe.busy:
                self.timer = 99
                self._Leave()

    # ---------------------------------------------------------------- turns
    def StartTurn(self):
        run, pond = self.run, self.scene.pond
        self.turn += 1
        run.turns += 1
        if self.turn == 1:
            for card in run.deck:
                pond.AddCard(card)
        else:
            pond.Wake()
        self.phase = "fish"
        self.timer = .5
        self.block = 4 if run.Has("ironhull") else 0
        self.energy = self.maxEnergy + (2 if run.Has("flask") and self.turn == 1 else 0)
        snipped = self.pending.get("snip", 0)
        self.casts = max(1, 3 + run.Has("secondrod") + self.nextCasts - snipped)
        self.nextCasts = 0
        self.ResetTurnCounters()
        pond.calm = False
        # What the monster did to the water
        pond.inkOn = "ink" in self.pending
        pond.current = 0
        if "current" in self.pending and not run.Has("goggles"):
            pond.current = random.choice((-46, 46))
        for kind in ("jelly", "hunter"):
            for _ in range(self.pending.get(kind, 0)):
                pond.AddHazard(kind)
        for kind in self.pending:
            if kind in HAZARD_TEXT and Save.Hint(kind):
                self.Hint(HAZARD_TEXT[kind], 9)
        self.pending = {}
        self.Say("Fish!", f"{self.casts} cast" + ("s" if self.casts != 1 else ""), .9)
        Audio.Play("turn", .7)
        Audio.mood = .25
        if self.tutorial:
            self.Tutorial("cast")

    def TryCast(self):
        """The player pressed cast."""
        if self.phase != "fish" or self.casts <= 0 or self.flights:
            return
        if len(self.hand) >= HAND_MAX:
            Fx.Float("Bucket full!", 200, 130, CORAL)
            Audio.Play("deny")
            return
        if not any(f.card and not f.resting and f.card.id != "hunter" for f in self.scene.pond.fish):
            Fx.Float("Nothing left to catch!", 200, 130, CORAL)
            Audio.Play("deny")
            return
        self.casts -= 1
        self.run.casts += 1
        bait = None
        if self.firstCast and self.run.Has("baitbox"):
            bait = Card("shrimp")
            bait.temporary = True
        self.firstCast = False
        self.scene.hook.Begin(bait)

    def OnCastEnd(self, landed):
        self.timer = .45
        if landed is None:      # A twitch rather than a cast. Give it back.
            self.casts += 1
            Fx.Float("Hold to sink!", self.scene.hook.x, 118, CREAM)
        elif landed is False:
            Fx.Float("Nothing...", self.scene.hook.x, 118, GREY)

    def OnCatch(self, card, x, y):
        """A fish (and all it ate) came over the side."""
        run = self.run
        chain = 1 + len(card.belly)
        run.landed += chain
        if chain > run.bestChain:
            run.bestChain, run.bestChainNames = chain, [c.id for c in card.belly + [card]]
        for c in card.belly + [card]:
            Save.See(c.id)
        if chain >= 3 and run.Has("gravyboat"):
            self.energy += 1
            Fx.Float("+1{energy}", x, y - 26, YELLOW, 1, 1.3)
        if card.species.junk and run.Has("magnet"):
            self.casts += 1
            Fx.Float("+1{cast}", x, y - 26, CREAM, 1, 1.3)
            self.HitMonster(8)
        Audio.Play("land")
        slot = self.scene.hand.SlotPosition(len(self.hand), len(self.hand) + 1)
        self.flights.append(Flight(card, (x, y), (slot[0], VIEW_H + 4), .42, self._IntoHand, 46, 360))
        self.Tutorial("bait" if not card.belly else "fed")

    def _IntoHand(self, flight):
        self.hand.append(flight.card)
        self.scene.hand.Added(flight.card)
        Audio.Play("card")

    def StartThrowing(self):
        if self.phase != "fish" or self.scene.hook.state != "idle":
            return
        self.phase = "throw"
        self.throwAge = self.idleTime = 0
        self.casts = 0
        pond = self.scene.pond
        pond.calm = True
        pond.inkOn = False
        pond.ClearHazards()
        pond.current = 0
        self.Say("Throw!", f"{self.energy}" + "{energy} to spend", .9)
        Audio.Play("ready", .8)
        Audio.mood = 1.0
        self.Tutorial("throw")

    def CanThrow(self, card):
        return self.phase == "throw" and card.cost <= self.energy and card in self.hand

    def Throw(self, card, origin):
        if not self.CanThrow(card):
            if self.phase == "throw" and card in self.hand:
                Fx.Float("Not enough {energy}", origin[0], origin[1] - 50, CORAL)
                Audio.Play("deny")
            return
        self.energy -= card.cost
        self.hand.remove(card)
        belly, card.belly = card.belly, []
        snack = sum(e[1] for c in belly for e in c.effects if e[0] == "snack")
        fed = len(belly)
        delay = 0
        for i, prey in enumerate(belly):
            self.queue.append([delay, lambda c=prey, n=i: self._Launch(c, origin, 0, 0, n, True)])
            delay = .15
        self.queue.append([delay, lambda: self._Launch(card, origin, snack, fed, fed, False)])
        if self.tutorial == "throw":
            self.Tutorial("end")

    def _Launch(self, card, origin, snack, fed, order, fromBelly):
        guard = card.species.kind in ("guard", "trick") and not any(e[0] in ("dmg", "bellydmg", "venom") for e in card.effects)
        end = (self.scene.hook.boatX + 8, 62) if guard else (MONSTER_X - 22 + random.uniform(-8, 8), MONSTER_Y + random.uniform(-14, 14))
        Audio.Play("throw", .7)
        self.flights.append(Flight(card, origin, end, .3 if fromBelly else .36, lambda f: self._Impact(f, snack, fed, order, fromBelly), 40, 540))

    def _Impact(self, flight, snack, fed, order, fromBelly):
        card = flight.card
        if self.phase not in ("throw", "won"):
            return
        effects = list(card.effects)
        if any(e[0] == "repeat" for e in effects) and self.lastThrown:
            last = self.lastThrown
            effects += [e for e in last.effects if e[0] not in ("repeat", "snack", "fed", "bellydmg", "bin")]
            Fx.Float(f"Again: {last.name}!", flight.end[0], flight.end[1] - 34, PINK)
        self._Resolve(effects, card, flight.end, snack, fed, order, fromBelly)
        self.thrownIds[card.id] = self.thrownIds.get(card.id, 0) + 1
        self.lastThrown = card
        # Down it falls
        x = max(30, min(450, flight.end[0] + random.uniform(-70, 20)))
        self.flights.append(Flight(card, flight.end, (x, SURFACE_Y + 6), .45, self._BackToWater, 22, 400))

    def _BackToWater(self, flight):
        card = flight.card
        Fx.Splash(flight.end[0], .4 + card.size * .15)
        Audio.Play("plop", .5)
        if card.species.once or card.species.junk or card.temporary:
            card.gone = True
            return
        if self.firstThrow and self.run.Has("cooler"):
            self.scene.pond.AddCard(card, flight.end[0], flight.end[1] + 8)
        else:
            card.rest = 2
            self.scene.pond.AddCard(card, flight.end[0], flight.end[1] + 8, resting=True)
        self.firstThrow = False

    def _Resolve(self, effects, card, at, snack, fed, order, fromBelly):
        run = self.run
        damage = []
        bonus = snack
        for e in effects:
            kind, n = e[0], e[1]
            if kind == "dmg":
                damage += [n] * (e[2] if len(e) > 2 else 1)
            elif kind == "school":
                bonus += n * self.thrownIds.get(card.id, 0)
            elif kind == "bellydmg":
                bonus += n * fed
            elif kind == "fed" and fed:
                bonus += n
            elif kind == "block":
                self.GainBlock(n)
            elif kind == "heal":
                self.Heal(n)
            elif kind == "venom":
                self.venom += n
                Fx.Float("{venom}+%d" % n, at[0], at[1] - 14, LIME)
                Fx.Burst(at[0], at[1], 14, 50, (LIME, GREEN), .7, 2, -30)
                Audio.Play("venom", .8)
            elif kind == "weak":
                self.weak += n
                Fx.Float("{weak}+%d" % n, MONSTER_X, MONSTER_Y - 30, VIOLET)
                Audio.Play("debuff", .7)
            elif kind == "expose":
                self.expose += n
                Fx.Float("{expose}+%d" % n, MONSTER_X, MONSTER_Y - 30, CORAL)
                Audio.Play("debuff", .7)
            elif kind == "cast":
                self.nextCasts += n
                Fx.Float("+%d{cast} next turn" % n, self.scene.hook.boatX + 30, 40, CREAM)
            elif kind == "energy":
                self.energy += n
                Fx.Float("+%d{energy}" % n, 60, 226, YELLOW, 2)
                Audio.Play("energy")
            elif kind == "strip" and self.shell:
                self.shell = 0
                Fx.Float("Shell broken!", MONSTER_X, MONSTER_Y - 34, SAND)
                Audio.Play("crack")
            elif kind == "bin":
                Fx.Float("Good riddance.", at[0], at[1] - 10, GREY)
        if fromBelly and run.Has("chum"):
            bonus += 3
        if bonus and not damage:
            damage = [0]
        if damage:
            damage[0] += bonus
            if self.firstHit and run.Has("pepper"):
                damage[0] += 6
            self.firstHit = False
            self.HitMonster(damage[0], at, order)
            for i, n in enumerate(damage[1:]):
                self.queue.insert(i, [.09, lambda n=n: self.HitMonster(n, at, order)])

    # ---------------------------------------------------------------- numbers changing
    def GainBlock(self, n):
        self.block += n
        x = self.scene.hook.boatX
        Fx.Float("{block}+%d" % n, x + 6, 44, AQUA)
        Audio.Play("block", .8)
        for i in range(12):
            a = i / 12 * 6.28
            Fx.Particle(x + math.cos(a) * 44, 76 + math.sin(a) * 26, -math.cos(a) * 40, -math.sin(a) * 26, .35, AQUA, 2)

    def Heal(self, n):
        run = self.run
        n = min(n, run.maxHull - run.hull)
        run.hull += n
        Fx.Float("{heal}+%d" % n, self.scene.hook.boatX, 40, PINK)
        Audio.Play("heal", .8)

    def HitMonster(self, n, at=None, order=0):
        if self.phase == "won" or self.hp <= 0:
            return
        at = at or (MONSTER_X - 10, MONSTER_Y)
        if self.expose:
            n = math.floor(n * 1.5)
        absorbed = min(self.shell, n)
        self.shell -= absorbed
        n -= absorbed
        if absorbed:
            Fx.Float("{shell}-%d" % absorbed, at[0] + 18, at[1] - 4, SAND)
            Audio.Play("clank", .7)
        if n > 0:
            self.hp = max(0, self.hp - n)
            self.run.damage += n
            self.turnDamage += n
            self.run.bestTurn = max(self.run.bestTurn, self.turnDamage)
            self.monsterFlash = .12
            self.monsterKnock = min(16, 4 + n * .35)
            Clock.HitStop(.03 + min(.1, n * .003))
            Fx.Shake(min(9, 1.5 + n * .18))
            Fx.Float(str(n), at[0] + random.uniform(-10, 10), at[1] - 12 - order * 5, YELLOW if n < 20 else CORAL, 1 if n < 6 else (2 if n < 25 else 3))
            Fx.Burst(at[0], at[1], 8 + min(24, n), 70 + n * 2, (CREAM, YELLOW, CORAL), .4, 2)
            Audio.Play("hit" if n < 14 else "bighit", .9)
        if self.hp <= 0:
            self._MonsterDies()

    def HitHull(self, n):
        run = self.run
        absorbed = min(self.block, n)
        self.block -= absorbed
        n -= absorbed
        x = self.scene.hook.boatX
        self.scene.hook.boatKick = 10 + n * .4
        if absorbed:
            Fx.Float("{block}-%d" % absorbed, x + 24, 52, AQUA)
            Audio.Play("clank")
            Fx.Burst(x + 34, 78, 10, 80, (AQUA, FOAM), .3, 2)
        if n > 0:
            run.hull = max(0, run.hull - n)
            self.hullFlash = .3
            Fx.Shake(3 + min(8, n * .5))
            Fx.Flash(RED, 60 + min(80, n * 5))
            Clock.HitStop(.06)
            Fx.Float(f"-{n}", x, 40, CORAL, 2)
            Fx.Burst(x + 20, 84, 8 + n, 100, (OCHRE, BROWN, CREAM), .6, 2)
            Fx.Splash(x + 30, 1)
            Audio.Play("hurt")
        if run.hull <= 0 and self.phase != "lost":
            self.phase = "lost"
            self.timer = 2.4
            self.monsterQueue = []
            self.Say("Sunk!", "", 3)
            Audio.Play("lose")
            Audio.Music(None)
            Clock.HitStop(.2)

    # ---------------------------------------------------------------- the monster
    def CurrentMove(self):
        moves = self.monster.rage if self.raging and self.monster.rage else self.monster.moves
        return moves[self.moveIndex % len(moves)]

    def AttackValue(self, n):
        n += self.run.MonsterAtk() + self.fury
        return math.floor(n * .75) if self.weak else n

    def Incoming(self):
        return sum(self.AttackValue(a[1]) * (a[2] if len(a) > 2 else 1) for a in self.CurrentMove() if a[0] == "atk")

    def EndTurn(self):
        if self.phase != "throw" or self.queue or self.flights:
            return
        self.phase = "monster"
        Audio.mood = .5
        if self.tutorial:
            self.tutorial = None
            self.hintTime = 0
            Save.Hint("tutorial")
            Save.Write()
        self.shell = 0
        self.monsterQueue = []
        if self.venom:
            self.monsterQueue.append([.35, self._VenomTick])
        self.monsterQueue.append([.45, lambda: None])
        for action in self.CurrentMove():
            if action[0] == "atk":
                for i in range(action[2] if len(action) > 2 else 1):
                    self.monsterQueue.append([.5 if i == 0 else .2, self._Windup])
                    self.monsterQueue.append([.16, lambda a=action: self._Strike(a)])
            else:
                self.monsterQueue.append([.45, lambda a=action: self._Special(a)])
        self.monsterQueue.append([.75, self._AfterMonster])

    def _MonsterTurn(self, dt):
        if self.monsterQueue:
            self.monsterQueue[0][0] -= dt
            if self.monsterQueue[0][0] <= 0:
                self.monsterQueue.pop(0)[1]()

    def _VenomTick(self):
        n = self.venom
        self.hp = max(0, self.hp - n)
        self.run.damage += n
        self.monsterFlash = .1
        Fx.Float("{venom}%d" % n, MONSTER_X, MONSTER_Y - 16, LIME, 2)
        Fx.Burst(MONSTER_X, MONSTER_Y, 16, 60, (LIME, GREEN), .7, 2, -40)
        Audio.Play("venom")
        self.venom -= 1
        if self.hp <= 0:
            self._MonsterDies()

    def _Windup(self):
        self.attackPose = .42
        self.monsterLunge = 1
        Audio.Play("roar" if self.maxHp > 80 else "lunge", .7)

    def _Strike(self, action):
        self.HitHull(self.AttackValue(action[1]))

    def _Special(self, action):
        kind, n = action[0], action[1]
        x, y = MONSTER_X - 20, MONSTER_Y - 34
        self.attackPose = .3
        if kind == "shell":
            self.shell += n
            Fx.Float("{shell}+%d" % n, x, y, SAND)
            Audio.Play("block", .7)
            return
        if kind == "fury":
            self.fury += n
            Fx.Float("{fury}+%d" % n, x, y, CORAL, 2)
            Fx.Burst(MONSTER_X, MONSTER_Y, 24, 90, (RED, CORAL), .7, 2, -60)
            Audio.Play("roar")
            Fx.Shake(4)
            return
        if kind == "steal":
            if self.hand:
                card = random.choice(self.hand)
                self.hand.remove(card)
                self.stolen.append(card)
                pos = self.scene.hand.PositionOf(card)
                self.flights.append(Flight(card, pos, (MONSTER_X - 40, MONSTER_Y - 10), .5, None, 40, 300))
                Fx.Float(f"Stole {card.name}!", x - 20, y, CORAL, 1, 1.5)
                if Save.Hint("steal"):
                    self.Hint(HAZARD_TEXT["steal"], 6)
            else:
                Fx.Float("Nothing to steal", x - 20, y, GREY)
            Audio.Play("alert")
            return
        self.pending[kind] = self.pending.get(kind, 0) + n
        Audio.Play({"ink": "ink", "current": "wave", "jelly": "zap", "hunter": "alert", "junk": "clank", "snip": "crack"}[kind], .8)
        if kind == "junk":
            for i in range(n):
                card = Card("boot")
                card.temporary = True
                end = (random.uniform(90, 330), SURFACE_Y + 4)
                self.flights.append(Flight(card, (x, y), end, .6 + i * .15, self._JunkLands, 50, 500))
        elif kind == "ink":
            self.scene.pond.inkOn = True
            Fx.Burst(x, 100, 40, 130, (INK, PLUM, NAVY), 1, 3, 60)
        label = {"ink": "Ink!", "current": "Current!", "jelly": "Stingers!", "hunter": "Hunter!", "junk": "Junk!", "snip": "Snip! -%d{cast}" % n}[kind]
        Fx.Float(label, x - 10, y, PINK, 1, 1.4)

    def _JunkLands(self, flight):
        Fx.Splash(flight.end[0], .6)
        Audio.Play("plop")
        self.scene.pond.AddCard(flight.card, *flight.end)

    def _AfterMonster(self):
        if self.phase != "monster":
            return
        self.weak = max(0, self.weak - 1)
        self.expose = max(0, self.expose - 1)
        self.moveIndex += 1
        if self.monster.rage and not self.raging and self.hp <= self.maxHp * .5:
            self.raging = True
            self.moveIndex = 0
            self.Say("It's furious now", "", 1.4)
            Audio.Play("roar")
            Fx.Shake(8)
            Fx.Flash(CORAL, 90)
        self.StartTurn()

    def _MonsterDies(self):
        self.phase = "won"
        self.timer = 2.3
        self.queue = []
        self.monsterQueue = []
        self.hintTime = 0
        Clock.HitStop(.25)
        Fx.Shake(12)
        Fx.Flash(CREAM, 150)
        Audio.Play("die")
        Audio.Play("win", .9)
        self.Say(random.choice(("Down it goes!", "Back to the deep!", "That's a catch!")), "", 2.2)

    def _Leave(self):
        from game.deckhand.scenes.harbourscene import HarbourScene
        from game.deckhand.scenes.endscene import EndScene
        run = self.run
        if self.phase == "lost":
            run.Finish(False, self.monster.name)
            Wipe.To(EndScene)
            return
        run.fight += 1
        if run.fight >= 7:
            run.Finish(True)
            Wipe.To(EndScene)
        else:
            if run.fight == 4 and "marge" not in Save.data["captains"]:
                run._Unlock("marge")
            Save.Write()
            Wipe.To(HarbourScene)

    # ---------------------------------------------------------------- animation
    def _Animate(self, dt):
        raw = Clock.raw if not Clock.paused else 0
        self.monsterFlash = max(0, self.monsterFlash - raw)
        self.hullFlash = max(0, self.hullFlash - raw)
        self.monsterKnock += (0 - self.monsterKnock) * min(1, dt * 9)
        self.monsterLunge = max(0, self.monsterLunge - dt * 3)
        self.attackPose = max(0, self.attackPose - dt)
        self.ghostHp += (self.hp / self.maxHp - self.ghostHp) * min(1, dt * 3)
        self.ghostHull += (self.run.hull / self.run.maxHull - self.ghostHull) * min(1, dt * 3)
        pos = self.monsterEntity.position
        frame = 4 if self.attackPose > 0 else int(Clock.time * 5) % 4
        self.sprite.sprite = gfx.SpriteFrames(f"monsters/{self.monsterId}", 5, False, "white" if self.monsterFlash > 0 else None)[frame]
        entering = max(0, self.timer - 1.0) if self.phase == "intro" else 0
        pos[0] = MONSTER_X + entering * 95 + self.monsterKnock - math.sin(self.monsterLunge * math.pi) * 26
        pos[1] = MONSTER_Y + math.sin(Clock.time * 1.5 + 2) * 2.5 + self.monster.y
        if self.phase == "won":
            self.fallen += dt
            pos[1] += self.fallen ** 2 * 55
            pos[0] += math.sin(self.fallen * 40) * max(0, 3 - self.fallen * 2)
            if random.random() < dt * 30 and self.fallen < 1.5:
                Fx.Burst(pos[0] + random.uniform(-40, 40), random.uniform(50, 100), 6, 90, (CREAM, YELLOW, CORAL), .5, 3)
                Fx.Splash(pos[0] + random.uniform(-40, 40), .7)
        if self.phase == "lost":
            self.fallen += dt
            hook = self.scene.hook
            hook.boatKick = 0
            hook.boatEntity.position[1] += self.fallen ** 2 * 30
            if random.random() < dt * 16:
                Fx.Bubble(hook.boatX + random.uniform(-30, 30), SURFACE_Y + 20)
