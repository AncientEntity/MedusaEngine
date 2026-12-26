"""The player."""
import math

from engine.ecs import EntitySystem, Scene
from game.hushpuppies import controls, sound
from game.hushpuppies.assets import Art
from game.hushpuppies.components.actors import CatComponent
from game.hushpuppies.components.kitchen import DoorComponent
from game.hushpuppies.constants import TILE, CREAM, MIST, TileAt, TileCentre
from game.hushpuppies.systems.kitchensystem import KitchenSystem

WALK = 64
SPRINT = 104
LADEN = 0.86            # Speed while carrying a hot dish
NOISE_SPRINT = 4
STEP_TIME = 0.27
HALF_W, HALF_H = 5, 4   # Collision box
THROW_TILES = 5


class CatSystem(EntitySystem):
    def __init__(self):
        super().__init__([CatComponent])
        self.target = None
        self.action = None

    def Update(self, currentScene : Scene):
        for cat in currentScene.components[CatComponent]:
            self.UpdateCat(currentScene, cat)

    def UpdateCat(self, currentScene, cat):
        delta = self.game.deltaTime
        cat.safeTimer = max(0.0, cat.safeTimer - delta)
        cat.squash = max(0.0, cat.squash - delta * 6)
        self.target = self.action = None

        if cat.goneTimer > 0:
            cat.goneTimer -= delta
            if cat.goneTimer <= 0:
                currentScene.RespawnCat()
        elif currentScene.night.isOver:
            cat.speed = 0
        elif cat.box:
            cat.speed = 0
            if controls.Pressed(controls.USE):
                currentScene.LeaveBox()
        else:
            self.Move(currentScene, cat)
            self.Use(currentScene, cat)
        self.UpdateLook(currentScene, cat)

    def Move(self, currentScene, cat):
        delta = self.game.deltaTime
        dx, dy = controls.Direction()
        isMoving = dx != 0 or dy != 0
        cat.isSprinting = isMoving and controls.Held(controls.SPRINT)
        if isMoving:
            length = math.hypot(dx, dy)
            cat.facing = [dx / length, dy / length]
            cat.chop = 0.0
        want = (SPRINT if cat.isSprinting else WALK) if isMoving else 0
        if cat.item and cat.item.isDish:
            want *= LADEN
        cat.speed += (want - cat.speed) * min(1.0, delta * 16)
        if not isMoving:
            if cat.speed < 4:
                cat.speed = 0
            return

        position = cat.parentEntity.position
        self.Step(currentScene, position, 0, cat.facing[0] * cat.speed * delta, dy == 0)
        self.Step(currentScene, position, 1, cat.facing[1] * cat.speed * delta, dx == 0)
        cat.animation += cat.speed * delta / 9

        if cat.isSprinting:
            cat.stepTimer -= delta
            if cat.stepTimer <= 0:
                cat.stepTimer = STEP_TIME
                sound.Play("run", 0.55, position)
                currentScene.MakeNoise(TileAt(position), NOISE_SPRINT)
                currentScene.fx.Burst((position[0], position[1] + 5), 3, MIST, 22)
        else:
            cat.stepTimer -= delta
            if cat.stepTimer <= 0:
                cat.stepTimer = 0.3
                sound.Play("step", 0.16)

    def Step(self, currentScene, position, axis, amount, isStraight):
        """Move along one axis, stopping at furniture and sliding round its corners."""
        position[axis] += amount
        hit = self.Overlap(currentScene, position)
        if hit is None:
            return
        position[axis] -= amount
        if not isStraight:
            return
        # Nearly past the corner? Nudge sideways instead of sticking to it.
        other = 1 - axis
        centre = TileCentre(*hit)
        offset = position[other] - centre[other]
        half = (HALF_W if other == 0 else HALF_H) + TILE / 2
        if half - abs(offset) < 6:
            nudge = math.copysign(min(abs(amount), half - abs(offset) + 0.1), offset)
            position[other] += nudge
            if self.Overlap(currentScene, position) is not None:
                position[other] -= nudge

    def Overlap(self, currentScene, position):
        """The first solid tile under the cat's feet, or None. Pushes doors open."""
        grid = currentScene.grid
        x, y = position
        for px, py in ((x - HALF_W, y - HALF_H), (x + HALF_W, y - HALF_H), (x - HALF_W, y + HALF_H),
                       (x + HALF_W, y + HALF_H)):
            tile = TileAt((px, py))
            if not grid.Walkable(tile):
                return tile
            if grid.doors.get(tile) is False:
                door = next(d for d in currentScene.components[DoorComponent] if d.tile == tile)
                currentScene.GetSystemByClass(KitchenSystem).SetDoor(currentScene, door, True, 0.35)
        return None

    def Use(self, currentScene, cat):
        kitchen = currentScene.GetSystemByClass(KitchenSystem)
        self.target = kitchen.FindTarget(currentScene, cat)
        self.action = kitchen.ActionFor(currentScene, cat, self.target)

        if self.action and self.action.hold:
            if controls.Held(controls.USE):
                kitchen.Chop(currentScene, cat, self.target)
            else:
                cat.chop = 0.0
        elif controls.Pressed(controls.USE):
            if self.action and self.action.run:
                self.action.run()
            elif self.action:
                sound.Play("deny", 0.5)
                currentScene.fx.Say(cat.parentEntity.position, self.action.label, CREAM)
            else:
                sound.Play("meow", 0.35, cat.parentEntity.position)
                currentScene.fx.Say(cat.parentEntity.position, "mrrp?", MIST)

        if controls.Pressed(controls.THROW) and cat.item and not cat.box:
            self.Throw(currentScene, cat, kitchen)

    def Throw(self, currentScene, cat, kitchen):
        grid = currentScene.grid
        start = cat.parentEntity.position[:]
        end = start[:]
        for step in range(1, THROW_TILES * 4 + 1):
            point = [start[0] + cat.facing[0] * step * 4, start[1] + cat.facing[1] * step * 4]
            tile = TileAt(point)
            if not grid.Walkable(tile) or grid.doors.get(tile) is False:
                break
            end = point
        # Land in the middle of a tile's walkable part, so it can always be reached.
        kitchen.DropItem(currentScene, cat.item, start, end)
        cat.item = None
        cat.squash = 1.0
        sound.Play("throw", 0.7)

    def UpdateLook(self, currentScene, cat):
        body = cat.body
        body.enabled = cat.box is None and cat.goneTimer <= 0 and not (cat.safeTimer > 0 and int(cat.safeTimer * 12) % 2)
        if abs(cat.facing[0]) > 0.5:
            side, flip = "side", cat.facing[0] < 0
        else:
            side, flip = ("down" if cat.facing[1] >= 0 else "up"), False
        isMoving = cat.speed > 8
        pose = "carry" if cat.item else "walk"
        frame = int(cat.animation) % 4 if isMoving else (0 if pose == "carry" or int(currentScene.time * 1.4) % 5 else 4)
        if cat.chop > 0:
            pose, frame = "walk", 0
        coat = currentScene.coat
        body.sprite = Art(f"cat{coat}_{side}_{pose}{frame}", flip)
        bob = 1 if isMoving and int(cat.animation) % 2 else 0
        body.offset[1] = -7 - bob + (1 if cat.squash > 0.5 else 0)

        cat.held.enabled = body.enabled and cat.item is not None
        if cat.item:
            cat.held.sprite = Art(cat.item.sprite)
            cat.held.offset[1] = -20 - bob - (2 if cat.squash > 0.5 else 0)
