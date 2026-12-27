"""The digger: movement on the tile grid, steam pack, climbing, drilling, damage and respawning."""
import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from engine.input import Input
from game.undermost.assets import Art, GOLD, RED
from game.undermost.components.gamecomponents import CanvasRenderer, PlayerComponent
from game.undermost.constants import *
from game.undermost.sound import Sound
from game.undermost.systems.rendering import PointerSystem

HALF_W, HALF_H = 5, 7
YIELDS = {ROCK: ("stone", 1), IRON: ("iron", 2), GLOW: ("glow", 2), BOULDER: ("stone", 3)}


def Held(*keys):
    return any(Input.KeyPressed(k) for k in keys)


class PlayerSystem(EntitySystem):
    def __init__(self):
        super().__init__([PlayerComponent])
        self.player : PlayerComponent = None
        self.lastSafe = [0, 0]
        self.dropTimer = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.world = currentScene.world
        self.pointer = currentScene.GetSystemByClass(PointerSystem)
        currentScene.CreateEntity("Drill", [0, 0], [CanvasRenderer(self.DrawDrill, DRAW_PLAYER + 1)])

    def OnNewComponent(self, component):
        self.player = component

    def OnDisable(self, currentScene):
        Sound.Jet(False)

    def Reach(self):
        return DIG_REACH + (TILE if "reach" in self.scene.run.boons else 0)

    def Update(self, currentScene):
        dt = currentScene.dt
        player = self.player
        if not dt or not player:
            Sound.Jet(False)
            return
        if currentScene.run.won:
            Sound.Jet(False)
            player.digging = False
            player.jetting = False
            return
        if player.dead > 0:
            Sound.Jet(False)
            player.dead -= dt
            if player.dead <= 0:
                self.Respawn(currentScene)
            return
        self.Move(currentScene, player, dt)
        self.Dig(currentScene, player, dt)
        self.Hazards(currentScene, player, dt)
        self.Animate(player, dt)

    # Middle of the closest open tile that is clear of the magma. Digs one out if there isn't any.
    def OpenSpot(self, px, py):
        cx, cy = min(MAP_W - 2, max(1, int(px // TILE))), int(py // TILE)
        limit = self.scene.magmaY - 8
        best, bestDistance = None, 1e9
        for y in range(max(0, cy - 9), min(MAP_H, cy + 10)):
            for x in range(1, MAP_W - 1):
                distance = (x - cx) ** 2 + (y - cy) ** 2
                if distance < bestDistance and (y + 1) * TILE < limit and not self.world.Solid(x, y):
                    best, bestDistance = (x, y), distance
        if best is None:
            best = (cx, min(cy, int(limit // TILE) - 1))
            self.world.Set(*best, AIR)
        return [best[0] * TILE + 8, (best[1] + 1) * TILE - HALF_H - 0.01]

    # ---------------------------------------------------------------- movement
    def Move(self, currentScene, player, dt):
        world, entity = self.world, player.parentEntity
        position, velocity = entity.position, player.velocity
        tx, ty = int(position[0] // TILE), int(position[1] // TILE)
        if world.Solid(tx, ty): # Rock has set or a boulder has landed right here
            position[:] = self.OpenSpot(position[0], position[1])
            velocity[:] = [0, 0]
            tx, ty = int(position[0] // TILE), int(position[1] // TILE)
        footY = int((position[1] + HALF_H - 1) // TILE)

        left, right = Held(pygame.K_a, pygame.K_LEFT), Held(pygame.K_d, pygame.K_RIGHT)
        up, down = Held(pygame.K_w, pygame.K_UP, pygame.K_SPACE), Held(pygame.K_s, pygame.K_DOWN)
        jumpPressed = any(Input.KeyDown(k) for k in (pygame.K_w, pygame.K_UP, pygame.K_SPACE))
        direction = right - left

        target = direction * RUN_SPEED
        velocity[0] += (target - velocity[0]) * min(1, dt * (16 if player.grounded else 9))

        inWater = world.Get(tx, ty) == WATER
        canClimb = world.Climbable(tx, ty) or world.Climbable(tx, footY)
        player.clinging = False
        wasJetting = player.jetting
        player.jetting = False
        refill = 0.0

        if canClimb and (up or (player.climbing and not down)):
            player.climbing = True
            climb = -CLIMB_SPEED if up else 0
            velocity[1] += (climb - velocity[1]) * min(1, dt * 18)
            refill = 2.2
        else:
            player.climbing = False
            velocity[1] = min(300, velocity[1] + GRAVITY * dt)
            wall = (direction < 0 and self.TouchingWall(position, -1)) or (direction > 0 and self.TouchingWall(position, 1))
            if player.grounded:
                refill = 2.2
                if jumpPressed:
                    velocity[1] = -JUMP_SPEED
                    player.grounded = False
                elif up and player.steam > 0.5: # Keep holding to lift straight off, such as from the top of a ladder
                    velocity[1] = -80
                    player.grounded = False
            elif inWater:
                velocity[1] = max(-90, min(60, velocity[1] - (GRAVITY + 420) * dt if up else velocity[1]))
                refill = 1.0
            elif up and velocity[1] > -JET_MAX and player.steam > 0 and (velocity[1] > -85 or wasJetting):
                player.jetting = True
                velocity[1] = max(-JET_MAX, velocity[1] - (JET_ACCEL + GRAVITY) * dt)
                player.steam = max(0.0, player.steam - dt / (STEAM_TIME * (1.6 if "boiler" in currentScene.run.boons else 1)))
                currentScene.fx.Steam(position[0] + (4 if player.facingLeft else -4), position[1] + 6, 1, -50)
            elif wall and velocity[1] > 0:
                player.clinging = True
                velocity[1] = min(velocity[1], 14)
                refill = 0.8
                if jumpPressed and player.steam < 0.1:
                    velocity[1] = -JUMP_SPEED
        player.steam = min(1.0, player.steam + refill * dt)
        Sound.Jet(player.jetting)

        # One axis at a time against the grid
        position[0] += velocity[0] * dt
        self.CollideX(position, velocity)
        before = position[1] + HALF_H
        position[1] += velocity[1] * dt
        self.CollideY(player, position, velocity, before, down)
        if player.grounded and position[1] + 40 < currentScene.magmaY:
            self.lastSafe = position[:]

    def TouchingWall(self, position, side):
        x = int((position[0] + side * (HALF_W + 1.5)) // TILE)
        return self.world.Solid(x, int((position[1] - 3) // TILE)) or self.world.Solid(x, int((position[1] + 4) // TILE))

    def CollideX(self, position, velocity):
        side = 1 if velocity[0] > 0 else -1
        x = int((position[0] + side * HALF_W) // TILE)
        for y in range(int((position[1] - HALF_H + 1) // TILE), int((position[1] + HALF_H - 1) // TILE) + 1):
            if self.world.Solid(x, y):
                position[0] = x * TILE - HALF_W - 0.01 if side > 0 else (x + 1) * TILE + HALF_W + 0.01
                velocity[0] = 0
                return

    def CollideY(self, player, position, velocity, before, down):
        world = self.world
        wasGrounded, player.grounded = player.grounded, False
        columns = range(int((position[0] - HALF_W + 1) // TILE), int((position[0] + HALF_W - 1) // TILE) + 1)
        if velocity[1] < 0:
            y = int((position[1] - HALF_H) // TILE)
            blocked = [x for x in columns if world.Solid(x, y)]
            if blocked:
                # Nudge around a corner instead of bonking on the last few pixels of it
                if len(blocked) < len(columns):
                    position[0] += 1.2 if blocked[0] == columns[0] else -1.2
                position[1] = (y + 1) * TILE + HALF_H + 0.01
                velocity[1] = 0
            return
        feet = position[1] + HALF_H
        y = int(feet // TILE)
        for x in columns:
            top = y * TILE
            platform = world.Platform(x, y) and before <= top + 2 and not down
            if world.Solid(x, y) or platform:
                if velocity[1] > 170 and not wasGrounded:
                    Sound.Play("land", min(0.9, velocity[1] / 350))
                    self.scene.fx.Emit(position[0], top, 5, ((170, 155, 160), (120, 105, 115)), 40, 0.35, 2, 60, 10)
                position[1] = top - HALF_H
                velocity[1] = 0
                player.grounded = True
                return

    # ---------------------------------------------------------------- drilling
    def Dig(self, currentScene, player, dt):
        position = player.parentEntity.position
        mx, my = self.pointer.world
        dx, dy = mx - position[0], my - position[1]
        length = math.hypot(dx, dy) or 1
        player.aim = (dx / length, dy / length)
        player.facingLeft = dx < 0
        player.digTarget = None
        reach = self.Reach()
        blocked = False
        for step in range(0, int(reach), 3): # First solid tile on the way to the mouse
            x, y = int((position[0] + player.aim[0] * step) // TILE), int((position[1] + player.aim[1] * step) // TILE)
            if self.world.Solid(x, y):
                if self.world.Get(x, y) in DIGGABLE:
                    player.digTarget = (x, y)
                else:
                    blocked = True
                break
            if step > length + TILE:
                break
        overPanel = self.pointer.position[0] >= FIELD_W
        player.digging = self.pointer.held[0] and not currentScene.build.tool and not currentScene.build.Busy() and not overPanel
        player.digSoundTimer -= dt
        if not player.digging:
            return
        if player.digTarget is None:
            if blocked and player.digSoundTimer <= 0:
                player.digSoundTimer = 0.2
                Sound.Play("deny", 0.4)
            return
        x, y = player.digTarget
        i = y * MAP_W + x
        tile = self.world.Get(x, y)
        level, need = currentScene.city.DrillLevel(), self.world.Stratum(y) + 1
        time = DIG_TIME[tile] * (0.82 ** (level - need) if level >= need else 2.4 ** (need - level))
        if "bits" in currentScene.run.boons:
            time *= 0.7
        if level < need:
            currentScene.Hint("hard")
        old = self.world.damage.get(i, 0)
        damage = old + dt / time
        cx, cy = x * TILE + 8, y * TILE + 8
        if player.digSoundTimer <= 0:
            player.digSoundTimer = 0.09
            Sound.Play("dig", 0.5)
            currentScene.fx.Rock(cx - player.aim[0] * 7, cy - player.aim[1] * 7, self.world.Stratum(y), 2)
        if damage >= 1:
            self.BreakTile(currentScene, x, y, tile)
        else:
            self.world.damage[i] = damage
            if int(old * 3) != int(damage * 3) or old == 0:
                currentScene.worldSystem.BakeTile(x, y)

    def BreakTile(self, currentScene, x, y, tile):
        run, fx = currentScene.run, currentScene.fx
        cx, cy = x * TILE + 8, y * TILE + 8
        run.dug += 1
        if tile == GAS:
            currentScene.worldSystem.Ignite(x, y)
            currentScene.Hint("gas")
            return
        self.world.Set(x, y, AIR)
        fx.Rock(cx, cy, self.world.Stratum(y), 9)
        fx.Shake(1.2)
        Sound.Play("break", 0.6)
        if tile == CHEST:
            Sound.Play("chest", 0.9)
            fx.Sparks(cx, cy, 16)
            for name, amount in (("stone", 8), ("iron", 6), ("glow", 4)):
                self.Gain(name, amount, cx, cy)
            fx.Popup(cx, cy - 10, "Old cache!", GOLD)
            return
        name, amount = YIELDS[tile]
        if "lucky" in run.boons and random.random() < 1 / 3:
            amount *= 2
        self.Gain(name, amount, cx, cy)
        if tile == IRON:
            Sound.Play("iron", 0.6)
        elif tile == GLOW:
            Sound.Play("glow", 0.6)

    def Gain(self, name, amount, x, y):
        run = self.scene.run
        setattr(run, name, getattr(run, name) + amount)
        for _ in range(min(3, amount)):
            self.scene.fx.Pickup(x, y, f"ic_{name}")

    # ---------------------------------------------------------------- danger
    def Hazards(self, currentScene, player, dt):
        position = player.parentEntity.position
        player.invulnerable = max(0.0, player.invulnerable - dt)
        if position[1] + HALF_H > currentScene.magmaY + 2:
            player.velocity[1] = -330
            player.steam = max(player.steam, 0.6)
            currentScene.fx.Sparks(position[0], currentScene.magmaY, 12)
            self.Hurt(2)
            if position[1] - 8 > currentScene.magmaY and player.dead <= 0: # Trapped under a ceiling
                player.hearts = 0
                self.Die()
        building = self.world.Building(int(position[0] // TILE), int(position[1] // TILE))
        if building and building.kind == "house" and not building.broken and player.hearts < player.maxHearts:
            player.healTimer += dt
            if player.healTimer > 2.0:
                player.healTimer = 0
                player.hearts += 1
                currentScene.fx.Popup(position[0], position[1] - 14, "+1", RED)
                Sound.Play("arrive", 0.5)

    def BoulderHit(self, position, speed):
        player = self.player
        if player and player.dead <= 0 and speed > 40:
            mine = player.parentEntity.position
            if abs(mine[0] - position[0]) < 12 and abs(mine[1] - position[1]) < 14:
                self.Hurt(2)

    def Blast(self, x, y, radius):
        player = self.player
        if not player or player.dead > 0:
            return
        mine = player.parentEntity.position
        dx, dy = mine[0] - x, mine[1] - y
        distance = math.hypot(dx, dy) + 0.1
        if distance < radius:
            player.velocity[0] += dx / distance * 220
            player.velocity[1] += dy / distance * 160 - 90
            self.Hurt(2)

    def Hurt(self, amount):
        player = self.player
        if player.invulnerable > 0 or player.dead > 0 or self.scene.run.won:
            return
        player.hearts -= amount
        player.invulnerable = 1.1
        self.scene.fx.Shake(6)
        Sound.Play("hurt", 0.9)
        self.scene.hurtFlash = 1.0
        if player.hearts <= 0:
            self.Die()

    def Die(self):
        player, scene = self.player, self.scene
        player.hearts = 0
        player.dead = 1.8
        player.digging = False
        x, y = player.parentEntity.position
        scene.fx.Emit(x, y, 26, ((242, 179, 61), (63, 141, 156), (216, 72, 62), (255, 246, 208)), 130, 0.9, 3)
        player.parentEntity.GetComponent(SpriteRenderer).enabled = False
        Sound.Play("death", 0.9)
        scene.run.deaths += 1
        if scene.city.citizens:
            scene.Toast("You fell. Another hand picks up the drill.", RED)

    def Respawn(self, currentScene):
        city, player = currentScene.city, self.player
        if not city.citizens:
            return # The scene ends the run
        city.LoseCitizen(random.choice(city.citizens))
        houses = [b for b in city.buildings if b.kind == "house"] or [b for b in city.buildings if b.kind != "lantern"]
        safe = [b for b in houses if (b.y + 2) * TILE < currentScene.magmaY - 8]
        if safe:
            building = min(safe, key=lambda b: b.y)
            spot = [building.Center()[0], (building.y + 2) * TILE - HALF_H]
        else:
            spot = self.OpenSpot(self.lastSafe[0], min(self.lastSafe[1], currentScene.magmaY - 60))
        player.parentEntity.position[:] = spot
        player.velocity[:] = [0, 0]
        player.hearts = player.maxHearts
        player.steam = 1.0
        player.invulnerable = 2.5
        player.parentEntity.GetComponent(SpriteRenderer).enabled = True
        currentScene.fx.Sparks(*spot, 14)

    # ---------------------------------------------------------------- looks
    def Animate(self, player, dt):
        renderer = player.parentEntity.GetComponent(SpriteRenderer)
        speed = abs(player.velocity[0])
        player.animTime += dt
        if player.grounded:
            if speed > 15:
                name = ("run0", "run1", "run2", "run1")[int(player.animTime * 11) % 4]
            else:
                name = "idle" + str(int(player.animTime * 2.2) % 2)
        elif player.climbing:
            name = ("run0", "run2")[int(player.animTime * 8) % 2] if abs(player.velocity[1]) > 20 or speed > 15 else "idle0"
        else:
            name = "fly0"
        renderer.sprite = Art.Sprite("player_" + name, player.facingLeft)
        renderer.offset = [0, -1]
        renderer.enabled = player.dead <= 0 and not (player.invulnerable > 0 and int(player.invulnerable * 14) % 2)

    def DrawDrill(self, target, rendering):
        player = self.player
        if not player or not player.parentEntity.GetComponent(SpriteRenderer).enabled or self.scene.run.won:
            return
        ox, oy = rendering.Origin()
        x, y = player.parentEntity.position
        x, y = round(x - ox), round(y - oy)
        jab = random.uniform(-1, 1.5) if player.digging else 0
        frame = int(player.animTime * 26) % 2 if player.digging else 0
        surface = Art.Rotated(f"drill{frame}", math.degrees(math.atan2(-player.aim[1], player.aim[0])))
        cx = x + player.aim[0] * (8 + jab)
        cy = y + 3 + player.aim[1] * (8 + jab)
        target.blit(surface, (cx - surface.get_width() / 2, cy - surface.get_height() / 2))
        if player.digTarget and not self.scene.build.tool and not self.scene.frozen:
            tx, ty = player.digTarget
            bx, by = round(tx * TILE - ox), round(ty * TILE - oy)
            color = GOLD if player.digging else (190, 180, 200)
            for cx, cy, dx, dy in ((bx, by, 1, 1), (bx + 15, by, -1, 1), (bx, by + 15, 1, -1), (bx + 15, by + 15, -1, -1)):
                pygame.draw.line(target, color, (cx, cy), (cx + dx * 3, cy))
                pygame.draw.line(target, color, (cx, cy), (cx, cy + dy * 3))
        if player.steam < 0.99: # Steam gauge under the feet
            pygame.draw.rect(target, (22, 16, 28), (x - 9, y + 11, 18, 4))
            color = (196, 236, 245) if player.steam > 0.3 else RED
            target.fill(color, (x - 8, y + 12, max(1, int(16 * player.steam)), 2))
