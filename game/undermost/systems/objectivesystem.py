"""Tells the player what to do next, explains things the first time they show up, and runs the three seals."""
import random

from engine.ecs import EntitySystem
from game.undermost.assets import Art, GOLD, RED
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import *
from game.undermost.sound import Sound

HINTS = {
    "gas": "Firedamp! Get clear before it blows.",
    "seegas": "Green pockets are firedamp. Dig one and it explodes: a quick way through, away from your town.",
    "boulder": "Boulders drop when you dig out what is under them. They crack buildings.",
    "water": "Trapped water! Dig it a way down: magma it reaches will crust over and stop.",
    "pod": "A lost miners' capsule! Touch it to bring them home.",
    "hard": "This rock is too hard for your drill. Staff more Forges.",
    "homeless": "Someone has no bed! Build a Burrow before they give up and leave.",
    "nofood": "No spare food, so your town has stopped growing. Build a Cap Farm.",
    "nobeds": "Every bed is taken. Build a Burrow and new hands will come.",
    "nostaff": "A building with a ? has too few hands to run.",
    "salvage": "The magma is near your lowest building. Point at it and hold X to salvage it first.",
}
DOOR_TIME = 2.4


class Step:
    def __init__(self, text, done, progress=None):
        self.text, self.done, self.progress = text, done, progress


class ObjectiveSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.steps = []
        self.index = 0
        self.doneFlash = 0.0
        self.scanTimer = 0.0
        self.sealTimer = 0.0    # Seconds until the seal may complain again
        self.opening = None     # Seconds since the door began to open
        self.boonWait = None
        self.awakeTimer = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        run, city = currentScene.run, currentScene.city
        currentScene.CreateEntity("Doors", [0, 0], [CanvasRenderer(self.DrawDoors, DRAW_BUILDING - 1)])
        def Count(kind):
            return sum(1 for b in city.buildings if b.kind == kind)
        self.steps = [
            Step("Aim with the mouse and hold LEFT CLICK to dig. Gather 18 stone.", lambda: run.stone >= 18 or Count("house") > 1, lambda: f"{min(18, run.stone)}/18"),
            Step("Press 2 and click beside your Burrow. Burrows that touch sleep more.", lambda: Count("house") > 1),
            Step("Dig up! Hold W for steam. Place Scaffold (1) and climb it with W.", lambda: run.scaffolds >= 3, lambda: f"{min(3, run.scaffolds)}/3"),
            Step("Dig out orange iron near the roof.", lambda: run.iron >= 8 or Count("forge") > 0, lambda: f"{min(8, run.iron)}/8"),
            Step("Build a Forge (4) on flat ground. While staffed it hardens your drill.", lambda: Count("forge") > 0),
            Step("Grow the town. New hands come while there are free beds and food.", lambda: len(city.citizens) >= 8, lambda: f"{len(city.citizens)}/8"),
            Step("You can only build where it is lit. Hang a Lantern (6) higher up.", lambda: Count("lantern") > 0 or run.stage > 0),
        ]
        for i, name in enumerate(("first", "second", "last")):
            self.steps.append(Step(f"Reach the {name} seal with {SEAL_HANDS[i]} hands. They will raise it.",
                                   lambda i=i: run.stage > i, lambda i=i: f"{len(city.citizens)}/{SEAL_HANDS[i]} hands"))

    def Current(self):
        return self.steps[self.index] if self.index < len(self.steps) else None

    def Update(self, currentScene):
        dt = currentScene.dt
        if not dt:
            return
        run = currentScene.run
        run.time += dt
        self.doneFlash = max(0.0, self.doneFlash - dt)
        step = self.Current()
        if step and step.done():
            self.index += 1
            self.doneFlash = 1.0
            Sound.Play("goal", 0.7)

        # The magma waits until the player has the basics
        if not currentScene.magmaAwake:
            self.awakeTimer += dt
            if self.index >= 3 or self.awakeTimer > 100:
                currentScene.magmaAwake = True
                currentScene.Toast("Far below, the Kiln wakes. The magma is rising.", RED)
                Sound.Play("rumble", 1.0)
                currentScene.fx.Shake(7)

        self.scanTimer -= dt
        if self.scanTimer <= 0:
            self.scanTimer = 0.4
            self.Scan(currentScene)
        self.Seals(currentScene, dt)

    def Scan(self, currentScene):
        world, city = currentScene.world, currentScene.city
        px, py = (int(v // TILE) for v in currentScene.player.position)
        for x, y in world.pods[:]:
            if abs(x + 0.5 - px) <= 2.1 and abs(y + 0.5 - py) <= 2.1 and self.Exposed(world, x, y):
                self.Rescue(currentScene, x, y)
        if len(currentScene.toasts) > 0:
            return
        found = {GAS: "seegas", BOULDER: "boulder", WATER: "water"}
        for y in range(py - 5, py + 5):
            for x in range(px - 6, px + 7):
                name = found.get(world.Get(x, y))
                if name and name not in currentScene.hintsSeen:
                    currentScene.Hint(name)
                    return
        if world.pods and min(abs(x - px) + abs(y - py) for x, y in world.pods) < 8:
            currentScene.Hint("pod")
        hands = len(city.citizens)
        if self.index >= 5:
            if hands >= city.food and city.beds > hands:
                currentScene.Hint("nofood")
            elif hands >= city.beds:
                currentScene.Hint("nobeds")
        if any(not b.staffed and not b.broken for b in city.buildings):
            currentScene.Hint("nostaff")
        if any((b.y + 2) * TILE + 56 > currentScene.magmaY and b.kind != "lantern" for b in city.buildings):
            currentScene.Hint("salvage")

    @staticmethod
    def Exposed(world, x, y):
        return any(not world.Solid(cx, cy) for cx, cy in ((x - 1, y), (x - 1, y + 1), (x + 2, y), (x + 2, y + 1), (x, y - 1), (x + 1, y - 1), (x, y + 2), (x + 1, y + 2)))

    def Rescue(self, currentScene, x, y):
        world = currentScene.world
        world.pods.remove((x, y))
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            world.Set(x + dx, y + dy, AIR)
        cx, cy = x * TILE + 16, y * TILE + 16
        for i in range(2):
            currentScene.city.AddCitizen(cx - 5 + i * 10, cy + 6)
        currentScene.fx.Sparks(cx, cy, 24)
        currentScene.fx.Popup(cx, cy - 18, "+2 hands", GOLD)
        currentScene.Toast("Two lost miners join your town!", GOLD)
        currentScene.run.rescued += 2
        Sound.Play("chest", 0.9)

    # ---------------------------------------------------------------- seals
    def Seals(self, currentScene, dt):
        run = currentScene.run
        self.sealTimer = max(0.0, self.sealTimer - dt)
        if self.boonWait is not None:
            self.boonWait -= dt
            if self.boonWait <= 0:
                self.boonWait = None
                currentScene.OfferBoons()
        if self.opening is not None:
            self.opening += dt
            currentScene.fx.Shake(2.5)
            row = SEAL_ROWS[run.stage]
            if random.random() < dt * 20:
                currentScene.fx.Rock(random.uniform(DOOR_LEFT, DOOR_RIGHT + 1) * TILE, (row + 2) * TILE, 1, 2)
            if self.opening >= DOOR_TIME:
                self.opening = None
                run.stage += 1
                currentScene.stall = max(currentScene.stall, 14.0)
                currentScene.fx.Shake(6)
                if run.stage >= 3:
                    currentScene.Win()
                else:
                    currentScene.Banner(STRATA_NAMES[run.stage], "The rock here is harder. The magma will sleep a moment.")
                    self.boonWait = 1.0
            return
        if run.stage >= 3:
            return
        row = SEAL_ROWS[run.stage]
        px, py = currentScene.player.position
        if currentScene.playerSystem.player.dead <= 0 and py - (row + 2) * TILE < 22:
            if len(currentScene.city.citizens) >= SEAL_HANDS[run.stage]:
                self.OpenSeal(currentScene, row)
            elif self.sealTimer <= 0:
                self.sealTimer = 8.0
                Sound.Play("deny", 0.7)
                currentScene.Toast(f"The seal needs {SEAL_HANDS[run.stage]} hands. You have {len(currentScene.city.citizens)}.", RED)

    def OpenSeal(self, currentScene, row):
        self.opening = 0.0
        Sound.Play("seal", 1.0)
        currentScene.Toast("All hands to the ropes! The seal rises.", GOLD)
        for x in range(DOOR_LEFT, DOOR_RIGHT + 1):
            for y in (row, row + 1):
                currentScene.world.Set(x, y, AIR)
            if row != SURFACE_ROW and currentScene.world.Get(x, row - 1) == ROCK: # A little room behind the door
                currentScene.world.Set(x, row - 1, AIR)

    def DrawDoors(self, target, rendering):
        ox, oy = rendering.Origin()
        world = self.scene.world
        for i, row in enumerate(SEAL_ROWS):
            y = row * TILE - oy
            if not -40 < y < SCREEN[1] + 8:
                continue
            slide = 0.0
            if i < self.scene.run.stage:
                slide = 1.0
            elif i == self.scene.run.stage and self.opening is not None:
                slide = min(1.0, self.opening / DOOR_TIME) ** 1.6
            width = 48 - int(40 * slide)
            door = Art.Get("door")
            left, right = DOOR_LEFT * TILE - ox, (DOOR_RIGHT + 1) * TILE - ox
            target.blit(door, (left, y), (48 - width, 0, width, 32))
            target.blit(door, (right - width, y), (0, 0, width, 32))
