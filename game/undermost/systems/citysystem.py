"""Buildings, jobs, food, beds and growth."""
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.undermost.assets import Art, CREAM, GOLD, MINT, RED
from game.undermost.components.gamecomponents import BuildingComponent, CitizenComponent
from game.undermost.constants import *
from game.undermost.sound import Sound

MOLE_REACH = 7


class CitySystem(EntitySystem):
    def __init__(self):
        super().__init__([BuildingComponent, CitizenComponent])
        self.buildings = []
        self.citizens = []
        self.growth = 0.0
        self.assignTimer = 0.0
        self.beds = self.food = self.jobs = 0
        self.time = 0.0
        self.topRow = START_FLOOR - 2

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.world = currentScene.world

    # ---------------------------------------------------------------- building and removing
    def Build(self, kind, x, y, spent=(0, 0, 0)):
        building = BuildingComponent(kind, x, y)
        building.spent = spent
        renderer = SpriteRenderer(Art.Sprite(building.blueprint.sprites[0]), DRAW_BUILDING)
        w, h = building.blueprint.size
        self.scene.CreateEntity(building.blueprint.name, [x * TILE + w * 8, y * TILE + h * 8], [renderer, building])
        for cx, cy in building.Cells():
            if self.world.Get(cx, cy) == WATER:
                self.world.Set(cx, cy, AIR)
            self.world.buildingAt[cy * MAP_W + cx] = building
        self.buildings.append(building)
        self.Refresh()
        return building

    def Remove(self, building):
        if building not in self.buildings:
            return
        self.buildings.remove(building)
        for x, y in building.Cells():
            self.world.buildingAt.pop(y * MAP_W + x, None)
            self.world.changed.append(y * MAP_W + x) # Anything resting on it should notice
        for citizen in self.citizens:
            if citizen.home is building:
                citizen.home = None
            if citizen.job is building:
                citizen.job = None
            if citizen.at is building:
                citizen.at = None
            if citizen.goal is building:
                citizen.goal = None
                citizen.path = []
        self.scene.DeleteEntity(building.parentEntity)
        self.Refresh()

    # For salvaged and smashed buildings: if anything stands on it the bare frame stays, so a tower doesn't come down
    def Strip(self, building):
        holding = any(self.world.Building(x, building.y - 1) for x in range(building.x, building.x + building.blueprint.size[0]))
        cells = building.Cells()
        self.Remove(building)
        if holding and building.kind != "lantern":
            for x, y in cells:
                if self.world.Get(x, y) == AIR:
                    self.world.Set(x, y, SCAFFOLD)

    def Cost(self, kind):
        stone, iron, glow = BLUEPRINTS[kind].cost
        if self.scene.run and "thrift" in self.scene.run.boons and kind != "scaffold":
            stone, iron = -(-stone * 3 // 4), -(-iron * 3 // 4)
        return stone, iron, glow

    def SalvageValue(self, building):
        return tuple(int(c * SALVAGE) for c in building.spent)

    def Salvage(self, building):
        run = self.scene.run
        x, y = building.Center()
        for name, amount in zip(("stone", "iron", "glow"), self.SalvageValue(building)):
            setattr(run, name, getattr(run, name) + amount)
            for _ in range(min(5, amount)):
                self.scene.fx.Pickup(x, y, f"ic_{name}")
        self.scene.fx.Emit(x, y, 18, ((199, 147, 85), (148, 101, 47), (235, 225, 200)), 80, 0.6, 3)
        Sound.Play("salvage", 0.8)
        self.Strip(building)

    def RepairCost(self, building):
        return 0 if building.kind == "lantern" else 4

    def Repair(self, building):
        self.scene.run.stone -= self.RepairCost(building)
        building.broken = False
        x, y = building.Center()
        self.scene.fx.Sparks(x, y, 12)
        self.scene.fx.Popup(x, y - 18, "Repaired", MINT)
        Sound.Play("repair", 0.8)
        self.Refresh()

    def Crack(self, building):
        if building not in self.buildings:
            return
        x, y = building.Center()
        self.scene.fx.Shake(4)
        if building.broken or building.kind == "lantern":
            self.scene.fx.Emit(x, y, 24, ((199, 147, 85), (148, 101, 47), (90, 58, 34)), 120, 0.7, 3)
            self.scene.Toast(f"A {building.blueprint.name} was smashed!", RED)
            Sound.Play("boom", 0.5)
            self.Strip(building)
        else:
            building.broken = True
            self.scene.fx.Emit(x, y, 12, ((199, 147, 85), (148, 101, 47)), 90, 0.6, 3)
            self.scene.Toast(f"{building.blueprint.name} cracked! Point at it and press E.", RED)
            Sound.Play("break", 1.0)
            self.Refresh()

    def BurnDown(self, building):
        x, y = building.Center()
        self.scene.fx.Emit(x, y, 40, ((255, 236, 150), (255, 168, 54), (238, 100, 40), (60, 45, 55)), 110, 1.0, 4, -40, 30, 12)
        self.scene.fx.Shake(5)
        if self.scene.run:
            self.scene.Toast(f"The magma took a {building.blueprint.name}.", RED)
            self.scene.run.burnt += 1
        Sound.Play("burn", 0.9)
        cells = building.Cells()
        self.Remove(building)
        for cx, cy in cells: # Sets like stone, so what is stacked on top stays up
            self.world.Set(cx, cy, ROCK)

    # ---------------------------------------------------------------- queries
    def Touches(self, building, kind):
        found = set()
        for y in range(building.y, building.y + building.blueprint.size[1]):
            for x in (building.x - 1, building.x + building.blueprint.size[0]):
                other = self.world.Building(x, y)
                if other and other.kind == kind:
                    found.add(other)
        for x in range(building.x, building.x + building.blueprint.size[0]):
            for y in (building.y - 1, building.y + building.blueprint.size[1]):
                other = self.world.Building(x, y)
                if other and other.kind == kind:
                    found.add(other)
        return found

    def Beds(self, building):
        if building.kind != "house" or building.broken:
            return 0
        bunks = 1 if self.scene.run and "bunks" in self.scene.run.boons else 0
        return HOUSE_BEDS + bunks + min(3, len(self.Touches(building, "house")))

    def Feeds(self, building):
        if building.kind != "farm" or not building.Works():
            return 0
        return FARM_FEEDS + (FARM_KITCHEN if self.Touches(building, "house") else 0)

    def DrillLevel(self):
        return 1 + min(3, sum(1 for b in self.buildings if b.kind == "forge" and b.Works()))

    def TopRow(self):
        return self.topRow

    def LightRadius(self, building):
        bonus = 2 if self.scene.run and "wick" in self.scene.run.boons else 0
        return (LIGHT_LANTERN if building.kind == "lantern" else LIGHT_BUILDING) + bonus

    def Lit(self, x, y):
        for building in self.buildings:
            cx, cy = building.Center()
            r = self.LightRadius(building) * TILE
            if (cx - x) ** 2 + (cy - y) ** 2 <= r * r:
                return True
        return False

    def Homeless(self):
        return sum(1 for c in self.citizens if c.home is None)

    # ---------------------------------------------------------------- citizens
    def AddCitizen(self, x, y, home=None):
        citizen = CitizenComponent(random.randrange(4))
        citizen.home = home
        self.scene.CreateEntity("Citizen", [x, y], [SpriteRenderer(Art.Sprite(f"cit{citizen.look}_0"), DRAW_CITIZEN), citizen])
        self.citizens.append(citizen)
        self.Refresh()
        return citizen

    def LoseCitizen(self, citizen, reason=None):
        if citizen not in self.citizens:
            return
        self.citizens.remove(citizen)
        x, y = citizen.parentEntity.position
        self.scene.fx.Steam(x, y, 8)
        self.scene.fx.Popup(x, y - 8, "-1", RED)
        self.scene.DeleteEntity(citizen.parentEntity)
        self.scene.run.lost += 1
        if reason:
            self.scene.Toast(reason, RED)
            Sound.Play("lost", 0.8)
        self.Refresh()

    # Hands out beds and jobs. Called on every change, and twice a second to be safe.
    def Refresh(self):
        self.topRow = min((b.y for b in self.buildings if b.kind != "lantern"), default=START_FLOOR)

        taken = {}
        for citizen in self.citizens:
            if citizen.home:
                taken.setdefault(citizen.home, []).append(citizen)
        self.beds = 0
        for house in self.buildings:
            beds = self.Beds(house)
            self.beds += beds
            for citizen in taken.get(house, [])[beds:]: # Lost a neighbour, or cracked
                citizen.home = None
            taken[house] = taken.get(house, [])[:beds]
        # Highest free bed first: that's the one the magma reaches last
        houses = sorted((b for b in self.buildings if b.kind == "house" and not b.broken), key=lambda b: b.y)
        for citizen in self.citizens:
            if citizen.home is None:
                for house in houses:
                    if len(taken[house]) < self.Beds(house):
                        taken[house].append(citizen)
                        citizen.home = house
                        citizen.homeless = 0
                        break

        hands = len(self.citizens)
        self.jobs = 0
        staffed = []
        for kind in JOB_PRIORITY:
            for building in sorted((b for b in self.buildings if b.kind == kind), key=lambda b: b.y):
                need = building.blueprint.workers
                if building.broken:
                    building.staffed = False
                    continue
                self.jobs += need
                building.staffed = hands >= need
                if building.staffed:
                    hands -= need
                    staffed.append(building)
        open_ = {b: b.blueprint.workers for b in staffed}
        for citizen in self.citizens:
            if citizen.job in open_ and open_[citizen.job] > 0:
                open_[citizen.job] -= 1
            else:
                citizen.job = None
        for citizen in self.citizens:
            if citizen.job is None:
                for building, count in open_.items():
                    if count > 0:
                        open_[building] -= 1
                        citizen.job = building
                        break
        self.food = sum(self.Feeds(b) for b in self.buildings)

    # ---------------------------------------------------------------- update
    def Update(self, currentScene):
        dt = currentScene.dt
        self.time += dt
        if not dt:
            return
        self.assignTimer += dt
        if self.assignTimer > 0.5:
            self.assignTimer = 0
            self.Refresh()
        for building in self.buildings[:]:
            self.UpdateBuilding(currentScene, building, dt)
        run = currentScene.run
        if run and not run.won:
            self.Grow(currentScene, dt)
            self.Exposure(currentScene, dt)

    def Grow(self, currentScene, dt):
        count = len(self.citizens)
        if 0 < count < self.beds and count < self.food:
            self.growth += dt * (1 + count * 0.03)
            if self.growth >= GROWTH_TIME:
                self.growth = 0
                houses = [b for b in self.buildings if b.kind == "house" and not b.broken]
                full = {}
                for citizen in self.citizens:
                    full[citizen.home] = full.get(citizen.home, 0) + 1
                free = [b for b in houses if full.get(b, 0) < self.Beds(b)]
                if free:
                    house = min(free, key=lambda b: b.y)
                    x, y = house.Center()
                    self.AddCitizen(x, y + 11, house)
                    currentScene.fx.Popup(x, y - 18, "+1 hand", GOLD)
                    currentScene.fx.Sparks(x, y - 4, 6)
                    Sound.Play("arrive", 0.8)
        else:
            self.growth = max(0.0, self.growth - dt)

    def Exposure(self, currentScene, dt):
        for citizen in self.citizens[:]:
            if citizen.home is None:
                before = citizen.homeless
                citizen.homeless += dt
                if before < 1.0 <= citizen.homeless:
                    currentScene.Hint("homeless")
                if citizen.homeless > HOMELESS_TIME + self.citizens.index(citizen) % 7:
                    self.LoseCitizen(citizen, "Someone without a bed gave up and wandered off.")

    def UpdateBuilding(self, currentScene, building, dt):
        building.age += dt
        world = self.world
        renderer = building.parentEntity.GetComponent(SpriteRenderer)
        sprites = building.blueprint.sprites
        frame = int(building.age * 3) % len(sprites) if building.Works() else 0
        renderer.sprite = Art.Sprite(sprites[frame])
        w, h = building.blueprint.size
        drop = max(0.0, 0.16 - building.age) / 0.16 # Settles into place when built
        renderer.offset = [0, -round(drop * 6)]

        if building.kind != "lantern":
            below = building.y + h
            if any(world.Supports(building.x + i, below) for i in range(w)):
                if building.fallen >= 2:
                    building.fallen = 0
                    currentScene.fx.Shake(4)
                    Sound.Play("thud", 0.8)
                    self.Crack(building)
                building.unsupported = building.fallen = 0
            else:
                building.unsupported += dt
                if building.unsupported > (0.5 if building.fallen == 0 else 0.05):
                    building.unsupported = 0
                    self.Drop(building)
        if building.kind == "moles" and building.Works():
            building.timer += dt
            if building.timer >= 2.8:
                building.timer = 0
                self.MoleDig(currentScene, building)
        elif building.kind == "chiller" and building.Works() and random.random() < dt * 4:
            x, y = building.Center()
            currentScene.fx.Emit(x, y, 1, ((196, 240, 250), (255, 255, 255)), 12, 1.0, 1, 30, 0, 14)
        elif building.kind == "forge" and building.Works() and random.random() < dt * 3:
            x, y = building.Center()
            currentScene.fx.Emit(x - 6, y - 10, 1, ((255, 176, 58), (120, 110, 125)), 8, 1.1, 2, -40, 12, 2)

    def Drop(self, building):
        for x, y in building.Cells():
            self.world.buildingAt.pop(y * MAP_W + x, None)
            self.world.changed.append(y * MAP_W + x)
        building.y += 1
        building.fallen += 1
        building.parentEntity.position[1] += TILE
        for x, y in building.Cells():
            self.world.buildingAt[y * MAP_W + x] = building
        self.Refresh()

    def MoleDig(self, currentScene, building):
        world, run = self.world, currentScene.run
        cx, cy = building.x + 0.5, building.y + 0.5
        best, bestDistance = None, MOLE_REACH ** 2
        for y in range(building.y - MOLE_REACH, building.y + MOLE_REACH + 2):
            for x in range(building.x - MOLE_REACH, building.x + MOLE_REACH + 2):
                if world.Get(x, y) in (IRON, GLOW) and not world.Building(x, y - 1) and world.Get(x, y - 1) != BOULDER:
                    distance = (x - cx) ** 2 + (y - cy) ** 2
                    if distance < bestDistance:
                        best, bestDistance = (x, y), distance
        px, py = building.Center()
        if best:
            x, y = best
            name = "iron" if world.Get(x, y) == IRON else "glow"
            world.Set(x, y, AIR)
            currentScene.fx.Rock(x * TILE + 8, y * TILE + 8, world.Stratum(y), 10)
            currentScene.fx.Popup(x * TILE + 8, y * TILE, "+2", GOLD)
            Sound.Play("break", 0.35)
            amount = 2
        else:
            name, amount = "stone", 1
            currentScene.fx.Popup(px, py - 18, "+1", CREAM)
        if run:
            setattr(run, name, getattr(run, name) + amount)
