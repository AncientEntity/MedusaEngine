import math

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game import assets, prefabs
from game.components.battlecomponents import BallComponent
from game.course import MOWN, WIDTH, HEIGHT
from game.systems.soundsystem import SoundSystem

EVERY = 42.0
WARNING = 4.0
SPEED = 92.0
HALF_WIDTH = 25


class MowerSystem(EntitySystem):
    """The last machine on the links. It drives down the middle on a timer and flattens anything in its way."""
    def __init__(self):
        super().__init__([BallComponent])
        self.x = WIDTH / 2
        self.y = None           # None while it is away
        self.timer = 26.0       # The first visit comes sooner
        self.warned = False
        self.entity = None
        self.frame = 0.0

    def Warning(self):          # 0 to 1 while the bell rings, otherwise None
        return 1 - self.timer / WARNING if self.y is None and self.timer < WARNING else None

    def Update(self, currentScene : Scene):
        dt = currentScene.Delta()
        if dt <= 0 or currentScene.phase != "play":
            return
        if self.y is None:
            self.timer -= dt
            if self.timer < WARNING and not self.warned:
                self.warned = True
                SoundSystem.Play("bell")
                currentScene.effects.Say(self.x, 60, "Mower coming!", assets.BAD, 20, 2.5)
            if self.timer <= 0:
                self.y = -40.0
                self.entity = currentScene.CreateEntity("Mower", [self.x, self.y], [SpriteRenderer(assets.Frames("mower", 58, 56)[0], prefabs.ORDER_MOWER)])
                SoundSystem.Play("mower")
            return

        self.y += SPEED * dt
        self.frame += dt * 14
        self.entity.position = [self.x + math.sin(self.frame * 3) * 0.6, self.y]
        self.entity.GetComponent(SpriteRenderer).sprite = assets.Frames("mower", 58, 56)[int(self.frame) % 2]
        currentScene.effects.Shake(1.2)
        currentScene.effects.Burst(self.x - 20, self.y + 24, [(112, 174, 82), (134, 192, 94)], 1, 60, 80)
        currentScene.effects.Burst(self.x + 20, self.y + 24, [(112, 174, 82), (134, 192, 94)], 1, 60, 80)
        for offset in (-18, -9, 0, 9, 18):
            if 0 < self.y < HEIGHT:
                currentScene.Mow(self.x + offset, self.y, 9, MOWN)

        for team in currentScene.commanders:
            for beetle in currentScene.combat.EnemiesNear(team, self.x, self.y + 6, 40):
                bx, by = beetle.parentEntity.position
                if abs(bx - self.x) < HALF_WIDTH and abs(by - self.y - 6) < 24:
                    currentScene.combat.HurtBeetle(currentScene, beetle, 99)
        for structure in currentScene.structures.all[:]:
            sx, sy = structure.parentEntity.position
            if structure.kind != "nest" and structure.health > 0 and abs(sx - self.x) < HALF_WIDTH and abs(sy - self.y - 6) < 22:
                currentScene.combat.HurtStructure(currentScene, structure, 99, None)
        for ball in currentScene.components[BallComponent]:
            roll = ball.roll
            if roll.air <= 0 and abs(roll.x - self.x) < HALF_WIDTH + 3 and abs(roll.y - self.y) < 28:
                roll.vx = math.copysign(170, roll.x - self.x or 1)      # Pinged aside
                SoundSystem.Play("bounce")
        if self.y > HEIGHT + 40:
            currentScene.DeleteEntity(self.entity)
            self.entity, self.y, self.warned = None, None, False
            self.timer = EVERY
