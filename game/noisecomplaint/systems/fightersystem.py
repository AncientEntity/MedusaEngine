"""Moves both fighters and picks the drawing that matches what they are doing."""
import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.noisecomplaint.components.fighter import FighterComponent, OpponentComponent, PlayerComponent
from game.noisecomplaint.components.match import GRAB, HIGH
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.systems.combatsystem import HOP_LENGTH

EDGE = 196
FLOOR = 72              # World y of the floor
MIN_GAP = 48
IDLE = ("idle2", "idle1", "idle0", "idle3")


class FighterSystem(EntitySystem):
    def __init__(self):
        super().__init__([FighterComponent])

    def Update(self, currentScene: Scene):
        match, player, enemy = currentScene.match, currentScene.player, currentScene.enemy
        dt = conductor.delta if conductor.playing else min(conductor.realDelta, 0.05)
        if match.paused:
            return
        for fighter in (player, enemy):
            if abs(fighter.velocity) > 4:
                fighter.x += fighter.velocity * dt
                fighter.velocity *= math.exp(-9 * dt)
            if fighter.result == "ko" and abs(fighter.x) > 160:     # Lying down takes up more room
                fighter.x -= math.copysign(min(130 * dt, abs(fighter.x) - 160), fighter.x)
            fighter.x = max(-EDGE, min(EDGE, fighter.x))
            fighter.shownHp += (fighter.hp - fighter.shownHp) * min(1, dt * 5)
        overlap = MIN_GAP - (enemy.x - player.x)
        if overlap > 0 and not player.result:
            player.x -= overlap / 2
            enemy.x += overlap / 2
            if player.x < -EDGE:
                enemy.x += -EDGE - player.x
                player.x = -EDGE
            elif enemy.x > EDGE:
                player.x -= enemy.x - EDGE
                enemy.x = EDGE

        hands = currentScene.hands
        hop = (conductor.time - hands.hopTime) / HOP_LENGTH
        player.height = 34 * 4 * hop * (1 - hop) if 0 < hop < 1 else 0
        self.Show(player, self.PlayerPose(player, hands))
        self.Show(enemy, self.EnemyPose(enemy, currentScene.foe, match))

    def Show(self, fighter, pose):
        now = conductor.time
        renderer = fighter.parentEntity.GetComponent(SpriteRenderer)
        renderer.sprite = fighter.sprites.Get(pose, fighter.facing, fighter.flashColor if now < fighter.flashUntil else None)
        offset = fighter.sprites.Offset(fighter.facing)
        rattle = random.choice((-2, 2)) if now < fighter.rattleUntil else 0
        renderer.offset = [offset[0] + rattle, offset[1] - fighter.height]

    def Common(self, fighter):
        now = conductor.time
        if fighter.result == "ko":
            return "ko0" if conductor.playing and now - fighter.resultTime < 0.14 else "ko1"
        if fighter.result == "win":
            return "win0" if conductor.beat % 1 < 0.5 or not conductor.playing else "win1"
        if now < fighter.hurtUntil:
            return "hurtL" if fighter.hurtLow else "hurtH"
        if now < fighter.poseUntil:
            return fighter.pose
        return None

    def Loop(self, fighter):
        if fighter.moving:
            return f"walk{int(fighter.walked / 11) % 4}"
        return IDLE[int(conductor.beat % 1 * 4)]        # Lowest on the beat

    def PlayerPose(self, fighter, hands):
        pose = self.Common(fighter)
        if pose:
            return pose
        now = conductor.time
        if hands.attack:
            start, kind, fist = hands.attack
            age = now - start
            if kind == "P" and age < 0.17:
                return f"punch{'AB'[fist]}{0 if age < 0.1 else 1}"
            if kind == "K" and age < 0.28:
                return "kick0" if age < 0.03 else "kick1" if age < 0.2 else "kick2"
        if fighter.height > 0:
            return "hop"
        if hands.ducking:
            return "duck"
        if hands.guarding:
            return "guard"
        return self.Loop(fighter)

    def EnemyPose(self, fighter, foe, match):
        pose = self.Common(fighter)
        tick = conductor.tick
        sway = int(conductor.beat % 2)
        if match.super and match.phase == "fight" and not (pose and pose.startswith("hurt")):
            return f"dizzy{sway}"
        attack = min((a for a in match.attacks if a.result != "cancelled" and a.tick - a.windup <= tick < a.tick + 0.7),
                     key=lambda a: abs(a.tick - tick), default=None) if match.phase == "fight" else None
        if attack and attack.result != "counter" and fighter.result is None and (not pose or attack.kind != GRAB):
            letter = "W" if attack.thrown else {"high": "H", "low": "L", "grab": "G"}[attack.kind]
            return ("strike" if tick >= attack.tick - 0.22 else "wind") + letter
        if pose:
            return pose
        if match.phase == "fight":
            opening = match.OpeningAt(tick)
            if opening:
                return f"dizzy{sway}" if opening.dizzy else f"tired{sway}"
            if foe.stance:
                return "guardHigh" if foe.stance == "high" else "guardLow"
        return self.Loop(fighter)
