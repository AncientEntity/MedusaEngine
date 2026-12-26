from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.leadthemhome.assets import PlaySound
from game.leadthemhome.components.seacomponents import FlareComponent, MonsterComponent, ShipComponent
from game.leadthemhome.constants import HALF_HEIGHT, HALF_WIDTH
from game.leadthemhome.seamath import AngleTo, Distance, SegmentDistance
from engine.datatypes.assetmanager import assets
from game.leadthemhome.systems.clocksystem import GameClock

OIL_BURN_RATE = 20
RELIGHT_AT = 14  # A lamp that ran dry can't focus again until it has this much oil
BELL_COOLDOWN = 18
FLARE_COOLDOWN = 13


class LampSystem(EntitySystem):
    """The player: where the light points, how focused it is, the oil it burns, and the bell and flares."""
    def __init__(self):
        super().__init__([FlareComponent])
        self.aim = [60.0, 40.0]
        self.focus = 0.0        # 0 is wide and gentle, 1 is narrow and burning
        self.power = 0.0        # Overall brightness, for turning the lamp on and off
        self.on = True
        self.oil = 100.0
        self.sputtering = False
        self.burnSeconds = 0.0  # How long the beam has been burning something, for the tutorial
        self.bellTimer = 0.0
        self.flareTimer = 0.0
        self.autoAim = None     # Set to a position to take the beam away from the player
        self._waitForRelease = True  # So clicking a button doesn't also fire the beam
        self._rightWasDown = False
        self._quietMouse = 0.0

    def OnEnable(self, currentScene: Scene):
        self.oil = currentScene.run.maxOil

    @staticmethod
    def Position(scene):
        return [scene.home[0], scene.home[1] - 61]

    def Radius(self, scene):
        wide = scene.run.poolRadius
        return (wide + (wide * 0.52 - wide) * self.focus) * (0.35 + 0.65 * self.power)

    @property
    def burning(self):
        return self.focus > 0.6 and self.power > 0.5

    def Shining(self, scene, position, margin=0):
        """Is this in a light it can see by? The focused beam is too bright to see anything in."""
        if self.focus < 0.5 and self.power > 0.5 and Distance(position, self.aim) < self.Radius(scene) + margin:
            return self.aim
        for flare in scene.components[FlareComponent]:
            if Distance(position, flare.parentEntity.position) < flare.radius + margin:
                return flare.parentEntity.position
        return None

    def IgnoreHeldMouse(self):
        self._waitForRelease = True

    def Update(self, currentScene: Scene):
        dt = GameClock.dt
        if dt == 0:
            return
        self.power += ((1 if self.on else 0) - self.power) * min(1, dt * 4)

        mouse = self.autoAim or RenderingSystem.instance.worldMousePosition
        target = (max(-HALF_WIDTH, min(HALF_WIDTH, mouse[0])), max(-HALF_HEIGHT, min(HALF_HEIGHT, mouse[1])))
        speed = min(1, dt * (11 - 3 * self.focus))  # The lens is heavy
        self.aim[0] += (target[0] - self.aim[0]) * speed
        self.aim[1] += (target[1] - self.aim[1]) * speed

        held = Input.MouseButtonPressed(0)
        if not held:
            self._waitForRelease = False
        self.UpdateFocus(currentScene, held and not self._waitForRelease and currentScene.playing and self.on, dt)
        self.UpdateTools(currentScene, dt)

        for flare in currentScene.components[FlareComponent][:]:
            flare.life -= dt
            flare.radius = 24 * min(1, flare.life, (flare.maxLife - flare.life) * 5 + 0.2)
            if flare.life <= 0:
                currentScene.DeleteEntity(flare.parentEntity)

    def UpdateFocus(self, scene, wantsFocus, dt):
        run = scene.run
        if wantsFocus and not self.sputtering:
            self.oil -= OIL_BURN_RATE * dt
            if self.oil <= 0:
                self.oil = 0
                self.sputtering = True
                PlaySound(scene, "empty")
        else:
            wantsFocus = False
            self.oil = min(run.maxOil, self.oil + run.oilRegen * dt)
            if self.oil > RELIGHT_AT:
                self.sputtering = False
        self.focus += ((1 if wantsFocus else 0) - self.focus) * min(1, dt * 14)

        if self.burning:
            self.Burn(scene, dt)

    def Burn(self, scene, dt):
        lamp, radius, power = self.Position(scene), self.Radius(scene), scene.run.burnPower
        touched = False
        for monster in scene.components[MonsterComponent][:]:
            if not monster.vulnerable:
                continue
            position = monster.parentEntity.position
            if Distance(position, self.aim) < radius + monster.kind.radius:
                damage = power
            elif SegmentDistance(position, lamp, self.aim) < 3 + monster.kind.radius * 0.6:
                damage = power * 0.5  # Caught in the beam on the way
            else:
                continue
            touched = True
            scene.monsters.Damage(scene, monster, damage * dt)
        if touched:
            self.burnSeconds += dt
            scene.effects.Shake(0.5)

    def UpdateTools(self, scene, dt):
        run = scene.run
        self.bellTimer = max(0, self.bellTimer - dt)
        self.flareTimer = max(0, self.flareTimer - dt)
        if not scene.playing:
            return

        if run.Has("bell") and Input.ActionDown("bell") and self.bellTimer <= 0:
            self.bellTimer = BELL_COOLDOWN
            PlaySound(scene, "bell")
            for i in range(3):
                scene.effects.Ring(scene.home, 30 + i * 20, 260 + i * 20, (242, 234, 208), 1.6)
            for ship in scene.components[ShipComponent]:
                if ship.name != "plague":
                    ship.heading = AngleTo(ship.parentEntity.position, scene.home)
            for monster in scene.components[MonsterComponent]:
                if monster.name == "husk":
                    monster.stunned = 3.0

        rightDown = Input.MouseButtonPressed(2)
        if run.Has("flare") and rightDown and not self._rightWasDown and self.flareTimer <= 0:
            self.flareTimer = FLARE_COOLDOWN
            PlaySound(scene, "flare")
            assets.Instantiate("flare", scene, position=self.aim)
            scene.effects.Burst(self.aim, 24, ((255, 240, 200), (255, 150, 80)), 70)
        self._rightWasDown = rightDown
