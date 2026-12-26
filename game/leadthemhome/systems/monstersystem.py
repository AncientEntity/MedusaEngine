import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.leadthemhome.assets import Frame, PlaySound
from game.leadthemhome.components.seacomponents import FlareComponent, MonsterComponent, ShipComponent
from game.leadthemhome.constants import BLOOD, FOAM, LAMP, LILAC, SICK, TEAL
from game.leadthemhome.seamath import AngleTo, Distance, HomeDistance, Step
from game.leadthemhome.systems.clocksystem import GameClock

FIRE = ((255, 250, 225), (255, 211, 122), (232, 137, 74), (181, 51, 58), (58, 55, 76))
SINK_TIME = 4.5  # How long a husk needs to drag a ship under
SALT_COOLDOWN = 14


class MonsterSystem(EntitySystem):
    """How everything that isn't a boat behaves. The leviathan's eyes are run by LeviathanSystem, but burn here."""
    def __init__(self):
        super().__init__([MonsterComponent, ShipComponent, FlareComponent])
        self.saltTimer = 0.0
        self._sparkTimer = 0.0

    def Update(self, currentScene: Scene):
        dt = GameClock.dt
        if dt == 0:
            return
        self.saltTimer = max(0, self.saltTimer - dt)
        for monster in currentScene.components[MonsterComponent][:]:
            if not monster.parentEntity.IsAlive():
                continue
            monster.age += dt
            monster.burning = max(0, monster.burning - dt)
            monster.stunned = max(0, monster.stunned - dt)
            monster.lit = currentScene.lamp.Shining(currentScene, monster.parentEntity.position, 2) is not None
            if monster.name == "husk":
                self.Husk(currentScene, monster, dt)
            elif monster.name == "moth":
                self.Moth(currentScene, monster, dt)
            elif monster.name == "siren":
                self.Siren(currentScene, monster, dt)
            elif monster.name == "spit":
                self.Spit(currentScene, monster, dt)

    # ---------------------------------------- Burning
    def Damage(self, scene, monster, amount):
        """amount is in seconds of focused beam."""
        if not monster.parentEntity.IsAlive():
            return
        monster.health -= amount
        monster.burning = 0.12
        position = monster.parentEntity.position
        self._sparkTimer -= GameClock.dt
        if self._sparkTimer <= 0:
            self._sparkTimer = 0.02
            spread = monster.kind.radius
            scene.effects.Particle((position[0] + random.uniform(-spread, spread), position[1] + random.uniform(-spread, spread * 0.5)),
                                   (random.uniform(-12, 12), random.uniform(-50, -15)), random.uniform(0.3, 0.8), FIRE,
                                   random.randint(1, 3), -20, 1.5, True)
        if monster.health <= 0:
            self.Kill(scene, monster)

    def Kill(self, scene, monster, scored=True):
        entity, position = monster.parentEntity, monster.parentEntity.position
        self.Release(monster)
        scene.DeleteEntity(entity)
        big = monster.kind.score >= 60
        scene.effects.Burst(position, 34 if big else 18, FIRE, 75 if big else 50, 0.9, -15, True, 3, 20)
        scene.effects.Ring(position, 2, 26 if big else 15, LAMP, 0.4)
        scene.effects.Shake(3 if big else 1.5)
        PlaySound(scene, "shriek" if monster.name in ("siren", "eye", "heart", "plague") else "hiss", 0.8)
        GameClock.Freeze(0.06 if big else 0.03)
        if not scored:
            return
        scene.MonsterBurned(monster)
        if scene.run.Has("ember"):
            scene.effects.Ring(position, 4, 40, BLOOD, 0.35)
            for other in scene.components[MonsterComponent][:]:
                if other.vulnerable and other.parentEntity.IsAlive() \
                        and Distance(position, other.parentEntity.position) < 40:
                    self.Damage(scene, other, 0.5)

    @staticmethod
    def Release(monster):
        if monster.victim:
            monster.victim.heldBy = None
            monster.victim = None

    def HitLighthouse(self, scene, monster):
        """Returns False if the salt stopped it."""
        position = monster.parentEntity.position
        if scene.run.Has("salt") and self.saltTimer <= 0:
            self.saltTimer = SALT_COOLDOWN
            scene.effects.Label(position, "salt ward", FOAM)
            scene.effects.Ring(scene.home, 30, 62, (242, 234, 208), 0.6)
            self.Kill(scene, monster)
            return False
        self.Kill(scene, monster, False)
        scene.Hurt(1, position, "the lamp is hit")
        return True

    def Look(self, monster, name, flipped=False, offset=(0, 0)):
        renderer = monster.parentEntity.GetComponent(SpriteRenderer)
        flash = (255, 236, 190) if monster.burning > 0 and int(monster.burning * 30) % 2 == 0 else None
        renderer.sprite = Frame(name, flipped, flash)
        renderer.offset = list(offset)

    # ---------------------------------------- Behaviours
    def Husk(self, scene, monster, dt):
        """Swims at the nearest boat and drags it under. Can't move in the light."""
        position = monster.parentEntity.position
        stopped = monster.lit or monster.stunned > 0 or monster.burning > 0

        if monster.victim:
            if not monster.victim.parentEntity.IsAlive():
                monster.victim = None
            else:
                shipPosition = monster.victim.parentEntity.position
                position[0], position[1] = shipPosition[0] + monster.orbit * 8, shipPosition[1] + 3
                if not stopped:
                    monster.victim.sinking += dt / SINK_TIME
                self.Look(monster, f"husk_{int(monster.age * 7) % 2}", monster.orbit > 0)
                if random.random() < dt * 8:
                    scene.effects.Splash(shipPosition, 2, 14)
                return

        target, nearest = scene.home, Distance(position, scene.home) * 1.3
        for ship in scene.components[ShipComponent]:
            if ship.name != "plague" and not ship.heldBy and ship.entered and ship.parentEntity.IsAlive():
                distance = Distance(position, ship.parentEntity.position)
                if distance < nearest:
                    target, nearest = ship, distance
                if distance < 9 and not stopped:
                    monster.victim = ship
                    ship.heldBy = monster
                    PlaySound(scene, "grab", 0.8)
                    scene.effects.Splash(ship.parentEntity.position, 12, 26)
                    scene.effects.Label(ship.parentEntity.position, "!", BLOOD, 16)
                    return
        targetPosition = target if target is scene.home else target.parentEntity.position
        if not stopped:
            Step(position, AngleTo(position, targetPosition), monster.kind.speed * scene.monsterSpeed * dt)
            if random.random() < dt * 3:
                scene.effects.Particle((position[0], position[1] + 5), (0, 0), 1.0, (FOAM, TEAL), 1)
        cower = math.sin(monster.age * 50) if stopped else 0
        self.Look(monster, "husk_1" if stopped else f"husk_{int(monster.age * 3) % 2}", targetPosition[0] < position[0],
                  (cower, round(math.sin(monster.age * 3)) - 1))
        if HomeDistance(position, scene.home) < 1:
            self.HitLighthouse(scene, monster)

    def Moth(self, scene, monster, dt):
        """Harmless in the dark. Once the light touches it, it goes for the lamp."""
        position = monster.parentEntity.position
        lamp = scene.lamp.Position(scene)
        flare = next((f.parentEntity.position for f in scene.components[FlareComponent]
                      if Distance(position, f.parentEntity.position) < 80), None)
        if flare:  # Rather a near light than a big one
            angle = AngleTo(position, flare) + 0.9 * monster.orbit
            Step(position, angle, 38 * dt)
        elif monster.angry:
            angle = math.atan2(lamp[1] - position[1], lamp[0] - position[0]) + math.sin(monster.age * 7) * 0.5
            if monster.burning <= 0:
                position[0] += math.cos(angle) * 46 * scene.monsterSpeed * dt
                position[1] += math.sin(angle) * 46 * scene.monsterSpeed * dt
            if math.hypot(position[0] - lamp[0], position[1] - lamp[1]) < 8:
                self.HitLighthouse(scene, monster)
                return
        else:
            # Circles the rock, a little closer all the time, until it's well inside where the light has to go.
            outward = AngleTo(scene.home, position)
            inward = 0.25 if Distance(position, scene.home) > 85 else -0.2
            angle = outward + monster.orbit * (math.pi / 2 + inward) + math.sin(monster.age * 2) * 0.6
            Step(position, angle, monster.kind.speed * dt)
            if monster.lit:
                monster.angry = True
                PlaySound(scene, "moth", 0.9)
                scene.effects.Label(position, "!", LILAC, 16)
        speed = 14 if monster.angry else 7
        self.Look(monster, ("moth_0", "moth_1", "moth_2", "moth_1")[int(monster.age * speed) % 4], False,
                  (0, round(math.sin(monster.age * 4) * 2) - 6))

    def Siren(self, scene, monster, dt):
        """Pretends to be a light. Boats that reach it don't come back."""
        position = monster.parentEntity.position
        exposed = monster.lit or monster.burning > 0
        monster.songTimer -= dt
        if monster.songTimer <= 0 and not exposed:
            monster.songTimer = random.uniform(5, 7)
            PlaySound(scene, "song", 0.5)
        if not exposed and int(monster.age * 2) != int((monster.age - dt) * 2):
            scene.effects.Ring(position, 6, 46, (150, 110, 70), 1.6)
        self.Look(monster, "siren_1" if exposed else "siren_0", False,
                  (math.sin(monster.age * 45) if exposed else 0, round(math.sin(monster.age * 1.7)) - 5))
        if exposed:
            return
        for ship in scene.components[ShipComponent][:]:
            if ship.parentEntity.IsAlive() and ship.name != "plague" and Distance(position, ship.parentEntity.position) < 10:
                self.Look(monster, "siren_1")
                scene.effects.Splash(ship.parentEntity.position, 24, 40)
                PlaySound(scene, "grab")
                scene.ShipLost(ship, "taken by the siren")

    def Spit(self, scene, monster, dt):
        """What the leviathan throws at the lamp."""
        position, lamp = monster.parentEntity.position, scene.lamp.Position(scene)
        if monster.burning <= 0:
            angle = math.atan2(lamp[1] - position[1], lamp[0] - position[0])
            position[0] += math.cos(angle) * monster.kind.speed * dt
            position[1] += math.sin(angle) * monster.kind.speed * dt
        if random.random() < dt * 25:
            scene.effects.Particle(position, (random.uniform(-6, 6), random.uniform(-6, 6)), 0.7, (SICK, (63, 111, 74)), 2, 20, 1, True)
        self.Look(monster, "spit_0", int(monster.age * 6) % 2 == 0)
        if math.hypot(position[0] - lamp[0], position[1] - lamp[1]) < 9:
            self.HitLighthouse(scene, monster)
