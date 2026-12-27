"""The rules. Who hits whom is decided here and nowhere else, always against the conductor's clock."""
from engine.ecs import EntitySystem, Scene
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.components.match import GRAB, HIGH, LOW, MatchComponent, Opening, Super
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.systems.effects import EffectsSystem

GOLD, RED, BLUE, CREAM, GREEN, GREY = (255, 214, 96), (255, 110, 100), (120, 190, 255), (250, 246, 236), (130, 240, 170), (170, 160, 190)
REACH = {"P": 74, "K": 90}
DAMAGE = {"P": 2.6, "K": 4.6}
HOP_LENGTH = 0.42
WINDOW_SCALE = (1.3, 1.0, 0.85)
HURT_SCALE = (0.45, 1.0, 1.35)


def GoodWindow():
    """How far off the beat a press may be, in seconds. Scales down with fast songs so mashing never pays."""
    return min(0.09, conductor.tickLength * 0.37) * WINDOW_SCALE[save["difficulty"]]


def Judge(error):
    good = GoodWindow()
    return "perfect" if abs(error) <= good * 0.45 else "good" if abs(error) <= good else "miss"


class CombatSystem(EntitySystem):
    def __init__(self):
        super().__init__([MatchComponent])
        self.lesson = None          # The tutorial listens in through this

    def OnNewComponent(self, component):
        self.match = component

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene
        self.effects = currentScene.GetSystemByClass(EffectsSystem)
        self.match = None

    def Tell(self, event, *args):
        if self.lesson:
            self.lesson(event, *args)

    # ------------------------------------------------------------ Player attacking
    def Press(self, kind):
        """Punch or kick was pressed right now."""
        match, scene = self.match, self.scene
        hands, player = scene.hands, scene.player
        now = conductor.time
        tick, error = conductor.Nearest()
        if match.super:
            return self.PressSuper(now)
        grade = Judge(error)
        early = tick < hands.busyTick
        match.stats.presses += 1
        if grade == "miss" or tick <= hands.lastTick:
            grade = "miss"
        elif early:         # Still finishing a kick
            hands.history.clear()
            hands.trail.append((conductor.tick, kind, "miss"))
            self.effects.Word("TOO SOON", player.x, 104, GREY)
            Sfx("whiff")
            self.Tell("offbeat")
            return
        hands.lastTick = max(tick, hands.lastTick)
        hands.busyTick = tick + (2 if kind == "K" and grade != "miss" else 1)
        hands.fist = 1 - hands.fist
        hands.attack = (now, kind, hands.fist)
        hands.trail.append((tick if grade != "miss" else conductor.tick, kind, grade))
        del hands.trail[:-24]
        if grade == "miss":
            hands.history.clear()
            hands.pending = None
            self.BreakFlow()
            self.effects.Word("OFF BEAT", player.x, 104, GREY)
            Sfx("miss")
            self.Tell("offbeat")
            return
        match.stats.onBeat += 1
        match.stats.perfect += grade == "perfect"
        hands.history.append((tick, kind))
        del hands.history[:-12]
        # A little early? Hold the hit back so it sounds exactly on the beat.
        hands.pending = (max(now, tick * conductor.tickLength), kind, grade, tick)

    def BreakFlow(self):
        if self.match.flow >= 8:
            self.effects.Word("FLOW LOST", self.scene.player.x, 116, RED)
        self.match.flow = 0

    def AddFlow(self, amount=1):
        match = self.match
        match.flow += amount
        match.stats.bestFlow = max(match.stats.bestFlow, match.flow)

    def AddNerve(self, amount):
        match = self.match
        before = match.nerve
        match.nerve = min(100.0, before + amount)
        if before < 100 <= match.nerve:
            Sfx("superready")
            if not match.scripted:
                self.effects.Banner("LAST NERVE READY", 1.1, color=GOLD, small=True)

    def Hurt(self, damage, low=False, heavy=False):
        """Damages the opponent."""
        enemy, match = self.scene.enemy, self.match
        now = conductor.time
        enemy.hp -= damage
        if match.scripted:
            enemy.hp = max(enemy.hp, enemy.maxHp * 0.5)
        match.stats.score += int(damage * 10)
        enemy.hurtUntil, enemy.hurtLow = now + (0.32 if heavy else 0.15), low
        enemy.flashUntil, enemy.flashColor = now + 0.06, (255, 255, 255)
        enemy.rattleUntil = now + (0.25 if heavy else 0.1)
        enemy.velocity += enemy.facing * -(120 if heavy else 26)

    def Land(self, kind, grade, tick):
        """A punch or kick reaches the end of its swing."""
        scene, match, effects = self.scene, self.match, self.effects
        player, enemy, hands = scene.player, scene.enemy, scene.hands
        distance = enemy.x - player.x
        low = kind == "K"
        y = 26 if low else 58
        effects.Slash(player.x + 34, y, 1, GOLD if grade == "perfect" else CREAM, low)
        note = min(7, match.flow // 2)
        if distance > REACH[kind]:
            Sfx("whiff")
            hands.history.clear()
            effects.Word("TOO FAR", player.x + 30, 96, GREY)
            self.Tell("far")
            return

        # Beat somebody to a grab
        grab = next((a for a in match.attacks if a.kind == GRAB and a.result is None
                     and a.tick - a.windup - 0.3 <= tick <= a.tick), None)
        if grab:
            grab.result = "counter"
            match.stats.faced += 1
            match.stats.answered += 1
            match.stats.counters += 1
            self.AddFlow(3)
            self.AddNerve(10)
            self.Hurt(9 * match.multiplier, low, True)
            Sfx("counter")
            effects.Word("COUNTER!", enemy.x, 112, GOLD, 2, 0.8)
            effects.Ring(enemy.x - 10, y, GOLD, 40)
            effects.Burst(enemy.x - 10, y, 14, GOLD)
            effects.Shake(6)
            self.Tell("counter")
            return

        opening = match.OpeningAt(tick)
        stance = scene.foe.stance if not opening else None
        blocked = (stance == "high" and not low) or (stance == "low" and low)
        riff = self.FindRiff()
        if riff and riff.breaksGuard and not opening:
            self.BreakGuard(tick)
            blocked = False
        if blocked:
            Sfx("blocked")
            scene.foe.blockUntil = conductor.time + 0.2
            player.velocity -= 70
            effects.Word("BLOCKED", enemy.x, 104, GREY)
            effects.Burst(enemy.x - 16, y, 4, GREY, 80, 1)
            hands.history.clear()
            self.Tell("blocked", kind)
            return

        damage = DAMAGE[kind] * (1.2 if grade == "perfect" else 1) * match.multiplier
        damage *= (1.35 if opening.dizzy else 1) if opening else 0.6
        self.Hurt(damage, low)
        self.AddFlow()
        self.AddNerve(2.2 if grade == "perfect" else 1.6)
        if not opening:
            scene.foe.pokes.append(kind)
        Sfx(f"{'kick' if low else 'punch'}{note}")
        effects.Word("PERFECT" if grade == "perfect" else "GOOD", player.x, 104, GOLD if grade == "perfect" else GREEN)
        effects.Burst(enemy.x - 14, y, 6 if grade == "perfect" else 4, GOLD if grade == "perfect" else CREAM)
        effects.Ring(enemy.x - 14, y, CREAM, 16, 0.16)
        effects.Shake(2.2 if low else 1.2)
        self.Tell("hit", kind, grade)
        if riff:
            self.PlayRiff(riff, y)

    def FindRiff(self):
        """The longest learned rhythm that the latest presses spell out exactly."""
        history = self.scene.hands.history
        for riff in sorted(self.match.riffs, key=lambda r: -r.length):
            count = len(riff.steps)
            if len(history) < count:
                continue
            tail = history[-count:]
            if all((t - tail[0][0], k) == step for (t, k), step in zip(tail, riff.steps)):
                return riff
        return None

    def PlayRiff(self, riff, y):
        match, effects, enemy, player = self.match, self.effects, self.scene.enemy, self.scene.player
        opening = match.OpeningAt(conductor.tick)
        self.scene.hands.history.clear()
        match.stats.riffs += 1
        self.Hurt(riff.damage * match.multiplier * (1.35 if opening and opening.dizzy else 1), False, True)
        self.AddFlow(2)
        self.AddNerve(9)
        if riff.heal:
            player.hp = min(player.maxHp, player.hp + riff.heal)
            effects.Word(f"+{riff.heal}", player.x, 90, GREEN, 2)
            effects.Notes(player.x, 60, GREEN, 6)
        Sfx("riff_" + riff.key)
        effects.Banner(riff.name + "!", 0.9, color=GOLD)
        effects.Ring(enemy.x, 46, GOLD, 64, 0.4)
        effects.Burst(enemy.x, 46, 22, GOLD, 220)
        effects.Notes(enemy.x, 70, match.opponent.color, 5)
        effects.Shake(7)
        effects.Flash(CREAM, 0.08)
        self.Tell("riff", riff.key)

    def BreakGuard(self, tick):
        """Tears a hole in whatever they had planned for the next bar."""
        match = self.match
        end = tick + 8
        for attack in match.attacks:
            if attack.result is None and tick <= attack.tick < end:
                attack.result = "cancelled"
        opening = Opening(tick, end)
        for other in match.openings:
            if other.start < end:
                other.start = end
        match.openings = [o for o in match.openings if o.end > o.start] + [opening]
        opening.checked = True
        self.effects.Word("GUARD BROKEN", self.scene.enemy.x, 118, GOLD, 1, 1)

    # ------------------------------------------------------------ Shave and a haircut
    def StartSuper(self):
        match, scene = self.match, self.scene
        if match.super or match.nerve < 100 or not match.fighting:
            return
        now = conductor.tick
        start = conductor.NextBar(2)
        bar = conductor.ticksPerBar
        end = start + -(-14 // bar) * bar
        match.nerve = 0.0
        match.ClearFrom(now - 0.4)
        match.super = Super(start, end)
        match.plannedTo = end
        scene.hands.history.clear()
        scene.hands.pending = None
        scene.hands.guarding = scene.hands.ducking = False
        Sfx("superstart")
        self.effects.Banner("LAST NERVE", 1.0, color=RED)
        self.effects.Shake(5)
        self.Tell("super")

    def PressSuper(self, now):
        sup, hands = self.match.super, self.scene.hands
        if conductor.tick < sup.start - 0.6:
            return
        self.match.stats.presses += 1
        best = min(range(len(sup.NOTES)), key=lambda i: abs(sup.start + sup.NOTES[i] - conductor.tick))
        tick = sup.start + sup.NOTES[best]
        grade = Judge((now - tick * conductor.tickLength) * 0.85)      # A touch kinder: this is the reward
        hands.fist = 1 - hands.fist
        hands.attack = (now, "P", hands.fist)
        if grade == "miss" or sup.hits[best]:
            hands.trail.append((conductor.tick, "P", "miss"))
            Sfx("miss")
            return
        self.match.stats.onBeat += 1
        self.match.stats.perfect += grade == "perfect"
        sup.hits[best] = grade
        hands.trail.append((tick, "P", grade))
        last = best >= 5
        enemy, effects = self.scene.enemy, self.effects
        bits = last and all(sup.hits[5:])
        self.Hurt(26 if bits else 10 if last else 5, False, last)
        Sfx("bigknock" if last else "knock")
        effects.Banner(sup.WORDS[best], 0.5, color=GOLD if last else CREAM)
        effects.Burst(enemy.x - 12, 56, 20 if last else 10, GOLD, 220)
        effects.Ring(enemy.x - 12, 56, CREAM, 60 if last else 30, 0.3)
        effects.Shake(9 if bits else 4)
        self.AddFlow()
        if bits:
            effects.Flash((255, 250, 230), 0.2)
            self.Tell("superdone")

    # ------------------------------------------------------------ Opponent attacking
    def LateWindow(self):
        return min(0.08, GoodWindow())

    def Resolve(self, attack):
        """Called a moment after the beat it lands on, so a slightly late answer still counts."""
        scene, match, effects = self.scene, self.match, self.effects
        player, enemy, hands = scene.player, scene.enemy, scene.hands
        when = attack.tick * conductor.tickLength
        good = GoodWindow()
        match.stats.faced += 1
        if not attack.thrown and enemy.x - player.x > match.opponent.reach:
            attack.result = "miss"
            match.stats.answered += 1
            effects.Word("OUT OF REACH", player.x, 104, BLUE)
            Sfx("whiff")
            self.Tell("dodge", attack.kind)
            return
        parried = attack.kind != GRAB and -(good + 0.03) <= hands.guardPressed - when <= good
        ducked = attack.kind == HIGH and (hands.ducking or abs(hands.duckPressed - when) <= good)
        hopped = attack.kind == LOW and -HOP_LENGTH + 0.04 <= hands.hopTime - when <= good
        if parried:
            attack.result = "parry"
            match.stats.answered += 1
            match.stats.parries += 1
            hands.guardPressed = -99.0
            player.pose, player.poseUntil = "parry", conductor.time + 0.18
            self.AddFlow(2)
            self.AddNerve(8)
            if not attack.thrown:
                enemy.velocity += 60
            Sfx("parry")
            effects.Word("PARRY!", player.x, 112, BLUE, 2, 0.7)
            effects.Ring(player.x + 22, 54 if attack.kind == HIGH else 26, BLUE, 34)
            effects.Burst(player.x + 22, 54 if attack.kind == HIGH else 26, 12, BLUE)
            effects.Shake(3)
            self.Tell("parry", attack.kind)
        elif ducked or hopped:
            attack.result = "dodge"
            match.stats.answered += 1
            match.stats.dodges += 1
            self.AddFlow(1)
            self.AddNerve(4)
            Sfx("evade")
            effects.Word("DUCKED" if ducked else "HOPPED", player.x, 104, GREEN)
            self.Tell("dodge", attack.kind)
        elif hands.guarding and attack.kind != GRAB:
            attack.result = "block"
            player.hp -= match.opponent.damage * 0.3 * HURT_SCALE[save["difficulty"]]
            player.velocity -= 60
            player.rattleUntil = conductor.time + 0.12
            Sfx("guard")
            effects.Word("GUARDED", player.x, 104, GREY)
            effects.Burst(player.x + 18, 50, 5, GREY, 90)
            effects.Shake(2)
            self.Tell("block", attack.kind)
        else:
            attack.result = "hit"
            damage = match.opponent.damage * (1.3 if attack.kind == GRAB else 1) * HURT_SCALE[save["difficulty"]]
            player.hp -= damage
            match.stats.taken += damage
            player.hurtUntil = conductor.time + min(0.36, conductor.tickLength * 1.4)
            player.hurtLow = attack.kind == LOW
            player.flashUntil, player.flashColor = conductor.time + 0.08, (255, 120, 110)
            player.rattleUntil = conductor.time + 0.2
            player.velocity -= 170 if attack.kind == GRAB else 110
            hands.guarding = hands.ducking = False
            hands.pending = None
            hands.history.clear()
            self.BreakFlow()
            self.AddNerve(6)
            Sfx("slam" if attack.kind == GRAB else "hurt")
            word = {HIGH: "OW! DUCK IT", LOW: "OW! HOP IT", GRAB: "HIT FIRST!"}[attack.kind]
            effects.Word(word, player.x, 108, RED, 1, 0.8)
            effects.Burst(player.x, 50, 14, RED)
            effects.Shake(8 if attack.kind == GRAB else 5)
            effects.Flash((150, 20, 40), 0.12)
            self.Tell("ouch", attack.kind)

    def Update(self, currentScene: Scene):
        match = self.match
        if not match or match.paused:
            return
        now, tick = conductor.time, conductor.tick
        if conductor.stalled:       # The window was dragged or the PC hiccuped. Nobody could have played that.
            for attack in match.attacks:
                if attack.result is None and attack.tick * conductor.tickLength < now:
                    attack.result = "cancelled"

        hands = currentScene.hands
        if match.phase != "fight":
            hands.pending = None
            return
        if hands.pending and now >= hands.pending[0]:
            _, kind, grade, at = hands.pending
            hands.pending = None
            self.Land(kind, grade, at)

        for attack in match.attacks:
            when = attack.tick * conductor.tickLength
            if not attack.sounded and now >= when and attack.result in (None, "parry"):
                attack.sounded = True
                if attack.kind == GRAB and attack.result is None:
                    Sfx("slam", 0.5)
                Sfx("atk_" + match.opponent.key, 0.8)
            if attack.result is None and now >= when + self.LateWindow():
                self.Resolve(attack)
        match.attacks = [a for a in match.attacks if a.tick > tick - 8]

        # The phrase is over: did they get away with any of it?
        for opening in match.openings:
            if not opening.checked and tick >= opening.start:
                opening.checked = True
                if opening.phrase and opening.phrase.flawless:
                    opening.dizzy = True
                    match.stats.score += 100
                    Sfx("dizzy")
                    self.effects.Word("DIZZY! +DAMAGE", currentScene.enemy.x, 120, GOLD, 1, 1.2)
                    self.Tell("dizzy")
        match.openings = [o for o in match.openings if o.end > tick - 8]

        if match.super and tick >= match.super.end:
            match.super = None
