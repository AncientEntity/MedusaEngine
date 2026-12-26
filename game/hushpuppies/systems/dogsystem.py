"""Dogs. They see in a cone, hear noise, follow smells to their source, eat what they find there, and then sleep."""
import math
import random

from engine.ecs import EntitySystem, Scene
from game.hushpuppies import sound
from game.hushpuppies.assets import Art
from game.hushpuppies.components.actors import CatComponent, DogComponent, ItemComponent
from game.hushpuppies.components.kitchen import DoorComponent, StationComponent
from game.hushpuppies.constants import TILE, AMBER, LIME, MIST, RED, TileAt, TileCentre
from game.hushpuppies.content.recipes import DISHES
from game.hushpuppies.systems.kitchensystem import KitchenSystem
from game.hushpuppies.systems.smellsystem import NOTICE


class Breed:
    def __init__(self, walk, trot, run, sight, halfAngle, nose, react, pitch):
        self.walk = walk            # Patrolling
        self.trot = trot            # Investigating
        self.run = run              # Chasing
        self.sight = sight          # Tiles
        self.halfAngle = halfAngle  # Degrees either side
        self.nose = nose            # Smell it notices
        self.react = react          # Seconds of being seen at full range before it gives chase
        self.pitch = pitch          # Which bark


BREEDS = {
    "guard": Breed(32, 44, 82, 5.5, 32, NOTICE, 0.85, "bark_low"),
    "yapper": Breed(44, 56, 90, 4.5, 42, NOTICE * 1.6, 0.6, "bark_high"),
    "hound": Breed(28, 46, 74, 3.2, 28, NOTICE * 0.45, 0.8, "bark_deep"),
}

SNIFF_TIME = 0.7        # Seconds of smelling something before following it
EAT_TIME = 2.6
EAT_TIME_LID = 4.6
SCRAP_NAP = 7.0         # Sleep after a pan that wasn't finished
CATCH_RANGE = 12
CHASE_TIME = 8.0        # Then it runs out of breath...
BREATH_TIME = 3.0       # ...and won't start another for this long
AWAKE = ("patrol", "track", "investigate", "chase", "search", "return")


def TurnTowards(angle, target, amount):
    difference = (target - angle + 180) % 360 - 180
    if abs(difference) <= amount:
        return target % 360
    return (angle + math.copysign(amount, difference)) % 360


class DogSystem(EntitySystem):
    def __init__(self):
        super().__init__([DogComponent])

    def OnNewComponent(self, dog : DogComponent):
        dog.breedInfo = BREEDS[dog.breed]
        dog.thinkTimer = random.random() * 0.3

    def Update(self, currentScene : Scene):
        for dog in currentScene.components[DogComponent]:
            if not dog.parentEntity.IsAlive():
                continue
            dog.bubbleTimer = max(0.0, dog.bubbleTimer - self.game.deltaTime)
            dog.numb = max(0.0, dog.numb - self.game.deltaTime)
            dog.isMoving = False
            if not currentScene.night.isOver:
                getattr(self, "State_" + dog.state)(currentScene, dog)
                if dog.state in AWAKE:
                    self.Look(currentScene, dog)
                    self.Sniff(currentScene, dog)
            self.UpdateLook(currentScene, dog)

    # ---- Senses ----

    def Look(self, currentScene, dog):
        cat = currentScene.cat
        delta = self.game.deltaTime
        dog.breathTimer = max(0.0, dog.breathTimer - delta)
        distance = self.CanSee(currentScene, dog, cat) if dog.breathTimer <= 0 else None
        if dog.state == "chase":
            if distance is not None:
                dog.unseenTimer = 0.0
                dog.lastSeen = TileAt(cat.parentEntity.position)
            return
        if distance is None:
            dog.awareness = max(0.0, dog.awareness - delta * 0.6)
            return
        closeness = 1 - distance / (dog.breedInfo.sight * TILE)
        if dog.awareness == 0:
            sound.Play("notice", 0.5, dog.parentEntity.position)
            currentScene.night.seen += 1
        dog.awareness += delta / (dog.breedInfo.react * (1.15 - 0.85 * max(0.0, closeness)))
        dog.wantAngle = self.AngleTo(dog, cat.parentEntity.position)
        if dog.awareness >= 1:
            self.StartChase(currentScene, dog)

    def CanSee(self, currentScene, dog, cat):
        """Distance to the cat if the dog can see it, else None."""
        if cat.box or cat.safeTimer > 0 or cat.goneTimer > 0:
            return None
        here, there = dog.parentEntity.position, cat.parentEntity.position
        distance = math.dist(here, there)
        reach = dog.breedInfo.sight * TILE
        if dog.state == "chase":
            reach *= 1.6
        elif distance > 15:   # Anything can tell when it's being trodden on.
            offset = abs((self.AngleTo(dog, there) - dog.angle + 180) % 360 - 180)
            if offset > dog.breedInfo.halfAngle:
                return None
        if distance > reach:
            return None
        return distance if self.HasLine(currentScene.grid, here, there) else None

    @staticmethod
    def HasLine(grid, a, b):
        steps = max(1, int(math.dist(a, b) / 4))
        for i in range(1, steps):
            t = i / steps
            if grid.BlocksSight(TileAt((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))):
                return False
        return True

    def Sniff(self, currentScene, dog):
        if dog.state in ("chase", "track") or dog.numb > 0:
            return
        smell = currentScene.smell.At(TileAt(dog.parentEntity.position))
        if smell > dog.breedInfo.nose:
            if dog.nose == 0:
                self.Bubble(dog, "nose", 1.2)
                sound.Play("sniff", 0.5, dog.parentEntity.position)
            dog.nose += self.game.deltaTime
            if dog.nose >= SNIFF_TIME:
                self.StartTrack(currentScene, dog)
        else:
            dog.nose = max(0.0, dog.nose - self.game.deltaTime * 0.5)

    def Hear(self, currentScene, dog, tile):
        """A noise reached this dog from tile."""
        if dog.state in ("nap", "eat", "chase"):
            return
        if dog.state == "sleep":
            currentScene.fx.Say(dog.parentEntity.position, "Huh?", AMBER)
        elif dog.state != "investigate":
            self.Bubble(dog, "what", 1.2)
        sound.Play("notice", 0.6, dog.parentEntity.position)
        dog.state = "investigate"
        dog.timer = 0.35        # Pricks up its ears first
        dog.awareness = max(dog.awareness, 0.01)
        self.GoTo(currentScene, dog, tile)

    # ---- Changing state ----

    def Bubble(self, dog, name, seconds):
        dog.bubble = name
        dog.bubbleTimer = seconds

    def StartChase(self, currentScene, dog, isAlone=False):
        dog.state = "chase"
        dog.awareness = 1.0
        dog.timer = 0.4         # A beat for the player to react
        dog.unseenTimer = 0.0
        dog.chaseTimer = 0.0
        dog.thinkTimer = 0.0
        dog.path = []
        dog.lastSeen = TileAt(currentScene.cat.parentEntity.position)
        self.Bubble(dog, "alert", 1.0)
        sound.Play(dog.breedInfo.pitch, 0.9, dog.parentEntity.position)
        currentScene.fx.Shake(2.5)
        currentScene.night.chases += 1
        if dog.breed == "yapper":
            currentScene.fx.Say(dog.parentEntity.position, "YAP! YAP!", RED)
            currentScene.MakeNoise(TileAt(dog.parentEntity.position), 16, ignore=dog, at=dog.lastSeen)

    def StartTrack(self, currentScene, dog):
        dog.state = "track"
        dog.nose = 0.0
        dog.thinkTimer = 0.0
        dog.puzzled = 0.0
        self.Bubble(dog, "nose", 1.5)

    def Resume(self, currentScene, dog):
        """Back to the route, joining it at the nearest point."""
        dog.awareness = min(dog.awareness, 0.4)
        dog.path = []
        dog.timer = 0.0
        distance, _ = currentScene.grid.Flood(TileAt(dog.parentEntity.position))
        dog.waypoint = min(range(len(dog.route)), key=lambda i: distance.get(dog.route[i], 999))
        dog.state = "return" if dog.sleeper else "patrol"
        if dog.sleeper:
            self.GoTo(currentScene, dog, dog.route[0])

    def StartNap(self, currentScene, dog, seconds):
        dog.state = "nap"
        dog.timer = dog.napTotal = seconds
        dog.awareness = dog.nose = 0.0
        dog.food = None
        dog.path = []
        dog.bubbleTimer = 0
        currentScene.night.naps += 1
        sound.Play("yawn", 0.8, dog.parentEntity.position)
        currentScene.fx.Say(dog.parentEntity.position, "Hushed!", LIME)
        currentScene.fx.Burst(dog.parentEntity.position, 10, LIME, 40)

    # ---- States ----

    def State_sleep(self, currentScene, dog):
        smell = currentScene.smell.At(TileAt(dog.parentEntity.position))
        if smell > dog.breedInfo.nose and dog.numb <= 0:
            dog.nose += self.game.deltaTime
            if dog.nose > SNIFF_TIME:
                sound.Play("sniff", 0.7, dog.parentEntity.position)
                self.StartTrack(currentScene, dog)

    def State_patrol(self, currentScene, dog):
        if dog.timer > 0:       # Having a look round
            dog.timer -= self.game.deltaTime
            dog.wantAngle = dog.baseAngle + math.sin(dog.timer * 3.2) * 48
            if dog.timer <= 0:
                dog.waypoint = (dog.waypoint + 1) % len(dog.route)
                self.GoTo(currentScene, dog, dog.route[dog.waypoint])
            return
        if not dog.path:
            self.GoTo(currentScene, dog, dog.route[dog.waypoint])
        slow = 0.25 if dog.awareness > 0.15 else 1.0
        if self.FollowPath(currentScene, dog, dog.breedInfo.walk * slow):
            dog.timer = 1.1
            dog.baseAngle = dog.angle

    def State_return(self, currentScene, dog):
        if self.FollowPath(currentScene, dog, dog.breedInfo.walk):
            dog.state = "sleep"
            dog.awareness = 0.0

    def State_investigate(self, currentScene, dog):
        if dog.path:
            if dog.timer > 0:
                dog.timer -= self.game.deltaTime
                dog.wantAngle = self.AngleTo(dog, TileCentre(*dog.path[-1]))
                return
            if self.FollowPath(currentScene, dog, dog.breedInfo.trot):
                dog.timer = 2.0
                dog.baseAngle = dog.angle
            return
        dog.timer -= self.game.deltaTime
        dog.wantAngle = dog.baseAngle + math.sin(dog.timer * 4) * 75
        if dog.timer <= 0:
            self.Resume(currentScene, dog)

    def State_search(self, currentScene, dog):
        self.State_investigate(currentScene, dog)

    def State_chase(self, currentScene, dog):
        cat = currentScene.cat
        delta = self.game.deltaTime
        if dog.timer > 0:
            dog.timer -= delta
            dog.wantAngle = self.AngleTo(dog, cat.parentEntity.position)
            return
        dog.unseenTimer += delta
        position = cat.parentEntity.position
        here = dog.parentEntity.position

        if cat.box and dog.unseenTimer < 0.6:
            dog.lastSeen = TileAt(TileCentre(*cat.box.tile))
            dog.unseenTimer = 0.0   # It watched you climb in.
        if cat.goneTimer > 0 or cat.safeTimer > 0:
            self.Resume(currentScene, dog)
            return

        reach = CATCH_RANGE if not cat.box else TILE * 1.3
        if math.dist(here, position) < reach and (cat.box is None or dog.unseenTimer == 0.0):
            currentScene.CatchCat(dog)
            return
        dog.chaseTimer += delta
        if dog.chaseTimer > CHASE_TIME:
            dog.state = "search"
            dog.timer = BREATH_TIME
            dog.path = []
            dog.baseAngle = dog.angle
            dog.awareness = 0.0
            dog.breathTimer = BREATH_TIME
            currentScene.fx.Say(here, "*pant pant*", MIST)
            sound.Play("sniff", 0.5, here)
            return
        if dog.unseenTimer > 1.5:
            dog.state = "search"
            dog.timer = 0.2
            dog.awareness = 0.6
            self.Bubble(dog, "what", 1.4)
            self.GoTo(currentScene, dog, dog.lastSeen)
            return

        dog.thinkTimer -= delta
        if dog.thinkTimer <= 0:
            dog.thinkTimer = 0.2
            self.GoTo(currentScene, dog, dog.lastSeen)
        if len(dog.path) <= 1 and dog.unseenTimer == 0 and not cat.box:
            self.MoveTowards(dog, position, dog.breedInfo.run)
        else:
            self.FollowPath(currentScene, dog, dog.breedInfo.run)

    def State_track(self, currentScene, dog):
        """Follow the smell uphill. Food nearby is worth going straight to."""
        delta = self.game.deltaTime
        here = TileAt(dog.parentEntity.position)
        dog.thinkTimer -= delta
        if dog.thinkTimer <= 0:
            dog.thinkTimer = 0.4
            distance, previous = currentScene.grid.Flood(here, 14)
            food, tile = self.NearestFood(currentScene, distance)
            if food:
                dog.food = food
                dog.path = currentScene.grid.Trace(previous, tile)[1:]
            else:
                dog.food = None
                smell = currentScene.smell
                best = max(distance, key=lambda t: smell.At(t) - distance[t] * 0.004)
                dog.path = currentScene.grid.Trace(previous, best)[1:]
            if dog.bubbleTimer <= 0:
                self.Bubble(dog, "nose", 1.0)

        if dog.food:
            if self.FollowPath(currentScene, dog, dog.breedInfo.trot):
                self.ReachFood(currentScene, dog)
            return
        if self.FollowPath(currentScene, dog, dog.breedInfo.trot):
            # As strong as it gets, and nothing to eat: a fan outlet, or a dish that's gone.
            dog.puzzled += delta
            dog.wantAngle = dog.wantAngle + delta * 90
            if dog.puzzled > 5 or currentScene.smell.At(here) < dog.breedInfo.nose * 0.6:
                self.Bubble(dog, "what", 1.2)
                dog.numb = 7.0
                self.Resume(currentScene, dog)

    def NearestFood(self, currentScene, distance):
        """The closest food within a few steps, and the tile to eat it from."""
        best, bestTile, bestDistance = None, None, 5
        options = []
        for station in currentScene.components[StationComponent]:
            if (station.contents and not station.isBurnt) or (station.item and station.item.isDish):
                options.append((station, station.tile))
        for item in currentScene.components[ItemComponent]:
            if item.item.isDish and not item.IsFlying():
                options.append((item, TileAt(item.parentEntity.position)))
        cat = currentScene.cat
        if cat.item and cat.item.isDish and cat.goneTimer <= 0:
            options.append((cat, cat.box.tile if cat.box else TileAt(cat.parentEntity.position)))
        for food, tile in options:
            tiles = [tile] if tile in distance else currentScene.grid.Neighbours(tile)
            for beside in tiles:
                if distance.get(beside, 99) < bestDistance:
                    best, bestTile, bestDistance = food, beside, distance[beside]
        return best, bestTile

    def ReachFood(self, currentScene, dog):
        food = dog.food
        if isinstance(food, CatComponent):
            if food.box and math.dist(dog.parentEntity.position, TileCentre(*food.box.tile)) < TILE * 1.5:
                currentScene.CatchCat(dog)      # A box that smells of dinner fools nobody.
            else:
                dog.wantAngle = self.AngleTo(dog, food.parentEntity.position)
                dog.awareness = max(dog.awareness, 0.5)
            return
        dog.state = "eat"
        dog.timer = EAT_TIME_LID if isinstance(food, StationComponent) and food.lid else EAT_TIME
        dog.napTotal = dog.timer
        dog.wantAngle = self.AngleTo(dog, self.FoodPosition(food))
        self.Bubble(dog, "heart", 1.5)

    @staticmethod
    def FoodPosition(food):
        return TileCentre(*food.tile) if isinstance(food, StationComponent) else food.parentEntity.position

    def IsFoodThere(self, food):
        if isinstance(food, StationComponent):
            return bool(food.contents and not food.isBurnt) or bool(food.item and food.item.isDish)
        return isinstance(food, ItemComponent) and food.parentEntity.IsAlive()

    def State_eat(self, currentScene, dog):
        if not self.IsFoodThere(dog.food):      # Snatched away
            self.Bubble(dog, "what", 1.2)
            self.StartTrack(currentScene, dog)
            return
        before = int(dog.timer * 3)
        dog.timer -= self.game.deltaTime
        position = self.FoodPosition(dog.food)
        if int(dog.timer * 3) != before:
            sound.Play("munch", 0.6, position)
            currentScene.fx.Burst((position[0], position[1] - 4), 3, AMBER, 35)
        if dog.timer > 0:
            return
        food = dog.food
        nap = SCRAP_NAP
        if isinstance(food, ItemComponent):
            nap = DISHES[food.item.name].nap
            currentScene.DeleteEntity(food.parentEntity)
        elif food.contents:
            if food.IsDone():
                nap = DISHES[food.dish].nap
            food.Empty()
            food.wobble = 1.0
        else:
            nap = DISHES[food.item.name].nap
            food.item = None
        self.StartNap(currentScene, dog, nap)

    def State_nap(self, currentScene, dog):
        dog.timer -= self.game.deltaTime
        if dog.timer <= 0:
            dog.numb = 1.0
            sound.Play("notice", 0.5, dog.parentEntity.position)
            self.Resume(currentScene, dog)

    # ---- Moving ----

    def AngleTo(self, dog, position):
        here = dog.parentEntity.position
        return math.degrees(math.atan2(position[1] - here[1], position[0] - here[0]))

    def GoTo(self, currentScene, dog, tile):
        path = currentScene.grid.Path(TileAt(dog.parentEntity.position), tile)
        dog.path = path[1:] if path else []

    def FollowPath(self, currentScene, dog, speed):
        """Returns True once there's nowhere left to go."""
        if not dog.path:
            return True
        tile = dog.path[0]
        if currentScene.grid.doors.get(tile) is False:
            if math.dist(dog.parentEntity.position, TileCentre(*tile)) < TILE * 1.2:
                door = next(d for d in currentScene.components[DoorComponent] if d.tile == tile)
                currentScene.GetSystemByClass(KitchenSystem).SetDoor(currentScene, door, True)
        if self.MoveTowards(dog, TileCentre(*tile), speed):
            dog.path.pop(0)
        return not dog.path

    def MoveTowards(self, dog, target, speed):
        position = dog.parentEntity.position
        distance = math.dist(position, target)
        step = speed * self.game.deltaTime
        dog.isMoving = True
        dog.animation += step / 8
        if distance > 1:
            dog.wantAngle = self.AngleTo(dog, target)
        if distance <= step:
            position[0], position[1] = target
            return True
        position[0] += (target[0] - position[0]) / distance * step
        position[1] += (target[1] - position[1]) / distance * step
        return False

    # ---- Appearance ----

    def UpdateLook(self, currentScene, dog):
        turn = 520 if dog.state == "chase" else 260
        dog.angle = TurnTowards(dog.angle, dog.wantAngle, turn * self.game.deltaTime)
        name = "dog_" + dog.breed
        flip = math.cos(math.radians(dog.angle)) < 0
        if dog.state in ("nap", "sleep"):
            frame = "_nap" + str(int(currentScene.time * 1.3) % 2)
            flip = False
        elif dog.state == "eat":
            frame = "_eat" + str(int(currentScene.time * 7) % 2)
        elif dog.isMoving:
            frame = "_walk" + str(int(dog.animation) % 4)
        elif dog.state == "track" or dog.nose > 0:
            frame = "_sniff" + str(int(currentScene.time * 6) % 2)
        else:
            frame = "_idle" + str(int(currentScene.time * 2) % 2)
        dog.body.sprite = Art(name + frame, flip)
        hop = 0
        if dog.state == "chase" and dog.timer > 0:
            hop = math.sin(min(1.0, dog.timer / 0.4) * math.pi) * 6
        dog.body.offset[1] = -5 - hop
