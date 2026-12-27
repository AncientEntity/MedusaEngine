import math

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.components.actor import ActorComponent, FurnitureComponent, SonComponent, TenantComponent
from game.core import art

SON_ROWS = {"down": 0, "up": 1, "right": 2, "left": 2}


class MotionSystem(EntitySystem):
    """Slides everybody between cells and picks their pictures. It knows nothing about the rules."""
    def __init__(self, board):
        super().__init__([ActorComponent, SonComponent, TenantComponent, FurnitureComponent])
        self.removeOnHeadless = True
        self.board = board      # The RoomSystem, for where cells are
        self.son = 0

    def Update(self, currentScene):
        step = self.game.deltaTime
        now = pygame.time.get_ticks() / 1000
        for actor in currentScene.components[ActorComponent]:
            entity = actor.parentEntity
            if actor.target is None:
                continue
            actor.progress = min(1.0, actor.progress + step / actor.time)
            t = 1 - (1 - actor.progress) ** 2
            x = actor.origin[0] + (actor.target[0] - actor.origin[0]) * t
            y = actor.origin[1] + (actor.target[1] - actor.origin[1]) * t
            knock = math.sin(min(1, actor.progress) * math.pi) * 3
            actor.rattle = max(0, actor.rattle - step)
            shiver = (1 if int(now * 30) % 2 else -1) if actor.rattle else 0
            entity.position = [x + actor.nudge[0] * knock + shiver, y + actor.nudge[1] * knock]
            renderer = entity.GetComponent(SpriteRenderer)
            renderer.drawOrder = 10 + (y + actor.height / 2) / 100

        for son in currentScene.components[SonComponent]:
            actor = son.parentEntity.GetComponent(ActorComponent)
            moving = actor.progress < 1 and actor.nudge == (0, 0)
            son.shoving = max(0, son.shoving - step)
            frame = 0
            if son.shoving:
                frame = 3 + son.stride % 2
            elif moving:
                frame = 1 + son.stride % 2
            son.parentEntity.GetComponent(SpriteRenderer).sprite = art.Frame(f"son_{self.son}", frame, SON_ROWS[son.facing], 24, 32, son.facing == "left")

        for tenant in currentScene.components[TenantComponent]:
            tenant.groping = max(0, tenant.groping - step)
            row = 3 if tenant.groping else {"front": 0, "back": 1, "side": 2}[tenant.facing]
            speed = 12 if tenant.groping else 6 if tenant.hunting else 1.6
            tenant.parentEntity.GetComponent(SpriteRenderer).sprite = art.Frame("tenant", int(now * speed) % 4, row, 32, 48, tenant.flip and row == 2)

        for furniture in currentScene.components[FurnitureComponent]:
            name = "wardrobefull" if furniture.full else furniture.name
            furniture.parentEntity.GetComponent(SpriteRenderer).sprite = art.Get(f"item_{name}")
            if furniture.full and int(now * 10) % 37 == 0:
                furniture.parentEntity.GetComponent(ActorComponent).rattle = 0.25
