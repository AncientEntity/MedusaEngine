"""Writes the opponent's part a bar or two ahead, the way sheet music would, then walks them into place to play it."""
import random

from engine.ecs import EntitySystem, Scene
from game.noisecomplaint.components.fighter import OpponentComponent
from game.noisecomplaint.components.match import Attack, GRAB, Opening, Phrase
from game.noisecomplaint.rhythm import conductor

LOOKAHEAD = 18          # Eighths. A little more than the staff shows
SPACING = 56            # Where they like to stand
LUNGE = 150             # Speed while winding up


class OpponentSystem(EntitySystem):
    def __init__(self):
        super().__init__([OpponentComponent])
        self.lastPhrase = None
        self.ghostIndex = 0

    def Plan(self, match, rows):
        """Adds one phrase to the staff, starting at match.plannedTo."""
        phrase, bar = Phrase(), conductor.ticksPerBar
        opening = None
        previous = -9
        for row in rows:
            for i, letter in enumerate(row):
                tick = match.plannedTo + i
                if letter == "o":
                    if opening and opening.end == tick:
                        opening.end += 1
                    else:
                        opening = Opening(tick, tick + 1)
                        opening.phrase = phrase
                        match.openings.append(opening)
                elif letter != ".":
                    attack = Attack(tick, letter, 2 if tick - previous >= 2 else 1)
                    attack.phrase = phrase
                    phrase.attacks.append(attack)
                    match.attacks.append(attack)
                    previous = tick
            match.plannedTo += bar
        if opening:
            self.WriteGhosts(match, opening)

    def WriteGhosts(self, match, opening):
        """Suggests riffs for the opening. Each one gets a turn, and a short one fills what is left."""
        at = opening.start
        riffs = match.riffs
        for i in range(len(riffs) + 1):
            riff = riffs[(self.ghostIndex + i) % len(riffs)]
            if at + riff.length <= opening.end:
                opening.ghosts += [(at + step, kind, riff.key) for step, kind in riff.steps]
                at += riff.length + 1
                at += at % 2
                if i == 0:
                    self.ghostIndex += 1

    def Update(self, currentScene: Scene):
        match, enemy, player, foe = currentScene.match, currentScene.enemy, currentScene.player, currentScene.foe
        if match.paused:
            return
        tick = conductor.tick
        enemy.moving = False
        if match.phase == "fight" and not match.scripted and not match.super:
            while match.plannedTo < tick + LOOKAHEAD:
                choices = match.opponent.phrases[min(match.round, len(match.opponent.phrases) - 1)]
                options = [p for p in choices if p is not self.lastPhrase] or choices
                self.lastPhrase = random.choice(options)
                self.Plan(match, self.lastPhrase)
        if match.phase != "fight" or match.super:
            foe.stance = None
            return

        # Guard changes on the barline, so it can be read. Repeating yourself gets noticed.
        bar = int(tick // conductor.ticksPerBar)
        if bar != foe.stanceBar and not match.scripted:
            foe.stanceBar = bar
            weights = match.opponent.guard[min(match.round, 1)]
            foe.stance = random.choices((None, "high", "low"), weights)[0]
        if len(foe.pokes) >= 3:
            if len(set(foe.pokes[-3:])) == 1 and not match.scripted:
                foe.stance = "high" if foe.pokes[-1] == "P" else "low"
            foe.pokes.clear()

        opening = match.OpeningAt(tick)
        attack = next((a for a in match.attacks if a.result is None and a.tick > tick - 0.5), None)
        distance = enemy.x - player.x
        winding = attack and tick > attack.tick - attack.windup
        if winding and not attack.thrown:
            wanted, speed = match.opponent.reach - 20, LUNGE
        elif opening:
            return
        else:
            wanted, speed = (SPACING if not (attack and attack.thrown) else 120), 58
        gap = distance - wanted
        if conductor.time >= enemy.hurtUntil and abs(gap) > 4:
            if gap > 0 or not winding:
                step = min(abs(gap), speed * conductor.delta) * (-1 if gap > 0 else 1)
                enemy.x += step
                enemy.walked -= step
                enemy.moving = True
