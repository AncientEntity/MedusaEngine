import math
import random

from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene
from game.components.stitchcomponents import NightmareComponent, PickupComponent
from game.constants import CREAM, FINAL_HOUR, HALF_HEIGHT, HALF_WIDTH, LAVENDER, MAX_LIVES, MUSTARD
from game.hours import GetHour
from game.notions import NOTIONS, OfferNotions
from game.prefabs.uiprefabs import CreateLabel
from game.datatypes.pixelfont import WrapText


class HourSystem(EntitySystem):
    """Runs the night: announce the hour, send its nightmares, offer a notion, and on to the next.

    States: title, night, clear, choose, won, lost
    """
    def __init__(self):
        super().__init__([])
        self.state = "title"
        self._time = 0.0
        self._scene = None
        self._pending = []          # [time, kind, position], soonest first
        self._length = 1.0
        self._labels = []
        self._choices = []
        self._lesson = 0            # How far through the first hour's lesson we are

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        currentScene.loops.onLoopFinished.append(self._OnLoopFinished)

    # ------------------------------------------------------------ helpers
    def _SetState(self, state):
        self.state = state
        self._time = 0.0

    def _Say(self, text, position, size=8, color=CREAM):
        label = CreateLabel(self._scene, text, position, size, color)
        self._labels.append(label)
        return label

    def _ClearLabels(self):
        for label in self._labels:
            self._scene.DeleteEntity(label.parentEntity)
        self._labels = []

    def GetProgress(self):
        if self.state == "title":
            return 0
        if self.state != "night":
            return 1
        return min(1, self._time / (self._length + 4))

    def _BossAlive(self):
        return any(n.isBoss for n in self._scene.nightmares.GetNightmares())

    # ------------------------------------------------------------ the night
    def StartHour(self):
        scene, run = self._scene, self._scene.run
        self._SetState("title")
        self._ClearLabels()
        title, advice, spawns = GetHour(run)
        self._Say(run.hourName, (0, -58), 24, MUSTARD)
        self._Say(title, (0, -38), 8)
        for i, line in enumerate(WrapText(advice, 250)):
            self._Say(line, (0, 48 + i * 11), 8, LAVENDER)
        scene.sound.Play("bell", 0.9)
        light = min(1, (run.hour - 1) / (FINAL_HOUR - 1)) if not run.endless else 1 - min(1, abs((run.hour % 24) - 12) / 12)
        scene.quilt.SetLight(light)

        self._pending = []
        for time, kind, count, pattern in spawns:
            self._AddGroup(time, kind, count, pattern)
        self._pending.sort(key=lambda spawn: spawn[0])
        self._length = self._pending[-1][0]
        if run.hour >= 2 and (run.lives < MAX_LIVES or random.random() < 0.3):
            self._pending.append([random.uniform(8, self._length * 0.7), "fish", None])
        if run.hour >= 3:
            self._pending.append([random.uniform(10, self._length * 0.8), "yarn", None])
        self._pending.sort(key=lambda spawn: spawn[0])

    def _AddGroup(self, time, kind, count, pattern):
        base = random.uniform(0, math.tau)
        for i in range(count):
            if pattern == "top":
                position = [0, -HALF_HEIGHT - 26]
            else:
                angle = {"scatter": random.uniform(0, math.tau), "cluster": base,
                         "ring": base + math.tau * i / count, "sides": base + math.pi * i}[pattern]
                position = self._EdgePosition(angle)
                if pattern == "cluster":
                    position = [position[0] + random.uniform(-16, 16), position[1] + random.uniform(-16, 16)]
            self._pending.append([time + (i * 0.12 if pattern == "cluster" else 0), kind, position])

    @staticmethod
    def _EdgePosition(angle):
        """Where a ray from the middle leaves the screen, and a little further."""
        x, y = math.cos(angle), math.sin(angle)
        distance = min(HALF_WIDTH / max(1e-6, abs(x)), HALF_HEIGHT / max(1e-6, abs(y)))
        return [x * (distance + 13), y * (distance + 13)]

    def _Spawn(self, kind, position):
        scene = self._scene
        if kind in ("fish", "yarn"):
            angle = random.uniform(0, math.tau)
            position = [math.cos(angle) * random.uniform(75, 125), math.sin(angle) * random.uniform(42, 62)]
            assets.Instantiate(kind, scene, position=position)
            scene.fx.Ring(position, CREAM, 18)
            scene.sound.Play("pop", 0.6)
        elif kind == "sock":
            pair = [assets.Instantiate(name, scene, position=[position[0] + side, position[1] - side]).GetComponent(NightmareComponent)
                    for name, side in (("sockleft", -13), ("sockright", 13))]
            pair[0].partner, pair[1].partner = pair[1], pair[0]
        else:
            entity = assets.Instantiate(kind, scene, position=position)
            if entity.GetComponent(NightmareComponent).isBoss:
                scene.sound.Play("roar")
                scene.fx.Shake(5)

    def Update(self, currentScene : Scene):
        self._time += currentScene.dt
        getattr(self, "_Update" + self.state.capitalize())(currentScene)

        busy = self.state == "night"
        if self._BossAlive():
            currentScene.sound.SetLayers("calm", "boss")
        elif busy and currentScene.run.hour >= 2:
            currentScene.sound.SetLayers("calm", "busy")
        else:
            currentScene.sound.SetLayers("calm")

    def _UpdateTitle(self, scene):
        if self._time > 2.8:
            self._ClearLabels()
            self._SetState("night")
            if scene.run.hour == 1 and not scene.run.endless:
                self._Teach(1)

    def _UpdateNight(self, scene):
        while self._pending and self._pending[0][0] <= self._time:
            _, kind, position = self._pending.pop(0)
            self._Spawn(kind, position)
        nightmares = scene.nightmares.GetNightmares()
        # No waiting around on an empty bed.
        if self._pending and not nightmares and self._time > 1:
            wait = self._pending[0][0] - self._time
            if wait > 0.9:
                self._time += wait - 0.9
        if not self._pending and not nightmares and not scene._newComponentQueue:
            self._EndHour(scene)

    def _EndHour(self, scene):
        run = scene.run
        self._ClearLabels()
        for pickup in scene.components[PickupComponent][:]:
            pickup.timeLeft = min(pickup.timeLeft, 4)
        bonus = 50 * run.hour
        run.score += bonus
        healed = run.lives < MAX_LIVES
        run.lives += healed
        scene.fx.Popup((0, -40), f"HOUR SURVIVED +{bonus}" + (" +1 LIFE" if healed else ""), MUSTARD, 8, 1.4)
        if run.hour == FINAL_HOUR and not run.endless:
            run.won = True
            self._SetState("won")
            scene.cats.invincible = True
            scene.sound.Play("win")
            return
        self._SetState("clear")

    def _UpdateClear(self, scene):
        if self._time > 1.5:
            self._OfferNotions(scene)

    # ------------------------------------------------------------ choosing a notion
    def _OfferNotions(self, scene):
        self._SetState("choose")
        self._Say("LOOP ONE TO KEEP IT", (0, -54), 8, MUSTARD)
        for key, position in zip(OfferNotions(scene.run), ((-104, -8), (0, 44), (104, -8))):
            icon, name, description, _ = NOTIONS[key]
            entity = scene.choices.Create(scene, key, position, (14, 14), lambda key=key: self._Take(key), "icon_" + icon)
            self._choices.append(entity)
            scene.fx.Ring(position, CREAM, 20)
            self._Say(name, (position[0], position[1] + 21), 8, MUSTARD)
            for i, line in enumerate(WrapText(description, 92 if position[0] else 240)):
                self._Say(line, (position[0], position[1] + 32 + i * 9), 8)

    def _Take(self, key):
        scene, run = self._scene, self._scene.run
        if self.state != "choose":
            return
        run.notions[key] = run.notions.get(key, 0) + 1
        if key == "fish":
            run.lives = min(MAX_LIVES, run.lives + 3)
        scene.fx.Popup((0, -30), NOTIONS[key][1], MUSTARD, 16, 1.4)
        scene.sound.Play("heal", 0.8)
        for entity in self._choices:
            scene.DeleteEntity(entity)
        self._choices = []
        run.hour += 1
        self.StartHour()

    def _UpdateChoose(self, scene):
        pass

    # ------------------------------------------------------------ endings
    def Lose(self):
        if self.state in ("won", "lost"):
            return
        self._ClearLabels()
        self._SetState("lost")
        self._scene.cats.invincible = True
        self._scene.cats.forceAwake = True
        self._scene.needles.frozen = True
        self._scene.clock.Slow(2.5)
        self._scene.sound.Play("lose")

    def _UpdateLost(self, scene):
        if self._time > 1.1:
            scene.Finish()

    def _UpdateWon(self, scene):
        scene.quilt.SetLight(1 + min(1, self._time / 2)) if self._time < 2.1 else None
        if self._time > 4.6:
            scene.Finish()

    # ------------------------------------------------------------ the first lesson
    def _Teach(self, step):
        """Two lines at the start of the first hour, each staying until it has been done."""
        self._lesson = step
        self._ClearLabels()
        if step == 1:
            text = "MOVE WITH THE MOUSE OR WASD. CROSS YOUR OWN THREAD TO CLOSE A LOOP"
        elif step == 2:
            text = "THE NEEDLE SNAGS ON NIGHTMARES. CLICK OR PRESS SPACE TO DASH THROUGH"
        elif step == 3:
            text = "LOOP THE CAT TO TUCK IT IN. A BLANKET BLOCKS ONE HIT"
        else:
            return
        for i, line in enumerate(WrapText(text, 230)):
            self._Say(line, (0, 62 + i * 11), 8, CREAM if i else MUSTARD)

    def _OnLoopFinished(self, loop):
        if self.state != "night" or not self._lesson:
            return
        cat = self._scene.cats.GetCat()
        if self._lesson == 1 and loop.caught:
            self._Teach(2)
        elif self._lesson == 2 and loop.caught:
            self._Teach(3)
        elif self._lesson == 3 and cat and cat.parentEntity in loop.inside:
            self._Teach(4)
