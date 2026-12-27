"""Rounds: names, count-in, knockouts, results. Runs on musical time, so every round starts on a downbeat."""
from engine.ecs import EntitySystem, Scene
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.components.fighter import FighterComponent, OpponentComponent, PlayerComponent
from game.noisecomplaint.components.match import MatchComponent
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save, session
from game.noisecomplaint.opponents import FINAL, LearnedRiffs
from game.noisecomplaint.systems.effects import EffectsSystem

START_X = 62
SILENCE = 3.6       # Seconds of peace and quiet before the results


class MatchSystem(EntitySystem):
    def __init__(self):
        super().__init__([MatchComponent, FighterComponent])

    def OnNewComponent(self, component):
        if isinstance(component, MatchComponent):
            self.match = component
            self.BeginRound(0, first=True)

    def Fighters(self, scene):
        return scene.player, scene.enemy

    def BeginRound(self, tick, first=False):
        match, bar = self.match, conductor.ticksPerBar
        match.phase = "intro"
        match.phaseTick = tick
        match.fightTick = tick + bar * (2 if first else 1) + (bar if bar == 6 else 0)     # A waltz bar is too short to read in
        match.attacks.clear()
        match.openings.clear()
        match.super = None
        match.plannedTo = match.fightTick
        self.lastCount = None
        self.announced = False

    def Update(self, currentScene: Scene):
        match = getattr(self, "match", None)
        if not match or match.paused:
            return
        tick = conductor.tick
        player, enemy = self.Fighters(currentScene)
        effects = currentScene.GetSystemByClass(EffectsSystem)

        if match.phase == "intro" and not match.scripted:
            left = match.fightTick - tick
            if not self.announced and tick >= match.phaseTick:
                self.announced = True
                effects.Banner(match.opponent.roundNames[match.round], 1.5)
            beats = conductor.beatsPerBar
            count = int(-(-left // 2))
            if count <= beats and count != self.lastCount:
                self.lastCount = count
                if count > 0:
                    effects.Banner(str(count) if count < beats else "READY", 0.9 * conductor.beatLength, small=False)
                    Sfx("count")
            if left <= 0:
                match.phase = "fight"
                Sfx("countgo")
                effects.Banner("FIGHT!", 0.7, color=(255, 214, 96))

        elif match.phase == "fight" and (player.hp <= 0 or enemy.hp <= 0):
            self.Knockout(currentScene, player, enemy, effects)

        elif match.phase == "ko":
            if tick >= match.phaseTick:
                for fighter, side in ((player, -1), (enemy, 1)):
                    fighter.hp = fighter.maxHp
                    fighter.result = None
                    fighter.x = START_X * side
                    fighter.hurtUntil = fighter.poseUntil = -99
                match.round += 1
                match.flow = 0
                self.BeginRound(conductor.NextBar(0))

        elif match.phase == "over":
            before = match.overTime
            match.overTime += conductor.realDelta
            if before < 0.9 <= match.overTime and match.wins[0] > match.wins[1]:
                Sfx("crickets")
            if before < SILENCE <= match.overTime:
                self.Finish(currentScene, player)

    def Knockout(self, scene, player, enemy, effects):
        match = self.match
        won = enemy.hp <= 0
        winner, loser = (player, enemy) if won else (enemy, player)
        match.wins[0 if won else 1] += 1
        match.ClearFrom(-1)
        match.super = None
        match.stats.hpLeft += max(0, player.hp / player.maxHp) / 2 if won else 0
        for fighter, result in ((winner, "win"), (loser, "ko")):
            fighter.result, fighter.resultTime = result, conductor.time
            fighter.poseUntil = fighter.hurtUntil = fighter.flashUntil = fighter.rattleUntil = -99     # The clock may be about to stop
        loser.velocity = -loser.facing * 190
        hands = scene.player.parentEntity.GetComponent(PlayerComponent)
        hands.pending = None
        hands.history.clear()
        scene.enemy.parentEntity.GetComponent(OpponentComponent).pokes.clear()
        Sfx("slam")
        effects.Shake(9)
        effects.Flash((255, 250, 230), 0.12)
        effects.Burst(loser.x, 30, 26, (255, 214, 96))
        if max(match.wins) >= 2:
            match.phase = "over"
            match.overTime = 0.0
            if won:             # The point of the whole exercise
                Sfx("powerdown")
                conductor.Stop()
                effects.Banner("SILENCE.", 3.2, color=(190, 214, 255))
            else:
                conductor.ApplyVolume(0.45)
                Sfx("lose")
                effects.Banner("OUT COLD", 3.2, color=(255, 120, 110))
        else:
            match.phase = "ko"
            match.phaseTick = conductor.NextBar(conductor.ticksPerBar)
            if not won and match.opponent.key == "clock":
                effects.Banner("STILL RINGING", 1.4, color=(255, 120, 110))
            else:
                effects.Banner("KNOCKOUT!", 1.4, color=(255, 214, 96) if won else (255, 120, 110))
            if won and match.opponent.key == "clock":
                Sfx("snooze")

    def Finish(self, scene, player):
        from game.noisecomplaint.scenes.resultsscene import ResultsScene
        match, stats = self.match, self.match.stats
        won = match.wins[0] > match.wins[1]
        index, name = session.opponent, match.opponent.key
        grade = stats.Grade()
        old = save["grades"].get(name)
        best = won and (old is None or "SABCD".index(grade) < "SABCD".index(old[0]) or (grade == old[0] and stats.score > old[1]))
        learned = None
        if won:
            if best:
                save["grades"][name] = [grade, stats.score]
            if save["beaten"] < index:
                save["beaten"] = index
                if match.opponent.reward:
                    learned = LearnedRiffs(index)[-1]
            save.Write()
        session.result = dict(won=won, stats=stats, grade=grade, best=best, learned=learned, final=won and index == FINAL)
        from game.noisecomplaint.systems.transition import TransitionSystem
        scene.GetSystemByClass(TransitionSystem).Go(ResultsScene)
