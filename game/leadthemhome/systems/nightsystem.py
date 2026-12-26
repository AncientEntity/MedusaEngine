import math
import random

from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene
from game.leadthemhome.assets import PlaySound
from game.leadthemhome.components.seacomponents import MonsterComponent, ReefComponent, ShipComponent
from game.leadthemhome.constants import HALF_HEIGHT, HALF_WIDTH
from game.leadthemhome.prefabs.seaprefabs import SpawnShip
from game.leadthemhome.runstate import UPGRADES
from game.leadthemhome.seamath import Distance
from game.leadthemhome.systems.clocksystem import GameClock

DAWN_LENGTH = 6.5


class NightSystem(EntitySystem):
    """Runs one night: what appears and when, the weather, the tutorial hints, and dawn."""
    def __init__(self):
        super().__init__([ShipComponent, MonsterComponent, ReefComponent])
        self.elapsed = 0.0
        self.duration = None  # None for nights that don't end by themselves
        self.dawn = 0.0       # Seconds since dawn broke
        self.isDawn = False
        self.storm = False
        self.flash = 0.0      # Lightning, 0 to 1
        self.banner = None    # (title, subtitle, seconds left)
        self.hint = None      # (text, seconds left)
        self._timeline = []
        self._stormTimer = 5.0
        self._thunder = None
        self._shownHints = set()
        self._shipTimer = 2.0
        self._monsterTimer = 9.0
        self._minute = 1

    # ---------------------------------------- Setting up
    def Begin(self, scene):
        config = scene.run.Config()
        self.duration = config["duration"]
        self.storm = config.get("storm", False)
        self.PlaceReefs(scene, config["reefs"])
        if self.duration:
            self.PlanNight(config)
        if scene.run.night == 6 and not scene.run.longNight:
            scene.leviathan.Begin()
        if self.storm:
            angle = random.choice((random.uniform(-0.4, 0.4), random.uniform(2.7, 3.5)))
            scene.ships.wind = [math.cos(angle) * 2.5, math.sin(angle) * 2.5]
        name = "" if scene.run.longNight else f"NIGHT {scene.run.night}"
        self.Banner(name or config["title"].upper(), config["title"] if name else "", 3.5)
        PlaySound(scene, "horn", 0.8)

    def PlanNight(self, config):
        """Everything that will appear, as a list of (time, kind)."""
        kinds = [kind for kind, count in config["ships"].items() for i in range(count)]
        random.shuffle(kinds)
        kinds.sort(key=lambda kind: kind != "skiff" and random.random() < 0.5)  # Easier boats tend to come first
        last = self.duration - 17
        for i, kind in enumerate(kinds):
            self._timeline.append((1.5 + (last - 1.5) * i / max(1, len(kinds) - 1) + (random.uniform(-1, 1) if i else 0), kind))
        for kind, (count, start) in config["monsters"].items():
            end = self.duration - (20 if kind == "plague" else 8)
            for i in range(count):
                self._timeline.append((start + (end - start) * i / count + random.uniform(0, 2), kind))
        self._timeline.sort()

    @staticmethod
    def PlaceReefs(scene, count):
        spots = []
        for attempt in range(600):
            if len(spots) == count:
                break
            spot = [random.uniform(-168, 168), random.uniform(-82, 98)]
            fromHome = math.hypot((spot[0] - scene.home[0]) / 92, (spot[1] - scene.home[1]) / 60)
            behindTower = abs(spot[0]) < 45 and spot[1] < 0
            if fromHome > 1 and not behindTower and all(Distance(spot, other) > 58 for other in spots):
                spots.append(spot)
                assets.Instantiate("reef", scene, position=spot)

    # ---------------------------------------- Running
    def Update(self, currentScene: Scene):
        dt = GameClock.dt
        self.UpdateMessages(dt)
        self.flash = max(0, self.flash - dt * 2.2)
        if dt == 0 or not currentScene.playing and not self.isDawn:
            return
        self.elapsed += dt
        if self.isDawn:
            self.UpdateDawn(currentScene, dt)
            return
        currentScene.run.timeSurvived += dt

        while self._timeline and self._timeline[0][0] <= self.elapsed:
            self.Spawn(currentScene, self._timeline.pop(0)[1])
        if currentScene.run.longNight:
            self.UpdateLongNight(currentScene, dt)
        elif currentScene.leviathan.active:
            self.UpdateLeviathanNight(currentScene, dt)
        elif not self._timeline and not currentScene.components[ShipComponent] and self.duration - self.elapsed > 3:
            self.elapsed = self.duration - 3  # Nobody left to wait for

        if self.storm:
            self.UpdateStorm(currentScene, dt)
        if currentScene.run.night == 1 and not currentScene.run.longNight:
            self.Teach(currentScene)
        if self.duration and self.elapsed >= self.duration:
            self.BreakDawn(currentScene)

    def UpdateLongNight(self, scene, dt):
        """No timetable, just less and less time between things."""
        self._shipTimer -= dt
        self._monsterTimer -= dt
        minutes = self.elapsed / 60
        if self._shipTimer <= 0:
            self._shipTimer = max(2.4, 7.5 - minutes * 0.65) * random.uniform(0.8, 1.2)
            self.Spawn(scene, random.choices(("skiff", "steamer", "clipper"), (6, 2, 1 + minutes))[0])
        if self._monsterTimer <= 0:
            self._monsterTimer = max(0.8, 8 - minutes * 0.95) * random.uniform(0.7, 1.3)
            kinds = ["husk", "husk", "moth"]
            if minutes > 1:
                kinds += ["siren", "moth"]
            if minutes > 2:
                kinds += ["plague"]
            self.Spawn(scene, random.choice(kinds))
        if self.elapsed > self._minute * 45:
            self._minute += 1
            scene.run.Heal(1)
            offer = scene.run.Offer(1)
            if offer:
                scene.run.Take(offer[0])
                name, description = UPGRADES[offer[0]]
                self.Banner("", f"Found: {name}")
                self.Hint(description, 6)
                PlaySound(scene, "upgrade")
            self.storm = self._minute % 3 == 0

    def UpdateLeviathanNight(self, scene, dt):
        self._shipTimer -= dt
        if self._shipTimer <= 0 and scene.leviathan.phase < 4:
            self._shipTimer = random.uniform(8, 11)
            self.Spawn(scene, random.choice(("skiff", "skiff", "steamer")))
        self._monsterTimer -= dt
        if self._monsterTimer <= 0 and scene.leviathan.phase == 2:
            self._monsterTimer = random.uniform(12, 16)
            self.Spawn(scene, random.choice(("husk", "husk", "moth")))

    # ---------------------------------------- Appearing
    def Spawn(self, scene, kind):
        if kind in ("skiff", "steamer", "clipper", "plague"):
            self.SpawnShip(scene, kind)
        else:
            self.SpawnMonster(scene, kind)

    def SpawnShip(self, scene, kind):
        side = random.randrange(4)
        if side < 2:
            position = [(HALF_WIDTH + 8) * (1 if side else -1), random.uniform(-70, 95)]
        else:
            position = [random.uniform(-160, 160), (HALF_HEIGHT + 8) * (1 if side == 2 else -1)]
        # They're nearly right about where the harbour is, and nearly right isn't enough.
        angle = random.uniform(0, math.tau)
        target = [scene.home[0] + math.cos(angle) * 125, scene.home[1] + math.sin(angle) * 78]
        ship = SpawnShip(scene, kind, position, target).GetComponent(ShipComponent)
        if scene.run.Has("hull"):
            ship.hull = 1
        if kind == "plague":
            self.HintOnce("plague", "Green lantern! Burn it, or wreck it on the rocks.", 6)
        return ship

    def SpawnMonster(self, scene, kind):
        for attempt in range(40):
            if kind == "moth":
                angle = random.uniform(0, math.tau)
                position = [math.cos(angle) * 200, math.sin(angle) * 122]
            elif kind == "siren":
                position = [random.uniform(-150, 150), random.uniform(-65, 95)]
            else:
                position = [random.uniform(-175, 175), random.uniform(-85, 105)]
            clear = all(Distance(position, reef.parentEntity.position) > 22 for reef in scene.components[ReefComponent])
            others = [m for m in scene.components[MonsterComponent] if m.name == "siren"]
            if kind == "siren":
                clear = clear and all(Distance(position, m.parentEntity.position) > 90 for m in others)
            clear = clear and all(Distance(position, s.parentEntity.position) > 45 for s in scene.components[ShipComponent])
            if clear and Distance(position, scene.home) > (105 if kind == "siren" else 90) \
                    and Distance(position, scene.lamp.aim) > 45:
                break
        assets.Instantiate(kind, scene, position=position)
        if kind in ("husk", "siren"):
            scene.effects.Splash(position, 10, 20)
        if kind == "husk":
            PlaySound(scene, "groan", 0.6)
        elif kind == "siren":
            PlaySound(scene, "song", 0.5)

    # ---------------------------------------- Weather
    def UpdateStorm(self, scene, dt):
        self._stormTimer -= dt
        if self._stormTimer <= 0:
            self._stormTimer = random.uniform(8, 15)
            self.Lightning(scene)
        if self._thunder is not None:
            self._thunder -= dt
            if self._thunder <= 0:
                self._thunder = None
                PlaySound(scene, "thunder", 0.8)
                scene.effects.Shake(1.5)

    def Lightning(self, scene):
        self.flash = 1.0
        self._thunder = random.uniform(0.3, 0.9)

    # ---------------------------------------- Dawn
    def BreakDawn(self, scene):
        self.isDawn = True
        self.storm = False
        scene.playing = False
        scene.ships.homeward = True
        scene.ships.wind = [0, 0]
        scene.lamp.on = False
        self.hint = None
        PlaySound(scene, "dawn")
        self.Banner("DAWN", "", 4)

    def UpdateDawn(self, scene, dt):
        self.dawn += dt
        # The sun does the rest, a few at a time.
        for monster in scene.components[MonsterComponent][:]:
            if self.dawn > 0.6 and random.random() < dt * 2.5:
                scene.monsters.Kill(scene, monster, False)
        if self.dawn > DAWN_LENGTH and not scene.components[ShipComponent]:
            scene.NightOver()

    # ---------------------------------------- Talking to the player
    def Banner(self, title, subtitle, seconds=3.0):
        self.banner = [title, subtitle, seconds, seconds]

    def Hint(self, text, seconds=5.0):
        self.hint = [text, seconds]

    def HintOnce(self, key, text, seconds=5.0):
        if key not in self._shownHints:
            self._shownHints.add(key)
            self.Hint(text, seconds)

    def UpdateMessages(self, dt):
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        if self.hint:
            self.hint[1] -= dt
            if self.hint[1] <= 0:
                self.hint = None

    def Teach(self, scene):
        run = scene.run
        if self.elapsed > 1.8 and run.shipsHome == 0:
            self.HintOnce("lead", "Ships follow your light. Move the mouse to lead them to the lighthouse.", 12)
        if run.shipsHome >= 1:
            self.HintOnce("course", "Look away, and a ship holds its last course. Mind the rocks.", 7)
        husks = [m for m in scene.components[MonsterComponent] if m.name == "husk"]
        if husks:
            self.HintOnce("husk", "The drowned! HOLD LEFT MOUSE on them to focus the beam and burn.", 14)
        if run.burned >= 1:
            self.HintOnce("oil", "Focusing burns oil, and ships can't follow a focused beam.", 7)
