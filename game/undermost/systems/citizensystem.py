"""Moves the townsfolk about: pottering in a building, walking to work, or running from the magma."""
import random
from collections import deque

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.undermost.assets import Art
from game.undermost.components.gamecomponents import CitizenComponent
from game.undermost.constants import *

WALK_SPEED, RUN_AWAY_SPEED = 26, 95
SEARCH_LIMIT = 1100


class CitizenSystem(EntitySystem):
    def __init__(self):
        super().__init__([CitizenComponent])

    def Update(self, currentScene):
        dt = currentScene.dt
        if not dt:
            return
        searches = 1 # Path searches are the only slow part, so spread them over frames
        for citizen in currentScene.components[CitizenComponent][:]:
            entity = citizen.parentEntity
            if citizen.cheering:
                self.Cheer(citizen, entity, dt)
                continue
            if citizen.path:
                self.Follow(citizen, entity, dt)
            else:
                urgent = citizen.home is not None and citizen.at is None
                citizen.wait -= dt
                if searches and (urgent or citizen.wait <= 0):
                    searches -= 1
                    self.ChooseTrip(currentScene, citizen, entity, urgent)
                self.Potter(currentScene, citizen, entity, dt)
            citizen.animTime += dt
            moving = citizen.path or citizen.targetX is not None
            frame = int(citizen.animTime * 8) % 2 if moving else 0
            entity.GetComponent(SpriteRenderer).sprite = Art.Sprite(f"cit{citizen.look}_{frame}", citizen.facingLeft)

    def Cheer(self, citizen, entity, dt):
        citizen.animTime += dt
        hop = abs((citizen.animTime * 2.4 + citizen.look * 0.3) % 1 - 0.5) * 2
        entity.GetComponent(SpriteRenderer).offset = [0, -round((1 - hop) * 5)]
        entity.GetComponent(SpriteRenderer).sprite = Art.Sprite(f"cit{citizen.look}_0", citizen.look % 2 == 0)

    @staticmethod
    def Tile(entity):
        return int(entity.position[0] // TILE), int(entity.position[1] // TILE)

    def ChooseTrip(self, currentScene, citizen, entity, urgent):
        citizen.wait = random.uniform(5, 13)
        if urgent:
            goal = citizen.home
        else:
            options = [b for b in (citizen.job, citizen.job, citizen.home) if b and b is not citizen.at]
            goal = random.choice(options) if options else None
        if goal is None:
            return
        path = self.FindPath(currentScene.world, self.Tile(entity), goal, anyWay=urgent)
        if path:
            citizen.path, citizen.goal, citizen.at, citizen.targetX = path, goal, None, None
        elif urgent: # Cut off, so take the tunnels
            currentScene.fx.Steam(*entity.position, 5)
            entity.position[:] = [goal.Center()[0], (goal.y + 2) * TILE - 5]
            currentScene.fx.Steam(*entity.position, 5)
            citizen.at = goal

    # Breadth first search. Without anyWay they only go up and down inside buildings and scaffolding.
    def FindPath(self, world, start, goal, anyWay):
        targets = {(goal.x, goal.y + 1), (goal.x + 1, goal.y + 1)}
        cameFrom = {start: None}
        queue = deque([start])
        while queue and len(cameFrom) < SEARCH_LIMIT:
            current = queue.popleft()
            if current in targets:
                path = []
                while current:
                    path.append(current)
                    current = cameFrom[current]
                return path[::-1]
            x, y = current
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if (nx, ny) in cameFrom or world.Solid(nx, ny):
                    continue
                if not anyWay:
                    if ny == y and not world.Supports(nx, ny + 1) and not world.Climbable(nx, ny):
                        continue
                    if ny == y - 1 and not world.Climbable(x, y):
                        continue
                cameFrom[(nx, ny)] = current
                queue.append((nx, ny))
        return None

    def Follow(self, citizen, entity, dt):
        speed = RUN_AWAY_SPEED if citizen.goal is citizen.home and len(citizen.path) > 6 else WALK_SPEED * 1.6
        x, y = citizen.path[0]
        tx, ty = x * TILE + 8, (y + 1) * TILE - 5
        dx, dy = tx - entity.position[0], ty - entity.position[1]
        distance = max(abs(dx), abs(dy))
        if distance <= speed * dt:
            entity.position[:] = [tx, ty]
            citizen.path.pop(0)
            if not citizen.path:
                citizen.at, citizen.goal = citizen.goal, None
                citizen.targetX = None
        else:
            step = speed * dt / distance
            entity.position[0] += dx * step
            entity.position[1] += dy * step
            if abs(dx) > 1:
                citizen.facingLeft = dx < 0

    def Potter(self, currentScene, citizen, entity, dt):
        world = currentScene.world
        if citizen.at:
            floor = (citizen.at.y + 2) * TILE - 5
            low, high = citizen.at.x * TILE + 5, citizen.at.x * TILE + 27
        else: # Homeless: drop to the ground, and jump clear of the magma
            tx, ty = self.Tile(entity)
            if entity.position[1] > currentScene.magmaY - 10:
                entity.position[1] -= 60 * dt
                return
            floor = (ty + 1) * TILE - 5
            if not world.Supports(tx, ty + 1):
                entity.position[1] += 90 * dt
                return
            low, high = entity.position[0] - 10, entity.position[0] + 10
        entity.position[1] += (floor - entity.position[1]) * min(1, dt * 12)
        if citizen.targetX is None:
            if random.random() < dt * 0.6:
                citizen.targetX = random.uniform(low, high)
                if world.Solid(int(citizen.targetX // TILE), self.Tile(entity)[1]):
                    citizen.targetX = None
            return
        dx = citizen.targetX - entity.position[0]
        citizen.facingLeft = dx < 0
        if abs(dx) < 1 or (citizen.at and not low - 2 <= citizen.targetX <= high + 2):
            citizen.targetX = None
        else:
            entity.position[0] += max(-WALK_SPEED * dt, min(WALK_SPEED * dt, dx))
