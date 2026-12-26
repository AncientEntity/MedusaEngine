import math
import random

from engine.ecs import EntitySystem, Scene
from game.keeptime.components.restcomponent import RestComponent
from game.keeptime.components.stackcomponent import StackComponent
from game.keeptime.constants import CELL, CellCentre, GOLD, RED, WHITE
from game.keeptime.performance import LOST, PLAYING
from game.keeptime.prefabs.stageprefabs import CreateRest
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.soundsystem import SoundSystem


class RestSystem(EntitySystem):
    """Moves the rests along the path, and fills them with sound."""
    def __init__(self):
        super().__init__([RestComponent])
        self._scene = None

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._conductor = currentScene.GetSystemByClass(ConductorSystem)
        self._conductor.onPulse.append(self.OnPulse)
        self._effects = currentScene.GetSystemByClass(EffectSystem)

    def OnPulse(self, pulse):
        if self._scene.stage.phase != PLAYING:
            return
        for rest in self._scene.GetRests():
            rest.age += 1
            rest.unholdable = max(0, rest.unholdable - 1)
            if rest.held > 0:
                rest.held -= 1
                continue
            rest.timer += 1
            if rest.timer >= rest.info.steps:
                rest.timer = 0
                self.Hop(rest)
            if rest.kind == "fermata" and rest.age % 64 == 48:
                self._conductor.Hold(12)
                SoundSystem.Music("hold", 0.9)
                self._effects.Words(rest.parentEntity.position, "Hold!", RED, 26)

    def Hop(self, rest):
        rest.index += 1
        rest.sinceHop = 0.0
        if rest.index >= len(rest.path) - 1:
            self.Escape(rest)
            return
        if rest.info.steps >= 16:
            self._effects.Shake(3 if not rest.info.boss else 6)
        if rest.info.mutes:
            self.Mute(rest)

    def Mute(self, rest):
        x, y = CellCentre(*rest.path[rest.index])
        near = []
        for note in self._scene.GetNotes():
            distance = math.hypot(note.parentEntity.position[0] - x, note.parentEntity.position[1] - y)
            if distance <= rest.info.mutes * CELL and note.silencedUntil <= self._conductor.pulse:
                near.append((distance, id(note), note))
        near.sort()
        for _, _, note in near if rest.info.boss else near[:1]:
            note.silencedUntil = self._conductor.pulse + 20
            self._effects.Ring(note.parentEntity.position, 34, (90, 80, 96), True)
        if near:
            SoundSystem.Sound("mute", 0.6)

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        if stage.paused:
            return
        stepSeconds = self._conductor.StepSeconds(stage)
        for rest in currentScene.components[RestComponent][:]:
            rest.sinceHop += self.game.deltaTime / stepSeconds
            rest.flash = max(0, rest.flash - self.game.deltaTime * 9)
            entity = rest.parentEntity
            stack = entity.GetComponent(StackComponent)

            length = min(rest.info.steps * 0.8, 4)
            t = min(1, rest.sinceHop / length) if rest.index > 0 else 1
            start = CellCentre(*rest.path[max(0, rest.index - 1)])
            end = CellCentre(*rest.path[rest.index])
            smooth = t * t * (3 - 2 * t)
            entity.position[0] = start[0] + (end[0] - start[0]) * smooth
            entity.position[1] = start[1] + (end[1] - start[1]) * smooth
            stack.height = math.sin(t * math.pi) * (10 if rest.info.steps >= 16 else 16)
            stack.stack.flash = rest.flash > 0
            if rest.shieldEntity:
                rest.shieldEntity.position[:] = [entity.position[0], entity.position[1] + 1]
                rest.shieldEntity.GetComponent(StackComponent).renderer.enabled = self._conductor.column % 2 == 0

    def IsShielded(self, rest, column):
        return rest.info.offbeat and column % 2 == 0

    def HoldRest(self, rest, steps, column):
        if rest.unholdable or self.IsShielded(rest, column):
            return
        rest.held = steps // 2 if rest.info.boss else steps
        rest.unholdable = rest.held + 12

    def Hurt(self, rest, damage, color, column):
        if not rest.alive:
            return
        position = rest.parentEntity.position
        if self.IsShielded(rest, column):
            self._effects.Burst(position, WHITE, 2)
            return
        rest.health -= damage
        rest.flash = 1.0
        stack = rest.parentEntity.GetComponent(StackComponent).stack
        stack.fill = 1 - max(0, rest.health) / rest.maxHealth
        stack.fillColor = color
        self._effects.Burst(position, color, 3)
        if not rest.alive:
            self.Fill(rest, color)

    def Fill(self, rest, color):
        """It's full of sound, so it's gone."""
        stage = self._scene.stage
        position = rest.parentEntity.position
        stage.ink += rest.info.ink
        stage.filled += 1
        size = {"eighth": 0.6, "half": 1.2, "whole": 1.8, "fermata": 3.0, "pause": 5.0}.get(rest.kind, 0.9)
        self._effects.Splat(position, color, size)
        self._effects.Burst(position, color, int(12 * size))
        if rest.info.ink:
            self._effects.Words([position[0], position[1] - 34], f"+{rest.info.ink}", GOLD if rest.info.ink > 30 else color)
        SoundSystem.Sound(f"splat{random.randint(0, 2)}", 0.7)
        if rest.info.boss:
            self._conductor.heldSteps = 0
            self._effects.Shake(16)
            self._effects.Ring(position, 420, color, False, True)
            SoundSystem.Sound("applause", 0.8)
            for _ in range(10):
                angle, distance = random.uniform(0, math.tau), random.uniform(40, 260)
                self._effects.Splat([position[0] + math.cos(angle) * distance, position[1] + math.sin(angle) * distance],
                                    random.choice([(62, 124, 214), (220, 70, 66), (238, 178, 48), (58, 160, 98),
                                                   (150, 88, 200)]), random.uniform(0.8, 2.2))
        self.Remove(rest)

    def Escape(self, rest):
        stage = self._scene.stage
        lost = min(stage.lives, rest.info.lives)
        stage.lives -= lost
        self._effects.Words([rest.parentEntity.position[0], rest.parentEntity.position[1] - 60], f"-{lost}", RED, 30)
        self._effects.Shake(8)
        self._effects.Burst(rest.parentEntity.position, (60, 50, 70), 20)
        SoundSystem.Sound("leak")
        self._scene.keep.GetComponent(StackComponent).kick = 1.0
        rest.health = 0
        self.Remove(rest)
        if stage.lives <= 0 and stage.phase == PLAYING:
            stage.phase = LOST

    def Remove(self, rest):
        if rest.shieldEntity:
            self._scene.Remove(rest.shieldEntity)
        self._scene.Remove(rest.parentEntity)

    def Spawn(self, kind, path, healthScale=1.0):
        return CreateRest(self._scene, kind, path, healthScale)
