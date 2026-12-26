import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene
from game.leadthemhome.assets import Frame, PlaySound
from game.leadthemhome.components.seacomponents import MonsterComponent, ReefComponent
from game.leadthemhome.constants import BLOOD
from game.leadthemhome.seamath import Distance
from game.leadthemhome.systems.clocksystem import GameClock

EYES = 6
WAITING, RISING, EYES_OPEN, HEART, DEAD = range(5)


class _Eye:
    def __init__(self, monster, delay):
        self.monster = monster
        self.timer = delay      # Until it opens, or closes
        self.open = False
        self.openness = 0.0
        self.shots = 0


class LeviathanSystem(EntitySystem):
    """The last night. It lies in a ring around the rock: six eyes to put out, and then the big one."""
    def __init__(self):
        super().__init__([MonsterComponent, ReefComponent])
        self.active = False
        self.phase = WAITING
        self.timer = 6.0
        self.eyes = []
        self.tentacles = []
        self.heartAngle = 0.0
        self.body = 0.0  # How far its shadow has risen, for AtmosphereSystem

    def Begin(self):
        self.active = True

    @property
    def health(self):
        """0 to 1 for the bar on the HUD, or None when there's nothing to show."""
        if self.phase == EYES_OPEN:
            return 0.4 + 0.6 * sum(max(0, eye.monster.health) for eye in self.eyes) / (EYES * self.eyes[0].monster.kind.health)
        if self.phase == HEART:
            return 0.4 * max(0, self.eyes[0].monster.health) / self.eyes[0].monster.kind.health
        return None

    def Update(self, currentScene: Scene):
        dt = GameClock.dt
        if dt == 0 or not self.active:
            return
        self.timer -= dt
        if self.phase in (RISING, EYES_OPEN, HEART):
            self.body = min(1, self.body + dt / 4)
            self.Tentacles(currentScene, dt)
        elif self.phase == DEAD:
            self.body = max(0, self.body - dt / 5)

        if self.phase == WAITING and self.timer <= 0:
            self.phase, self.timer = RISING, 4.5
            PlaySound(currentScene, "roar")
            currentScene.effects.Shake(7)
            currentScene.night.Lightning(currentScene)
            currentScene.night.Banner("IT IS HERE", "")
        elif self.phase == RISING:
            currentScene.effects.Shake(2)
            if self.timer <= 0:
                self.SpawnEyes(currentScene)
        elif self.phase == EYES_OPEN:
            for eye in self.eyes:
                self.UpdateEye(currentScene, eye, dt, 5.5, 3)
            if all(eye.monster.health <= 0 for eye in self.eyes):
                self.SpawnHeart(currentScene)
        elif self.phase == HEART:
            self.UpdateHeart(currentScene, dt)

    # ---------------------------------------- Eyes
    def SpawnEyes(self, scene):
        self.phase = EYES_OPEN
        for i in range(EYES):
            angle = (i + 0.5) / EYES * math.tau
            position = [scene.home[0] + math.cos(angle) * 142, scene.home[1] - 6 + math.sin(angle) * 84]
            entity = assets.Instantiate("eye", scene, position=position)
            monster = entity.GetComponent(MonsterComponent)
            monster.vulnerable = False
            # Opposite eyes take turns, so there are never many open at once.
            self.eyes.append(_Eye(monster, 1.0 + (i * 2 % EYES) * 2.6 + (i // 3) * 1.3))
            scene.effects.Splash(position, 20, 40)

    def UpdateEye(self, scene, eye, dt, openTime, closedTime):
        monster = eye.monster
        if monster.health <= 0:
            return
        if monster.burning <= 0:  # Can't look away while it's burning
            eye.timer -= dt
        if eye.timer <= 0:
            if eye.open:
                self.Spit(scene, monster.parentEntity.position)
                eye.shots += 1
                remaining = sum(other.monster.health > 0 for other in self.eyes)
                eye.timer = closedTime + remaining * 1.1 + random.uniform(0, 1.5)
            else:
                eye.timer = openTime
            eye.open = not eye.open
        eye.openness += ((1 if eye.open else 0) - eye.openness) * min(1, dt * 7)
        monster.vulnerable = eye.openness > 0.35
        self.LookEye(monster, eye.openness, "eye")

    @staticmethod
    def LookEye(monster, openness, name):
        frame = 0 if openness < 0.15 else 1 if openness < 0.45 else 2 if openness < 0.8 else 3
        flash = (255, 236, 190) if monster.burning > 0 and int(monster.burning * 30) % 2 == 0 else None
        renderer = monster.parentEntity.GetComponent(SpriteRenderer)
        renderer.sprite = Frame(f"{name}_{frame}", False, flash)
        renderer.offset = [math.sin(monster.age * 50) if monster.burning > 0 else 0, round(math.sin(monster.age * 1.3) * 2)]

    def Spit(self, scene, position):
        assets.Instantiate("spit", scene, position=position)
        PlaySound(scene, "groan", 0.9)
        scene.effects.Burst(position, 14, ((143, 209, 106), (63, 111, 74)), 45)

    # ---------------------------------------- The big one
    def SpawnHeart(self, scene):
        self.phase = HEART
        self.heartAngle = -math.pi / 2 + 1.0
        entity = assets.Instantiate("heart", scene, position=self.HeartPosition(scene))
        monster = entity.GetComponent(MonsterComponent)
        monster.vulnerable = False
        self.eyes = [_Eye(monster, 3.0)]
        PlaySound(scene, "roar")
        scene.effects.Shake(7)
        scene.night.Lightning(scene)
        scene.night.Banner("", "It opens its last eye.")
        scene.effects.Splash(entity.position, 40, 70)

    def HeartPosition(self, scene):
        return [scene.home[0] + math.cos(self.heartAngle) * 118, scene.home[1] - 4 + math.sin(self.heartAngle) * 70]

    def UpdateHeart(self, scene, dt):
        eye = self.eyes[0]
        monster = eye.monster
        if monster.health <= 0:
            return
        slow = 0.35 if monster.burning > 0 else 1
        self.heartAngle += dt * 0.17 * slow
        monster.parentEntity.position[:] = self.HeartPosition(scene)
        eye.timer -= dt
        if eye.open and eye.shots < 2 and eye.timer < (4.5, 1.5)[eye.shots]:
            eye.shots += 1
            self.Spit(scene, monster.parentEntity.position)
        if eye.timer <= 0:
            eye.open = not eye.open
            eye.timer = 7.5 if eye.open else 3.0
            eye.shots = 0
            if not eye.open:
                for i in range(2):
                    scene.night.SpawnMonster(scene, "husk")
        eye.openness += ((1 if eye.open else 0) - eye.openness) * min(1, dt * 6)
        monster.vulnerable = eye.openness > 0.35
        self.LookEye(monster, eye.openness, "heart")

    def Die(self, scene):
        self.phase = DEAD
        PlaySound(scene, "roar")
        scene.effects.Shake(7)
        GameClock.Freeze(0.35)
        for i in range(5):
            scene.effects.Ring(scene.home, 40, 150 + i * 40, BLOOD if i % 2 else (255, 211, 122), 1.0 + i * 0.35)
        for tentacle in self.tentacles:
            scene.effects.Splash(tentacle["entity"].position, 16, 30)
            scene.DeleteEntity(tentacle["entity"])
        self.tentacles = []

    # ---------------------------------------- Tentacles: rocks that come and go
    def Tentacles(self, scene, dt):
        wanted = 2 if self.phase == EYES_OPEN else 3 if self.phase == HEART else 0
        if len(self.tentacles) < wanted and random.random() < dt * 0.5:
            for attempt in range(20):
                position = [random.uniform(-150, 150), random.uniform(-70, 95)]
                if Distance(position, scene.home) > 88 and all(
                        Distance(position, reef.parentEntity.position) > 40 for reef in scene.components[ReefComponent]):
                    entity = assets.Instantiate("tentacle", scene, position=position)
                    self.tentacles.append({"entity": entity, "age": 0.0, "life": random.uniform(9, 13)})
                    break
        for tentacle in self.tentacles[:]:
            tentacle["age"] += dt
            age, life, entity = tentacle["age"], tentacle["life"], tentacle["entity"]
            reef, renderer = entity.GetComponent(ReefComponent), entity.GetComponent(SpriteRenderer)
            # Bubbles first, so that there's time to steer away.
            renderer.enabled = 1.8 < age
            reef.solid = 2.0 < age < life
            if age < 1.8 and random.random() < dt * 20:
                spot = (entity.position[0] + random.uniform(-7, 7), entity.position[1] + random.uniform(-4, 4))
                scene.effects.Particle(spot, (0, -5), 0.6, ((242, 234, 208), (127, 166, 163)), 2, glowing=True)
            if age - dt < 1.8 <= age:
                scene.effects.Splash(entity.position, 18, 35)
            renderer.sprite = Frame(f"tentacle_{int(age * 5) % 4}")
            if age > life:
                scene.effects.Splash(entity.position, 14, 25)
                scene.DeleteEntity(entity)
                self.tentacles.remove(tentacle)
