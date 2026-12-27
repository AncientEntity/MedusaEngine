"""Turns buttons into footwork, guard and presses for CombatSystem."""
from engine.ecs import EntitySystem, Scene
from game.noisecomplaint import controls
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.components.fighter import PlayerComponent
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.systems.combatsystem import CombatSystem, HOP_LENGTH, Judge
from game.noisecomplaint.systems.effects import EffectsSystem

WALK, DASH, DASH_TIME = 92, 270, 0.13


class PlayerSystem(EntitySystem):
    def __init__(self):
        super().__init__([PlayerComponent])

    def Update(self, currentScene: Scene):
        match, player, hands = currentScene.match, currentScene.player, currentScene.hands
        if match.paused:
            return
        combat = currentScene.GetSystemByClass(CombatSystem)
        now = conductor.time
        player.moving = False
        if match.phase not in ("fight", "intro") or player.result:
            hands.guarding = hands.ducking = False
            return
        hurt = now < player.hurtUntil

        # You can walk about in the intro, but not start early
        if match.phase == "fight":
            if controls.Down("super"):
                combat.StartSuper()
            if not hurt:
                if controls.Down("punch"):
                    combat.Press("P")
                elif controls.Down("kick"):
                    combat.Press("K")
            if match.super:
                hands.guarding = hands.ducking = False
                target = currentScene.enemy.x - 46
                player.x += (target - player.x) * min(1, conductor.delta * 9)
                return
            if controls.Down("guard"):
                hands.guardPressed = now
        attacking = hands.attack and now < hands.attack[0] + 0.14
        if attacking and currentScene.enemy.x - player.x > 58:
            player.x += 150 * conductor.delta       # Lean into it, so a combo doesn't push itself out of reach
        airborne = now < hands.hopTime + HOP_LENGTH
        hands.guarding = controls.Held("guard") and not hurt and not airborne and not attacking
        hands.ducking = controls.Held("down") and not hurt and not airborne and not attacking
        if controls.Down("down") and not hurt and not airborne:
            hands.duckPressed = now
        if controls.Down("up") and not hurt and now >= hands.hopTime + HOP_LENGTH - 0.05:
            hands.hopTime = now
            Sfx("hop")
            currentScene.GetSystemByClass(EffectsSystem).Dust(player.x)

        side = controls.Held("right") - controls.Held("left")
        tapped = controls.Down("right") - controls.Down("left")
        if tapped and not hurt and not hands.guarding and not hands.ducking and Judge(conductor.Nearest()[1]) != "miss":
            hands.dashSide, hands.dashUntil = tapped, now + DASH_TIME       # Steps on the beat go further
            Sfx("step", 1.0)
            currentScene.GetSystemByClass(EffectsSystem).Dust(player.x, 6)
        if now < hands.dashUntil:
            player.x += hands.dashSide * DASH * conductor.delta
            player.moving = True
        elif side and not hurt and not hands.guarding and not hands.ducking and not attacking:
            player.x += side * WALK * conductor.delta
            player.walked += side * WALK * conductor.delta
            player.moving = True
