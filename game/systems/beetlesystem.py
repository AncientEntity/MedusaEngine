import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game import assets
from game.components.battlecomponents import BeetleComponent
from game.course import SAND, TILE, COLUMNS, MOWN, BLUE, WIDTH, HEIGHT
from game.systems.soundsystem import SoundSystem

SPEED_ROUGH, SPEED_MOWN, SPEED_OWN, SPEED_SAND = 20.0, 29.0, 46.0, 12.0
SIGHT = 42                  # How far a beetle notices enemies
BITE_REACH = 11
BITE_TIME = 0.75
ARRIVE = 9                  # Close enough to where it was sent
CELL = 24                   # Size of the squares used to find neighbours quickly


class BeetleSystem(EntitySystem):
    """Walks beetles along mown grass, makes them fight whatever is near, and keeps them from standing on each other."""
    def __init__(self):
        super().__init__([BeetleComponent])
        self.cells = {}

    def Near(self, x, y, radius):
        cells, found = self.cells, []
        for cx in range(int((x - radius) // CELL), int((x + radius) // CELL) + 1):
            for cy in range(int((y - radius) // CELL), int((y + radius) // CELL) + 1):
                found += cells.get((cx, cy), ())
        return found

    def Rebuild(self, currentScene : Scene):
        self.cells = {}
        for beetle in currentScene.components[BeetleComponent]:
            x, y = beetle.parentEntity.position
            self.cells.setdefault((int(x // CELL), int(y // CELL)), []).append(beetle)

    def Update(self, currentScene : Scene):
        dt = currentScene.Delta()
        self.Rebuild(currentScene)
        for beetle in currentScene.components[BeetleComponent][:]:
            if beetle.health > 0:
                self.Live(currentScene, beetle, dt)

    def Live(self, scene, beetle, dt):
        position = beetle.parentEntity.position
        beetle.flash = max(beetle.flash - dt, 0)
        beetle.lunge = max(beetle.lunge - dt, 0)
        beetle.born = max(beetle.born - dt, 0)
        beetle.bite -= dt
        beetle.think -= dt
        if beetle.think <= 0:
            beetle.think = random.uniform(0.2, 0.3)
            beetle.foe = scene.combat.FindFoe(scene, beetle, SIGHT)

        moveX = moveY = 0.0
        foe = beetle.foe
        if foe and (foe.health <= 0 or not foe.parentEntity.IsAlive()):
            foe = beetle.foe = None
        if foe:
            dx, dy = foe.parentEntity.position[0] - position[0], foe.parentEntity.position[1] - position[1]
            distance = math.hypot(dx, dy) or 0.01
            if distance <= BITE_REACH + (foe.radius if hasattr(foe, "radius") else 0):
                beetle.heading = math.atan2(dy, dx)
                if beetle.bite <= 0 and beetle.born <= 0:
                    beetle.bite = BITE_TIME * random.uniform(0.9, 1.1)
                    beetle.lunge = 0.16
                    scene.combat.Bite(scene, beetle, foe)
            else:
                moveX, moveY = dx / distance, dy / distance
        elif beetle.order:
            moveX, moveY = self.Travel(scene, beetle, position)

        # Personal space
        pushX = pushY = 0.0
        for other in self.Near(position[0], position[1], 9):
            if other is beetle:
                continue
            ox, oy = position[0] - other.parentEntity.position[0], position[1] - other.parentEntity.position[1]
            gap = ox * ox + oy * oy
            if gap < 81:
                gap = math.sqrt(gap)
                if gap < 0.1:
                    ox, oy, gap = random.uniform(-1, 1), random.uniform(-1, 1), 1
                pushX += ox / gap * (9 - gap)
                pushY += oy / gap * (9 - gap)

        ground, turf = scene.course.GroundAt(*position), scene.course.TurfAt(*position)
        speed = SPEED_SAND if ground == SAND else SPEED_OWN if turf == beetle.team else SPEED_MOWN if turf == MOWN else SPEED_ROUGH
        if moveX or moveY:
            turn = (math.atan2(moveY, moveX) - beetle.heading + math.pi) % math.tau - math.pi
            beetle.heading += max(min(turn, 9 * dt), -9 * dt)
            beetle.step += speed * dt * 0.3
        dx = (moveX * speed + pushX * 5 + beetle.knock[0]) * dt
        dy = (moveY * speed + pushY * 5 + beetle.knock[1]) * dt
        fade = max(1 - 7 * dt, 0)
        beetle.knock[0] *= fade
        beetle.knock[1] *= fade
        self.Slide(scene.course, position, dx, dy)
        self.Show(scene, beetle)

    def Slide(self, course, position, dx, dy):
        x, y = position
        if self.Free(course, x + dx, y + dy):
            position[0], position[1] = x + dx, y + dy
        elif self.Free(course, x + dx, y):
            position[0] = x + dx
        elif self.Free(course, x, y + dy):
            position[1] = y + dy
        elif not self.Free(course, x, y):       # Pushed in somehow, so climb out
            away = [(x - ox, y - oy) for ox, oy, radius, _ in course.obstacles if (x - ox) ** 2 + (y - oy) ** 2 < (radius + 1) ** 2]
            if away:
                tx, ty = away[0]
            else:
                tx, ty = course.Reachable(x, y)
                tx, ty = tx - x, ty - y
            length = math.hypot(tx, ty)
            if length < 0.1:
                tx, ty, length = random.uniform(-1, 1), random.uniform(-1, 1), 1
            position[0] = min(max(x + tx / length, 5), WIDTH - 5)
            position[1] = min(max(y + ty / length, 5), HEIGHT - 5)

    def Free(self, course, x, y):
        if not course.IsWalkable(x, y):
            return False
        for ox, oy, radius, _ in course._nearObstacles.get((int(x) // TILE, int(y) // TILE), ()):
            if (x - ox) ** 2 + (y - oy) ** 2 < (radius + 1) ** 2:
                return False
        return True

    def Travel(self, scene, beetle, position):
        x, y = position
        gx, gy = beetle.order
        dx, dy = gx - x, gy - y
        distance = math.hypot(dx, dy)
        if distance < ARRIVE:
            beetle.order = None
            return 0.0, 0.0
        if distance < 22:
            # Give up politely if the spot is crowded with friends who already got there
            if any(o is not beetle and o.order is None and o.team == beetle.team and math.dist(o.parentEntity.position, (gx, gy)) < 7 for o in self.Near(gx, gy, 7)):
                beetle.order = None
            return dx / distance, dy / distance
        rx, ry = beetle.rally or beetle.order       # The whole group shares one map to the middle of its spots
        if math.hypot(rx - x, ry - y) < 48 and scene.course.IsClear(x, y, gx, gy):
            return dx / distance, dy / distance
        field = scene.course.Field(rx, ry, beetle.team, scene.clock)
        tile = int(y) // TILE * COLUMNS + int(x) // TILE
        first = field[tile]
        if first < 0 and scene.course.IsWalkable(gx, gy) and distance > 60:
            beetle.order = None             # No way there on foot
            return 0.0, 0.0
        if first < 0:
            return dx / distance, dy / distance
        second = field[first]
        target = second if second >= 0 else first
        ax, ay = (first % COLUMNS + 0.5) * TILE, (first // COLUMNS + 0.5) * TILE
        bx, by = (target % COLUMNS + 0.5) * TILE, (target // COLUMNS + 0.5) * TILE
        tx, ty = (ax + bx) / 2 - x, (ay + by) / 2 - y
        length = math.hypot(tx, ty) or 1
        return tx / length, ty / length

    def Show(self, scene, beetle):
        renderer = beetle.parentEntity.GetComponent(SpriteRenderer)
        frame = 2 if beetle.lunge > 0 else int(beetle.step) % 2
        name = "beetle_" + assets.TEAM_NAMES[beetle.team]
        frames = assets.White(name, 17, 17) if beetle.flash > 0 else assets.Frames(name, 17, 17)
        renderer.sprite = frames[frame * 16 + assets.Facing(beetle.heading)]
        hop = math.sin(beetle.born / 0.35 * math.pi) * 9 if beetle.born > 0 else 0
        reach = beetle.lunge * 14
        renderer.offset[0], renderer.offset[1] = math.cos(beetle.heading) * reach, math.sin(beetle.heading) * reach - hop


class CombatSystem(EntitySystem):
    """Finds enemies and deals damage, for beetles, plants and balls alike."""
    def __init__(self):
        super().__init__([BeetleComponent])

    def Beetles(self, team):
        return [b for b in self.scene.components.get(BeetleComponent, []) if b.team == team and b.health > 0]

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene

    def Structures(self, team):
        return [s for s in self.scene.structures.all if s.team == team and s.health > 0]

    def EnemiesNear(self, team, x, y, radius):
        found = []
        for beetle in self.scene.beetles.Near(x, y, radius):
            if beetle.team != team and beetle.health > 0:
                bx, by = beetle.parentEntity.position
                if (bx - x) ** 2 + (by - y) ** 2 <= radius * radius:
                    found.append(beetle)
        return found

    def StructuresNear(self, team, x, y, radius):
        found = []
        for structure in self.scene.structures.all:
            if structure.team != team and structure.health > 0:
                sx, sy = structure.parentEntity.position
                if (sx - x) ** 2 + (sy - y) ** 2 <= (radius + structure.radius) ** 2:
                    found.append(structure)
        return found

    def FindFoe(self, scene, beetle, sight):
        x, y = beetle.parentEntity.position
        best, bestScore = None, 1e9
        for other in self.EnemiesNear(beetle.team, x, y, sight):
            ox, oy = other.parentEntity.position
            score = math.hypot(ox - x, oy - y) - (6 if other is beetle.foe else 0)
            if score < bestScore:
                best, bestScore = other, score
        if best:
            return best
        for structure in self.StructuresNear(beetle.team, x, y, 26):
            sx, sy = structure.parentEntity.position
            score = math.hypot(sx - x, sy - y) + (10 if structure.kind == "tee" else 0)
            if score < bestScore:
                best, bestScore = structure, score
        return best

    def Bite(self, scene, beetle, foe):
        SoundSystem.Play(f"bite{random.randrange(3)}", 0.35, 0.07)
        if isinstance(foe, BeetleComponent):
            self.HurtBeetle(scene, foe, 1)
        else:
            self.HurtStructure(scene, foe, 0.15 if foe.kind == "nest" else 1, scene.commanders[beetle.team])

    def HurtBeetle(self, scene, beetle, damage):
        if beetle.health <= 0:
            return
        beetle.health -= damage
        beetle.flash = 0.09
        if beetle.health > 0:
            return
        x, y = beetle.parentEntity.position
        color = assets.TEAM_COLORS[beetle.team]
        SoundSystem.Play("squish", 0.5, 0.06)
        scene.effects.Burst(x, y, [color, color, (70, 54, 78), (226, 255, 184)], 11, 55, 80, 0.8)
        scene.commanders[beetle.team].lost += 1
        scene.DeleteEntity(beetle.parentEntity)

    def HurtStructure(self, scene, structure, damage, commander):
        if structure.health <= 0 or scene.phase != "play":
            return
        structure.health -= damage
        structure.flash = 0.09
        x, y = structure.parentEntity.position
        if structure.kind == "nest":
            if damage >= 5:
                SoundSystem.Play("queenhit")
                scene.effects.Shake(5)
                scene.effects.Say(x, y - 34, f"-{int(damage)}", assets.BAD if structure.team == BLUE else assets.GOLD, 20)
                scene.effects.Burst(x, y, [(164, 120, 80), (128, 90, 66), assets.TEAM_COLORS[structure.team]], 24, 80, 120)
            if structure.team == BLUE and structure.alarm <= 0:
                structure.alarm = 7
                SoundSystem.Play("alarm", 0.7)
                if damage < 5:          # A holed ball has bigger words of its own
                    scene.effects.Say(x + 10, y - 44, "Nest under attack!", assets.BAD, 10, 1.6)
            if structure.health <= 0:
                structure.health = 0
                scene.NestFell(structure)
        elif structure.health <= 0:
            SoundSystem.Play("squish" if structure.kind == "spitter" else "bounce", 0.8)
            scene.effects.Burst(x, y, [(60, 140, 72), (96, 66, 56), assets.CREAM, assets.TEAM_COLORS[structure.team]], 14, 60, 90)
            self.Remove(scene, structure)

    def Remove(self, scene, structure):
        structure.health = 0
        scene.DeleteEntity(structure.parentEntity)
