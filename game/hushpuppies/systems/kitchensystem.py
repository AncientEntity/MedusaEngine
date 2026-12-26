"""Cooking, and everything the cat can do to the furniture."""
import math
import random

from engine.ecs import EntitySystem, Scene
from game.hushpuppies import sound
from game.hushpuppies.assets import Art
from game.hushpuppies.components.actors import DogComponent, ItemComponent
from game.hushpuppies.components.kitchen import DoorComponent, StationComponent
from game.hushpuppies.constants import AMBER, CREAM, LIME, MINT, MIST, ORANGE, RED, SMOKE, TileCentre, TileAt
from game.hushpuppies.content.recipes import (DISHES, INGREDIENTS, CanAdd, BURN_DELAY, LID_SPEED, Item)

CHOP_TIME = 1.7         # Seconds of holding the key
CHOPS = 5
NOISE_CHOP = 6          # Noise reaches this many tiles of walking
NOISE_SCRUB = 4
NOISE_FAN = 5
FAN_TIME = 22.0         # It cuts out by itself after this many seconds
REACH = 21


class Action:
    def __init__(self, label, run=None, hold=False):
        self.label = label
        self.run = run          # None: shown greyed out, as the reason it can't be done
        self.hold = hold


class KitchenSystem(EntitySystem):
    def __init__(self):
        super().__init__([StationComponent, DoorComponent, ItemComponent])

    # ---- Cooking ----

    def Update(self, currentScene : Scene):
        sizzle = 0.0
        for station in currentScene.components[StationComponent]:
            station.wobble = max(0.0, station.wobble - self.game.deltaTime * 4)
            if station.kind == "stove":
                sizzle = max(sizzle, self.UpdateStove(currentScene, station))
            elif station.isOn:
                station.runTime -= self.game.deltaTime
                if station.runTime <= 0:
                    self.ToggleFan(currentScene, station)
            self.UpdateLook(currentScene, station)
        for door in currentScene.components[DoorComponent]:
            side = "v" if door.isVertical else "h"
            door.body.sprite = Art(f"door_{side}_{'open' if door.isOpen else 'shut'}")
        sound.Loop("sizzle", sizzle)

        for item in currentScene.components[ItemComponent][:]:
            self.UpdateFloorItem(currentScene, item)

    def UpdateStove(self, currentScene, stove):
        if not stove.contents:
            return 0.0
        delta = self.game.deltaTime * (LID_SPEED if stove.lid else 1.0)
        position = TileCentre(*stove.tile)
        wasDone = stove.IsDone()
        stove.isWaiting = currentScene.night.NeedsMore(stove.contents)

        if stove.isBurnt:
            if random.random() < self.game.deltaTime * 14:
                currentScene.fx.Puff((position[0], position[1] - 8), SMOKE)
            return 0.0

        if stove.progress < stove.Total():
            stove.progress = min(stove.Total(), stove.progress + delta)
        if stove.IsDone():
            if not wasDone:
                sound.Play("ready", 0.8, position)
                stove.wobble = 1.0
                currentScene.fx.Ring(position, 18, LIME)
                currentScene.fx.Burst((position[0], position[1] - 6), 8, AMBER, 40)
            stove.over += delta
            if stove.over >= BURN_DELAY:
                stove.isBurnt = True
                stove.lid = False
                sound.Play("burnt", 0.9, position)
                currentScene.fx.Say(position, "Burnt!", SMOKE)
                currentScene.fx.Shake(2)
        elif random.random() < self.game.deltaTime * (3 if stove.lid else 12):
            currentScene.fx.Steam((position[0] + random.randint(-4, 4), position[1] - 7))
        return 0.18 if stove.lid else 0.5

    def UpdateLook(self, currentScene, station):
        kind = station.kind
        ticks = currentScene.time
        if kind == "stove":
            if not station.contents:
                name = "stove"
            elif station.isBurnt:
                name = "stove_burnt"
            else:
                name = ("stove_lid" if station.lid else "stove_on") + str(int(ticks * 8) % 2)
            station.body.sprite = Art(name)
        elif kind == "fan":
            station.body.sprite = Art("fan_on" if station.isOn else "fan_off")
        elif kind == "box":
            isHiding = currentScene.cat.box is station
            peek = isHiding and int(ticks * 0.8) % 3 != 0
            station.body.sprite = Art("box_peek" if peek else "box_shut" if isHiding else "box")
        station.body.offset[0] = math.sin(station.wobble * 14) * station.wobble * 1.6
        if station.itemRenderer:
            station.itemRenderer.sprite = Art(station.item.sprite) if station.item else None

    # ---- Items on the floor ----

    def UpdateFloorItem(self, currentScene, item):
        if not item.IsFlying():
            return
        item.time += self.game.deltaTime
        amount = min(1.0, item.time / item.duration)
        item.parentEntity.position[0] = item.start[0] + (item.end[0] - item.start[0]) * amount
        item.parentEntity.position[1] = item.start[1] + (item.end[1] - item.start[1]) * amount
        item.body.offset[1] = -3 - math.sin(amount * math.pi) * 12
        if amount >= 1:
            item.duration = 0.0
            item.body.offset[1] = -3
            sound.Play("land", 0.6, item.end)
            currentScene.fx.Burst(item.end, 5, MIST, 25)
            currentScene.MakeNoise(TileAt(item.end), 3)

    def DropItem(self, currentScene, item, position, target=None):
        """Put an item on the floor at target, thrown from position."""
        return currentScene.SpawnItem(item, position, target or position, 0.38 if target else 0.12)

    # ---- What the cat can do ----

    def FindTarget(self, currentScene, cat):
        """The station, door or floor item the cat is best placed to use."""
        x, y = cat.parentEntity.position
        ahead = (x + cat.facing[0] * 7, y + cat.facing[1] * 7)
        best, bestScore = None, REACH

        def Consider(target, position, bonus=0.0):
            nonlocal best, bestScore
            if abs(position[0] - x) > 23 or abs(position[1] - y) > 23:
                return
            score = math.dist(ahead, position) - bonus
            if score < bestScore:
                best, bestScore = target, score

        for station in currentScene.components[StationComponent]:
            # Prefer something useful over a neighbour that can't be used right now.
            action = None
            position = TileCentre(*station.tile)
            if abs(position[0] - x) <= 23 and abs(position[1] - y) <= 23:
                action = self.StationAction(currentScene, cat, station)
            if action:
                Consider(station, position, 5 if action.run else 0)
        for door in currentScene.components[DoorComponent]:
            Consider(door, TileCentre(*door.tile), 0 if door.isOpen else -4)
        for item in currentScene.components[ItemComponent]:
            if not item.IsFlying() and cat.item is None:
                Consider(item, item.parentEntity.position, 6)
        return best

    def ActionFor(self, currentScene, cat, target):
        if target is None:
            return None
        if isinstance(target, StationComponent):
            return self.StationAction(currentScene, cat, target)
        if isinstance(target, DoorComponent):
            if target.isOpen:
                if self.IsDoorBlocked(currentScene, target):
                    return None
                return Action("Shut door", lambda: self.SetDoor(currentScene, target, False))
            return Action("Open door", lambda: self.SetDoor(currentScene, target, True))
        return Action("Take " + target.item.label, lambda: self.PickUp(currentScene, cat, target))

    def StationAction(self, currentScene, cat, station):
        kind = station.kind
        held = cat.item

        if kind == "box":
            return Action("Hide", lambda: currentScene.EnterBox(station))
        if kind == "fan":
            return Action("Fan off" if station.isOn else "Fan on (loud)", lambda: self.ToggleFan(currentScene, station))
        if kind == "hatch":
            if held and held.isDish:
                if currentScene.night.IsWanted(held.name):
                    return Action("Serve " + held.label, lambda: currentScene.night.Serve(cat, station))
                return Action("Not on the menu")
            return None
        if kind == "crate":
            if held is None:
                return Action("Take " + INGREDIENTS[station.ingredient].label,
                              lambda: self.TakeFromCrate(currentScene, cat, station))
            if not held.isDish and held.name == station.ingredient and not held.chopped:
                return Action("Put back", lambda: self.PutBack(currentScene, cat, station))
            return Action("Paws full")
        if kind == "stove":
            return self.StoveAction(currentScene, cat, station)

        # Counters and boards
        if held is None:
            if station.item is None:
                return None
            if kind == "board" and station.item.NeedsChop():
                return Action("Chop " + INGREDIENTS[station.item.name].label, lambda: None, hold=True)
            return Action("Take " + station.item.label, lambda: self.Swap(currentScene, cat, station))
        if station.item is None:
            return Action("Put down", lambda: self.Swap(currentScene, cat, station))
        return Action("Swap", lambda: self.Swap(currentScene, cat, station))

    def StoveAction(self, currentScene, cat, stove):
        held = cat.item
        if held is None:
            if not stove.contents:
                return None
            if stove.isBurnt:
                return Action("Scrub pan", lambda: self.Scrub(currentScene, stove))
            if stove.IsDone():
                return Action("Take " + DISHES[stove.dish].label, lambda: self.TakeDish(currentScene, cat, stove))
            return Action("Lid off" if stove.lid else "Lid on", lambda: self.ToggleLid(currentScene, stove))
        if held.isDish or stove.isBurnt:
            return Action("Paws full") if stove.contents else None
        if held.NeedsChop():
            return Action("Chop it first")
        if not CanAdd(stove.contents, held.key):
            return Action("Won't mix")
        return Action("Cook " + held.label if not stove.contents else "Add " + held.label,
                      lambda: self.AddToPan(currentScene, cat, stove))

    # ---- Doing it ----

    def IsDoorBlocked(self, currentScene, door):
        centre = TileCentre(*door.tile)
        movers = [currentScene.cat] + currentScene.components[DogComponent] + currentScene.components[ItemComponent]
        return any(abs(m.parentEntity.position[0] - centre[0]) < 13 and abs(m.parentEntity.position[1] - centre[1]) < 12
                   for m in movers)

    def SetDoor(self, currentScene, door, isOpen, volume=0.6):
        door.isOpen = isOpen
        currentScene.grid.doors[door.tile] = isOpen
        position = TileCentre(*door.tile)
        sound.Play("door_open" if isOpen else "door_shut", volume, position)
        if not isOpen:
            currentScene.fx.Burst(position, 6, MIST, 30)

    def ToggleFan(self, currentScene, fan):
        fan.isOn = currentScene.fanOn = not fan.isOn
        fan.wobble = 1.0
        fan.runTime = FAN_TIME
        sound.Play("fan_on" if fan.isOn else "fan_off", 0.7)
        if fan.isOn:
            currentScene.MakeNoise(TileAt(currentScene.cat.parentEntity.position), NOISE_FAN)

    def ToggleLid(self, currentScene, stove):
        stove.lid = not stove.lid
        stove.wobble = 0.6
        position = TileCentre(*stove.tile)
        sound.Play("lid", 0.6, position)
        if not stove.lid:
            for _ in range(5):
                currentScene.fx.Steam((position[0] + random.randint(-5, 5), position[1] - 7))

    def TakeFromCrate(self, currentScene, cat, crate):
        cat.item = Item(crate.ingredient)
        crate.wobble = 1.0
        cat.squash = 1.0
        sound.Play("pick", 0.7)
        currentScene.fx.Say(cat.parentEntity.position, INGREDIENTS[crate.ingredient].label, CREAM)

    def PutBack(self, currentScene, cat, crate):
        cat.item = None
        crate.wobble = 1.0
        sound.Play("place", 0.6)

    def PickUp(self, currentScene, cat, floorItem):
        cat.item = floorItem.item
        cat.squash = 1.0
        currentScene.DeleteEntity(floorItem.parentEntity)
        sound.Play("pick", 0.7)

    def Swap(self, currentScene, cat, station):
        cat.item, station.item = station.item, cat.item
        station.wobble = 0.6
        cat.squash = 0.6
        sound.Play("place" if station.item else "pick", 0.6)

    def AddToPan(self, currentScene, cat, stove):
        position = TileCentre(*stove.tile)
        stove.contents.append(cat.item.key)
        stove.over = 0.0
        cat.item = None
        stove.wobble = 1.0
        sound.Play("pan", 0.8, position)
        currentScene.fx.Burst((position[0], position[1] - 6), 8, ORANGE, 45)

    def TakeDish(self, currentScene, cat, stove):
        cat.item = stove.TakeDish()
        cat.squash = 1.0
        stove.wobble = 0.8
        sound.Play("plate", 0.8)
        currentScene.fx.Say(cat.parentEntity.position, cat.item.label + "!", AMBER)

    def Scrub(self, currentScene, stove):
        stove.Empty()
        stove.wobble = 1.0
        position = TileCentre(*stove.tile)
        sound.Play("scrub", 0.8, position)
        currentScene.MakeNoise(TileAt(currentScene.cat.parentEntity.position), NOISE_SCRUB)
        for _ in range(6):
            currentScene.fx.Puff((position[0], position[1] - 6), SMOKE)

    def Chop(self, currentScene, cat, board):
        """Called every frame that the key is held at a board."""
        before = int(cat.chop / CHOP_TIME * CHOPS)
        cat.chop += self.game.deltaTime
        after = int(cat.chop / CHOP_TIME * CHOPS)
        if after == before:
            return
        position = TileCentre(*board.tile)
        board.wobble = 0.7
        cat.squash = 0.7
        sound.Play("chop", 0.8, position)
        currentScene.fx.Burst((position[0], position[1] - 6), 5, MINT if board.item.name != "tomato" else RED, 50)
        currentScene.MakeNoise(TileAt(cat.parentEntity.position), NOISE_CHOP)
        if after >= CHOPS:
            board.item = Item(board.item.name, chopped=True)
            cat.chop = 0.0
            sound.Play("ready", 0.4, position)
            currentScene.fx.Say(position, "Chopped!", MINT)
