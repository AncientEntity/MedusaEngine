import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.leadthemhome.assets import Frame, PlaySound
from game.leadthemhome.components.seacomponents import MonsterComponent, ReefComponent, ShipComponent
from game.leadthemhome.constants import BONE, FOAM, HALF_HEIGHT, HALF_WIDTH
from game.leadthemhome.seamath import AngleTo, Distance, HomeDistance, Step, TurnTowards
from game.leadthemhome.systems.clocksystem import GameClock

HOME_RANGE = 1.35  # Close enough to the rock (see HomeDistance) to find the jetty without help
SIREN_RANGE = 58
WOOD = ((176, 122, 74), (107, 69, 48), (242, 234, 208), (58, 55, 76))


class ShipSystem(EntitySystem):
    """Steers ships by whatever light they can see, and decides what they run into."""
    def __init__(self):
        super().__init__([ShipComponent, ReefComponent, MonsterComponent])
        self.wind = [0.0, 0.0]
        self.homeward = False  # At dawn, everyone can see the way

    def Update(self, currentScene: Scene):
        dt = GameClock.dt
        if dt == 0:
            return
        ships = currentScene.components[ShipComponent]
        reefs = [r for r in currentScene.components[ReefComponent] if r.solid]
        for ship in ships[:]:
            entity = ship.parentEntity
            if not entity.IsAlive():
                continue
            ship.age += dt
            ship.immune -= dt
            if ship.sinking > 0 and not ship.heldBy:
                ship.sinking = max(0, ship.sinking - dt * 0.3)
            if not ship.heldBy:
                self.Steer(currentScene, ship, reefs, dt)
                self.Sail(ship, ships, dt)
            self.Animate(currentScene, ship, dt)
            self.CheckArrival(currentScene, ship, reefs)

    # ---------------------------------------- Steering
    def Steer(self, scene, ship, reefs, dt):
        position = ship.parentEntity.position
        homeDistance = HomeDistance(position, scene.home)
        light = scene.lamp.Shining(scene, position, 10)
        ship.following = light is not None
        target = None

        if self.homeward or (homeDistance < HOME_RANGE and not (ship.name == "plague" and light)):
            target = scene.home
        elif light:
            if Distance(light, position) > 5:
                target = light
        else:
            for monster in scene.components[MonsterComponent]:
                if monster.name == "siren" and not monster.lit and monster.burning <= 0 \
                        and Distance(position, monster.parentEntity.position) < SIREN_RANGE:
                    target = monster.parentEntity.position
        if target is None:
            return

        ship.heading = TurnTowards(ship.heading, AngleTo(position, target), ship.kind.turning * dt)

        # A crew that can see will lean away from a rock dead ahead, but can't save a bad line by itself.
        if ship.following and ship.name != "plague" and not self.homeward:
            for reef in reefs:
                gap = Distance(position, reef.parentEntity.position) - reef.radius
                if gap < 17:
                    toReef = AngleTo(position, reef.parentEntity.position)
                    difference = (toReef - ship.heading + math.pi) % math.tau - math.pi
                    if abs(difference) < 1.2:
                        ship.heading -= math.copysign(ship.kind.turning * 1.15 * dt, difference)

    def Sail(self, ship, ships, dt):
        position = ship.parentEntity.position
        speed = ship.kind.speed
        if self.homeward:
            speed *= 3
        elif ship.following:
            speed *= self.litSpeed
        Step(position, ship.heading, speed * dt)
        if not self.homeward:
            position[0] += self.wind[0] * dt
            position[1] += self.wind[1] * dt
        for other in ships:  # Convoys spread out rather than stack up
            if other is not ship:
                gap = Distance(position, other.parentEntity.position)
                if gap < 13:
                    away = AngleTo(other.parentEntity.position, position) if gap > 0.1 else random.uniform(0, 6)
                    Step(position, away, (13 - gap) * 1.6 * dt)

    litSpeed = 1.3

    # ---------------------------------------- What happens to them
    def CheckArrival(self, scene, ship, reefs):
        position = ship.parentEntity.position
        if HomeDistance(position, scene.home) < 1.0:
            scene.ShipHome(ship)
            return

        if ship.sinking >= 1:
            scene.effects.Splash(position, 20, 34)
            scene.ShipLost(ship, "dragged under")
            return

        inside = abs(position[0]) < HALF_WIDTH - 2 and abs(position[1]) < HALF_HEIGHT - 2
        if inside:
            ship.entered = True
        elif ship.entered and (abs(position[0]) > HALF_WIDTH + 12 or abs(position[1]) > HALF_HEIGHT + 12):
            scene.ShipLost(ship, "lost at sea")
            return

        if self.homeward or ship.immune > 0:
            return
        for reef in reefs:
            if Distance(position, reef.parentEntity.position) < reef.radius + 3:
                self.HitReef(scene, ship, reef)
                return

    def HitReef(self, scene, ship, reef):
        position = ship.parentEntity.position
        scene.effects.Shake(4)
        scene.effects.Burst(position, 22, WOOD, 45, 1.0, 30, False, 3, 25)
        scene.effects.Splash(position, 16, 30)
        PlaySound(scene, "wreck", 0.9)
        if ship.hull > 0:
            ship.hull -= 1
            ship.immune = 2.0
            ship.heading = AngleTo(reef.parentEntity.position, position)
            scene.effects.Label(position, "the hull holds", BONE)
            return
        GameClock.Freeze(0.05)
        scene.ShipLost(ship, "wrecked")

    # ---------------------------------------- Looks
    def Animate(self, scene, ship, dt):
        entity = ship.parentEntity
        renderer = entity.GetComponent(SpriteRenderer)
        monster = entity.GetComponent(MonsterComponent)
        flash = None
        if monster and monster.burning > 0 and int(monster.burning * 30) % 2 == 0:
            flash = (255, 236, 190)
        renderer.sprite = Frame(ship.kind.sprite, math.cos(ship.heading) < 0, flash)
        shudder = math.sin(ship.age * 40) * 1.2 if ship.heldBy else 0
        renderer.offset = [shudder, round(math.sin(ship.age * 2.2 + ship.bob) * 1.2) - 5 + ship.sinking * 7]

        ship.wakeTimer -= dt
        if ship.wakeTimer <= 0:
            ship.wakeTimer = 0.4 if self.homeward else 0.16 if ship.following else 0.24
            x = entity.position[0] - math.cos(ship.heading) * 9 + random.uniform(-1, 1)
            y = entity.position[1] - math.sin(ship.heading) * 5 + 3 + random.uniform(-1, 1)
            scene.effects.Particle((x, y), (0, random.uniform(-1, 1)), 1.5, (BONE, FOAM, (63, 107, 125)), 1)
