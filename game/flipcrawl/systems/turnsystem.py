"""The roguelike half: monsters on a grid, who move only when the player flips."""
import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.flipcrawl import assets, difficulty
from game.flipcrawl.audio import Sfx
from game.flipcrawl.components.gameplay import MonsterComponent, BossComponent
from game.flipcrawl.monsters import KINDS, FLIGHT
from game.flipcrawl.pinball import Disc
from game.flipcrawl.settings import *


class TurnSystem(EntitySystem):
    def __init__(self):
        super().__init__([MonsterComponent])     # Includes bosses
        self.monsters = []
        self.moatLeft = 0
        self.turnFlash = 0.0
        self.skippedFlash = 0.0
        self._scene = None

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene

    # ------------------------------------------------------------ grid
    def Occupant(self, col, row):
        for monster in self.monsters:
            if monster.dead:
                continue
            if monster.isBoss:
                if abs(monster.col - col) <= 1 and 0 <= row - monster.row <= 1:
                    return monster
            elif monster.col == col and monster.row == row:
                return monster
        return None

    def IsFree(self, col, row):
        if not (0 <= col < COLS and 0 <= row < ROWS) or (row == 0 and col in (0, COLS - 1)):
            return False
        if self.Occupant(col, row):
            return False
        return not any(f.col == col and f.row == row for f in self._scene.pinball.fixtures)

    def FreeCells(self, rows):
        cells = [(col, row) for row in rows for col in range(COLS) if self.IsFree(col, row)]
        balls = [c.ball for c in self._scene.pinball.balls]
        def Clear(cell):
            x, y = CellCenter(*cell)
            return all(math.hypot(ball.x - x, ball.y - y) > 26 for ball in balls)
        return [cell for cell in cells if Clear(cell)]

    # ------------------------------------------------------------ making monsters
    def Spawn(self, kindName, col, row, drop=True):
        bonus = 1 if self._scene.run.curse >= 4 and kindName not in ("bolt", "orb", "egg", "slimelet") else 0
        position = CellCenter(col, row)
        disc = Disc(position[0], position[1], KINDS[kindName].radius, 0.75)
        monster = MonsterComponent(kindName, col, row, disc, bonus)
        disc.owner = monster
        disc.solid = not drop
        monster.dropTime = random.uniform(0.3, 0.55) if drop else 0
        self._scene.CreateEntity(monster.kind.name, position,
                                 [SpriteRenderer(assets.Monster(kindName, 0), ORDER_MONSTER), monster])
        self._scene.pinball.table.discs.append(disc)
        self.monsters.append(monster)
        self._scene.hud.ShowFoe(kindName)
        return monster

    def SpawnBoss(self, boss):
        hp = int(boss.hp * (1.35 if self._scene.run.curse >= 2 else 1) * difficulty.Current().bossHealth)
        position = self._BossPosition(6, 1)
        disc = Disc(position[0], position[1], 18, 0.8)
        monster = BossComponent(boss, 6, 1, disc, hp)
        disc.owner = monster
        disc.solid = False
        monster.dropTime = 0.8
        self._scene.CreateEntity(boss.title, position,
                                 [SpriteRenderer(assets.Monster("boss_" + boss.name, 0), ORDER_MONSTER), monster])
        self._scene.pinball.table.discs.append(disc)
        self.monsters.append(monster)
        return monster

    @staticmethod
    def _BossPosition(col, row):
        x, y = CellCenter(col, row)
        return [x, y + CELL / 2]

    # ------------------------------------------------------------ turns
    def OnFlip(self):
        """Every press of a flipper lands here."""
        scene = self._scene
        if scene.director.state != "fight" or not scene.pinball.balls:
            return
        scene.run.turns += 1
        if scene.run.Has("hourglass") and scene.run.turns % 4 == 0:
            self.skippedFlash = 0.5
            scene.fx.Float(112, 236, "TIME HELD", Pal.SKY)
            Sfx("frost", 0.5)
            return
        self.turnFlash = 0.25
        Sfx("turn", 0.7)
        scene.director.OnTurn()
        pinball = scene.pinball
        if pinball.tilt:
            pinball.tilt -= int(math.copysign(1, pinball.tilt))
        for side in (0, 1):
            if not pinball.kickbacks[side] and scene.run.Has("gargoyle"):
                pinball.kickbackTurns[side] -= 1
                if pinball.kickbackTurns[side] <= 0:
                    pinball.kickbacks[side] = True
        # Lowest first, so a column marches down together.
        for monster in sorted(self.monsters, key=lambda m: -m.row):
            if monster.dead or monster not in self.monsters:
                continue
            monster.turnsAlive += 1
            if monster.burning > 0:
                monster.burning -= 1
                scene.fx.Burst(monster.disc.x, monster.disc.y, Pal.ORANGE, 8, 60, up=True)
                if self.Damage(monster, 1, None):
                    continue
            if monster.frozen > 0:
                monster.frozen -= 1
                continue
            if monster.isBoss:
                self._BossTurn(monster)
            elif monster.turnsAlive % monster.kind.every == 0:
                monster.kind.act(monster, self)

    def TurnsUntilAct(self, monster):
        every = monster.kind.every
        return every - monster.turnsAlive % every

    def WillStrike(self, monster):
        if monster.isBoss or monster.frozen > 0:
            return False
        if monster.kindName in ("bolt", "orb"):
            return monster.row + FLIGHT[monster.kindName] >= ROWS
        if monster.row + 1 < ROWS or monster.kindName in ("archer", "necro", "egg"):
            return False
        if monster.kindName in ("shroom", "spider"):
            return monster.turnsAlive % 2 == 1
        return self.TurnsUntilAct(monster) == 1

    # ------------------------------------------------------------ actions, used by game.monsters
    def MoveTo(self, monster, col, row):
        monster.col, monster.row = col, row
        monster.fromPos = (monster.disc.x, monster.disc.y)
        monster.moveTime = 0.0

    def KnockBack(self, monster):
        """Surviving a hit from below still costs it a row."""
        if not monster.isBoss and self.IsFree(monster.col, monster.row - 1):
            self.MoveTo(monster, monster.col, monster.row - 1)

    def Strike(self, monster):
        """It got past the last row, and hits the hero."""
        scene = self._scene
        x, y = monster.disc.x, monster.disc.y
        self._Remove(monster)
        if self.moatLeft > 0:
            self.moatLeft -= 1
            scene.fx.Burst(x, 226, Pal.FOG, 20, 120, up=True)
            scene.fx.Float(x, 214, "MOAT!", Pal.SKY)
            Sfx("break")
            return
        scene.fx.Bolt((x, y), (112, 290), Pal.RED)
        scene.fx.Burst(x, 226, Pal.RED, 20, 120)
        if scene.director.Forgives():
            return
        scene.director.Hurt(monster.kind.strike, monster.kind.name)

    def Shoot(self, monster, kindName, col, row):
        while row < ROWS and not self.IsFree(col, row):
            row += 1
        if row >= ROWS:
            return
        shot = self.Spawn(kindName, col, row, drop=False)
        shot.fromPos = (monster.disc.x, monster.disc.y)
        shot.moveTime = 0.0
        self._scene.fx.Burst(monster.disc.x, monster.disc.y + 8, Pal.GOLD, 6, 60)
        Sfx("shoot")

    def Web(self, monster):
        controls = self._scene.controls
        sides = [side for side in (0, 1) if not controls.webbed[side]]
        if not sides:
            return
        side = random.choice(sides)
        controls.webbed[side] = True
        flipper = self._scene.pinball.table.flippers[side]
        self._scene.fx.Bolt((monster.disc.x, monster.disc.y), (flipper.x - flipper.side * 20, flipper.y + 6), Pal.WHITE)
        self._scene.fx.Float(flipper.x - flipper.side * 20, flipper.y - 12, "WEBBED", Pal.WHITE)
        self._scene.director.Hint("web")
        Sfx("web")

    def Mend(self, monster, amount):
        monster.hp = min(monster.maxHp, monster.hp + amount)
        self._scene.fx.Burst(monster.disc.x, monster.disc.y, Pal.GREEN, 5, 30, up=True)

    def Summon(self, monster, kindName, count=1):
        near = [(monster.col + dc, monster.row + dr) for dr in (1, 2, 0) for dc in (-1, 1, 0, -2, 2)]
        near = [cell for cell in near if self.IsFree(*cell)]
        for cell in near[:count]:
            self.Spawn(kindName, *cell)
            self._scene.fx.Bolt((monster.disc.x, monster.disc.y), CellCenter(*cell), Pal.VIOLET)
        if near:
            Sfx("summon")

    def Transform(self, monster, kindName):
        self._Remove(monster)
        self._scene.fx.Burst(monster.disc.x, monster.disc.y, Pal.BONE, 14, 90)
        self.Spawn(kindName, monster.col, monster.row, drop=False)
        Sfx("hatch")

    def _SpawnMany(self, kindName, count, rows):
        cells = self.FreeCells(rows)
        random.shuffle(cells)
        for cell in cells[:count]:
            self.Spawn(kindName, *cell)

    def _BossTurn(self, boss):
        scene = self._scene
        move = boss.NextMove()
        boss.moveIndex += 1
        boss.guard = False
        busy = sum(1 for m in self.monsters if not m.isBoss)
        if move == "slide":
            options = [c for c in range(2, COLS - 2) if 2 <= abs(c - boss.col) <= 4]
            self._BossMove(boss, random.choice(options))
        elif move == "blink":
            scene.fx.Burst(boss.disc.x, boss.disc.y, Pal.VIOLET, 30, 120)
            options = [c for c in range(2, COLS - 2) if abs(c - boss.col) >= 3]
            self._BossMove(boss, random.choice(options), row=random.choice((0, 1, 2)))
            boss.moveTime = 0.7
            Sfx("blink")
        elif move == "guard":
            boss.guard = True
            Sfx("clang")
            scene.fx.Ring(boss.disc.x, boss.disc.y, Pal.SKY, 34)
        elif move == "web":
            self.Web(boss)
        elif move == "tilt":
            scene.pinball.tilt = random.choice((-4, 4))
            scene.fx.Shake(8)
            scene.fx.Banner("TILT!", Pal.PINK)
            Sfx("tilt")
        elif move in ("bolts", "orbs"):
            kindName = "bolt" if move == "bolts" else "orb"
            for offset in (-2, 0, 2) if boss.raging else (-2, 2):
                self.Shoot(boss, kindName, max(0, min(COLS - 1, boss.col + offset)), boss.row + 2)
        elif busy < 9:
            kindName, count = {"summon": ("skeleton", 2), "eggs": ("egg", 2), "bats": ("bat", 2),
                               "ghosts": ("ghost", 2)}.get(move, (None, 0))
            if kindName:
                self._SpawnMany(kindName, count + (1 if boss.raging else 0), range(1, 5))
                Sfx("summon")

    def _BossMove(self, boss, col, row=None):
        row = boss.row if row is None else row
        # Shove aside whatever stands where it is going.
        for monster in self.monsters[:]:
            if not monster.isBoss and abs(monster.col - col) <= 1 and 0 <= monster.row - row <= 1:
                cells = self.FreeCells(range(row + 2, row + 5))
                if cells:
                    self.MoveTo(monster, *min(cells, key=lambda c: abs(c[0] - monster.col) + abs(c[1] - monster.row)))
                else:
                    self._Remove(monster)
        self.MoveTo(boss, col, row)

    # ------------------------------------------------------------ harm
    def Damage(self, monster, amount, ballComponent):
        """Returns True if it died."""
        scene = self._scene
        if monster.dead:
            return True
        monster.hp -= amount
        monster.flash = 0.1
        x, y = monster.disc.x, monster.disc.y
        big = amount >= 3
        scene.fx.Float(x + random.randint(-4, 4), y - 10, str(amount), Pal.GOLD if big else Pal.WHITE, big)
        if monster.hp > 0:
            if monster.isBoss and not monster.raging and monster.hp <= monster.maxHp / 2:
                monster.raging = True
                monster.moveIndex = 0
                scene.fx.Banner("ENRAGED", Pal.RED)
                scene.fx.Shake(8)
                Sfx("roar")
            return False
        self._Kill(monster, ballComponent)
        return True

    def _Kill(self, monster, ballComponent):
        scene = self._scene
        run = scene.run
        x, y = monster.disc.x, monster.disc.y
        self._Remove(monster)
        if monster.isBoss:
            run.score += monster.boss.score
            run.kills += 1
            scene.director.OnBossDead(monster)
            return
        combo = 1
        if ballComponent:
            ballComponent.combo += 1
            combo = ballComponent.combo
        run.bestCombo = max(run.bestCombo, combo)
        run.score += monster.kind.score * combo
        color = {"slime": Pal.GREEN, "slimelet": Pal.GREEN, "ghost": Pal.SKY, "bat": Pal.VIOLET,
                 "brute": Pal.ORANGE, "shroom": Pal.RED}.get(monster.kindName, Pal.BONE)
        scene.fx.Burst(x, y, color, 16, 120)
        scene.fx.Poof(x, y)
        Sfx("kill" + str(min(4, combo)))
        if monster.kindName in ("bolt", "orb"):
            return
        run.kills += 1
        if combo >= 2:
            scene.fx.Float(x, y - 20, f"COMBO x{combo}", Pal.ORANGE)
        gold = monster.kind.gold + (combo - 1)
        if run.Has("lucky"):
            gold = math.ceil(gold * 1.5)
        scene.director.GiveGold(gold, x, y, quiet=True)
        if run.Has("fang") and run.kills % 10 == 0 and run.Heal(1):
            scene.fx.Float(x, y - 28, "+1 HEART", Pal.RED)
            Sfx("heal")
        if monster.kindName == "slime":
            cells = [(monster.col + d, monster.row) for d in (-1, 1, 0) if self.IsFree(monster.col + d, monster.row)]
            for cell in cells[:2]:
                half = self.Spawn("slimelet", *cell, drop=False)
                half.fromPos = (x, y)
                half.moveTime = 0.0
                half.hitCooldown = 0.35

    def _Remove(self, monster):
        monster.dead = True
        if monster in self.monsters:
            self.monsters.remove(monster)
        discs = self._scene.pinball.table.discs
        if monster.disc in discs:
            discs.remove(monster.disc)
        self._scene.DeleteEntity(monster.parentEntity)

    def KillAll(self):
        for monster in self.monsters[:]:
            self._scene.fx.Burst(monster.disc.x, monster.disc.y, Pal.BONE, 12, 100)
            self._Remove(monster)

    def Zap(self, x, y, damage):
        targets = [m for m in self.monsters if not m.dead and m.dropTime <= 0]
        if not targets:
            return
        target = min(targets, key=lambda m: math.hypot(m.disc.x - x, m.disc.y - y))
        self._scene.fx.Bolt((x, y), (target.disc.x, target.disc.y), Pal.SKY)
        Sfx("zap")
        self.Damage(target, damage, None)

    def Explode(self, fixture):
        scene = self._scene
        x, y = fixture.parentEntity.position
        scene.pinball.RemoveFixture(fixture)
        strong = scene.run.Has("keg")
        radius = 44 if strong else 34
        damage = 4 if strong else 3
        scene.fx.Ring(x, y, Pal.ORANGE, radius + 6)
        scene.fx.Burst(x, y, Pal.ORANGE, 34, 200)
        scene.fx.Burst(x, y, Pal.GOLD, 20, 130)
        scene.fx.Shake(8)
        scene.clock.HitStop(0.07)
        Sfx("explode")
        for monster in self.monsters[:]:
            if math.hypot(monster.disc.x - x, monster.disc.y - y) < radius + monster.disc.radius:
                self.Damage(monster, damage, None)
        for other in scene.pinball.fixtures[:]:
            ox, oy = other.parentEntity.position
            if other in scene.pinball.fixtures and other.kind == "keg" and math.hypot(ox - x, oy - y) < radius + 8:
                self.Explode(other)

    # ------------------------------------------------------------ animation
    def Update(self, currentScene : Scene):
        dt = currentScene.clock.dt
        time = currentScene.clock.time
        self.turnFlash = max(0, self.turnFlash - dt)
        self.skippedFlash = max(0, self.skippedFlash - dt)
        for monster in self.monsters:
            monster.flash = max(0, monster.flash - dt)
            monster.hitCooldown = max(0, monster.hitCooldown - dt)
            monster.recoil[0] *= max(0, 1 - dt * 14)
            monster.recoil[1] *= max(0, 1 - dt * 14)
            home = self._BossPosition(monster.col, monster.row) if monster.isBoss else CellCenter(monster.col, monster.row)
            hop = 0
            if monster.dropTime > 0:
                monster.dropTime = max(0, monster.dropTime - dt)
                hop = -(monster.dropTime ** 2) * 700
                if monster.dropTime == 0:
                    currentScene.fx.Dust(home[0], home[1] + 7)
                    if monster.isBoss:
                        currentScene.fx.Shake(9)
                        Sfx("roar")
            elif monster.moveTime < 1 and monster.fromPos:
                monster.moveTime = min(1, monster.moveTime + dt / 0.16)
                t = monster.moveTime
                ease = 1 - (1 - t) ** 2
                home = [monster.fromPos[0] + (home[0] - monster.fromPos[0]) * ease,
                        monster.fromPos[1] + (home[1] - monster.fromPos[1]) * ease]
                if monster.kindName not in ("bolt", "orb"):
                    hop = -math.sin(t * math.pi) * 5
            monster.disc.x, monster.disc.y = home
            monster.disc.solid = monster.dropTime <= 0 and not monster.ethereal
            entity = monster.parentEntity
            entity.position[0] = home[0] + monster.recoil[0]
            entity.position[1] = home[1] + monster.recoil[1] + hop

            frame = int(time * 2.6 + monster.animOffset * 2) % 2
            style = "flash" if monster.flash > 0 else "faint" if monster.ethereal else "frost" if monster.frozen else None
            entity.GetComponent(SpriteRenderer).sprite = assets.Monster(monster.kindName, frame, style)
