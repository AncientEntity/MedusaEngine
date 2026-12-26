"""Runs the climb: builds rooms, sends in waves, hands out rewards, opens doors, and ends the run."""
import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.flipcrawl import assets, difficulty
from game.flipcrawl.audio import Sfx, Music
from game.flipcrawl.components.gameplay import FixtureComponent, PedestalComponent, DoorComponent
from game.flipcrawl.monsters import BOSSES
from game.flipcrawl.pinball import Disc
from game.flipcrawl.relics import RELICS
from game.flipcrawl.rooms import ACT_NAMES, DOORS, ROOMS_PER_ACT
from game.flipcrawl.savedata import save
from game.flipcrawl.settings import *

HINTS = {
    "launch": "Press A, D or SPACE to launch!",
    "flip": "A and D (or arrows) swing the swords",
    "turn": "EVERY FLIP IS A TURN: monsters step!",
    "hold": "HOLD a sword up to catch the ball. Free!",
    "aim": "Let it roll: the dots show your aim",
    "line": "Don't let them cross the red line",
    "charge": "Bumpers charge your next hit",
    "nudge": "W or UP: nudge the table (3 a room)",
    "relic": "Hit the relic you want",
    "door": "Shoot the ball through a door",
    "web": "Webbed! One press cuts it free",
}

# item: (name, text, icon) for things on pedestals that aren't relics
GOODS = {
    "potion": ("Red Potion", "Heal 2 hearts.", "potion"),
    "meal": ("Campfire", "Rest. Heal 3 hearts.", "rest"),
    "toughen": ("Train", "+1 max heart, and heal 1.", "iron"),
}


def ItemInfo(item):
    if item in GOODS:
        return GOODS[item]
    return RELICS[item][0], RELICS[item][1], item


class DirectorSystem(EntitySystem):
    def __init__(self):
        super().__init__([DoorComponent])
        self.phase = "enter"             # fight, clearing, reward, doors, enter, dead, won
        self.awaitingLaunch = False
        self.launchTime = 0.0
        self.aim = 0.0
        self.armed = False               # Prizes and doors wait until the ball has come back to a flipper
        self.pedestals = []
        self.doors = []
        self.waves = []
        self.turnsSinceWave = 0
        self.boss = None
        self.netUsed = False
        self._timer = 0.0
        self._waveDelay = 0.0
        self._pan = 0.0
        self._oldRoom = None
        self._floor = None
        self._walls = None
        self._hintsShown = set()
        self.hint = ""
        self.hintTime = 0.0
        self._hintQueue = []
        self._endShown = False
        self._forgiven = 0
        self._scene = None

    @property
    def state(self):
        return "launch" if self.awaitingLaunch and self.phase not in ("dead", "won") else self.phase

    def AcceptsInput(self):
        return self.state in ("fight", "clearing", "reward", "doors", "launch")

    # ------------------------------------------------------------ set up
    def OnEnable(self, currentScene : Scene):
        scene = self._scene = currentScene
        self._floor = SpriteRenderer(None, ORDER_FLOOR)
        self._walls = SpriteRenderer(None, ORDER_WALLS)
        scene.CreateEntity("Floor", [112, 160], [self._floor])
        scene.CreateEntity("Walls", [112, 160], [self._walls])
        self.BuildRoom(scene.run.room)
        self._StartRoom()
        self.BeginLaunch(0.6)
        self.Hint("launch")

    def BuildRoom(self, room):
        scene = self._scene
        run = scene.run
        run.room = room
        pinball = scene.pinball
        self._ClearTable()
        self._floor.sprite = assets.Picture(f"floor{room.act}")
        self._walls.sprite = assets.Picture(f"walls{room.act}")
        pinball.kickbacks = [True, True]
        pinball.tilt = 0
        scene.controls.webbed = [False, False]
        run.nudges = run.MaxNudges()
        scene.turns.moatLeft = 2 if run.Has("moat") else 0
        self.netUsed = False
        self.turnsSinceWave = 0
        self.boss = None

        solids = {"B": ("bumper", 9), "o": ("pillar", 7.5), "K": ("keg", 7), "C": ("chest", 7)}
        layout = room.Layout()
        for index, line in enumerate(layout):
            for col, char in enumerate(line):
                if char in solids:
                    self._AddFixture(*solids[char], col, index + 2)
        if run.Has("keg") and room.IsFight():
            cells = [(c, r) for r in range(4, 8) for c in range(2, 11)
                     if all(max(abs(f.col - c), abs(f.row - r)) >= 2 for f in pinball.fixtures)]
            for cell in random.sample(cells, min(2, len(cells))):
                self._AddFixture("keg", 7, *cell)

        self.waves = room.Waves(run.curse, difficulty.Current().waveSize)
        for index, nextRoom in enumerate(room.Next()):
            if nextRoom:
                self._AddDoor(index, nextRoom)

    def _AddFixture(self, kind, radius, col, row):
        pinball = self._scene.pinball
        position = CellCenter(col, row)
        disc = Disc(position[0], position[1], radius, 0.65, 230 if kind == "bumper" else 0)
        fixture = FixtureComponent(kind, col, row, disc)
        disc.owner = fixture
        sprite = assets.Frame("bumper", 0, 20) if kind == "bumper" else assets.Picture(kind)
        self._scene.CreateEntity(kind.title(), position, [SpriteRenderer(sprite, ORDER_STATIC), fixture])
        pinball.table.discs.append(disc)
        pinball.fixtures.append(fixture)

    def _AddDoor(self, index, room):
        x = DOOR_X[index]
        act = self._scene.run.room.act
        icon = SpriteRenderer(None, ORDER_WALLS + 2)
        iconEntity = self._scene.CreateEntity("DoorIcon", [x, 16], [icon])
        door = DoorComponent(index, room, iconEntity)
        self._scene.CreateEntity("Door", [x, 13], [SpriteRenderer(assets.Picture(f"door{act}"), ORDER_WALLS + 1), door])
        self.doors.append(door)

    def _ClearTable(self):
        scene = self._scene
        for fixture in scene.pinball.fixtures[:]:
            scene.pinball.RemoveFixture(fixture)
        self._RemovePedestals()
        for door in self.doors:
            scene.DeleteEntity(door.icon)
            scene.DeleteEntity(door.parentEntity)
        self.doors = []

    def _RemovePedestals(self, poof=False):
        discs = self._scene.pinball.table.discs
        for pedestal in self.pedestals:
            if pedestal.disc in discs:
                discs.remove(pedestal.disc)
            if poof:
                self._scene.fx.Poof(pedestal.disc.x, pedestal.disc.y)
            self._scene.DeleteEntity(pedestal.icon)
            self._scene.DeleteEntity(pedestal.parentEntity)
        self.pedestals = []

    def _StartRoom(self):
        """The hero has arrived."""
        scene = self._scene
        room = scene.run.room
        if room.kind == "boss":
            self.phase = "fight"
            boss = BOSSES[room.act]
            self.boss = scene.turns.SpawnBoss(boss)
            scene.fx.Banner(boss.title, Pal.RED, 2.6)
            Music("boss")
        elif room.IsFight():
            self.phase = "fight"
            self._SpawnWave()
            if room.step == 0:
                scene.fx.Banner(ACT_NAMES[room.act].upper(), Pal.GOLD, 2.6)
            elif room.kind == "elite":
                scene.fx.Banner("ELITE ROOM", Pal.RED, 1.6)
            else:
                scene.fx.Banner(f"ROOM {room.Number()}", Pal.BONE, 1.2)
            Music(f"act{room.act}", True)
        else:
            Music(f"act{room.act}", False)
            if room.kind == "shop":
                scene.fx.Banner("YOU BREAK IT, YOU BUY IT", Pal.GOLD, 2.4)
                offers = self._RollRelics(3, 0.35)
                for x, item in zip((40, 88, 136, 184), offers + ["potion"]):
                    price = 20 if item == "potion" else 70 if RELICS[item][2] else 45
                    price = price * (3 + room.act) // 4
                    self._AddPedestal(item, x, 112, price * (2 if scene.run.curse >= 5 else 1))
            else:
                scene.fx.Banner("A QUIET CAMP", Pal.ORANGE, 2.0)
                self._AddPedestal("meal", 72, 112, 0)
                self._AddPedestal("toughen", 152, 112, 0)
                self.phase = "reward"       # Doors open once one is taken
                self.armed = False
                return
            self._OpenDoors()

    # ------------------------------------------------------------ prizes
    def _RollRelics(self, count, rareChance, forceRare=False):
        pool = self._scene.run.Unowned()
        random.shuffle(pool)
        rares = [r for r in pool if RELICS[r][2]]
        commons = [r for r in pool if not RELICS[r][2]]
        picks = []
        for index in range(count):
            wantRare = random.random() < rareChance or (forceRare and index == 0)
            source = rares if (wantRare and rares) or not commons else commons
            if source:
                picks.append(source.pop())
        random.shuffle(picks)
        return picks

    def _AddPedestal(self, item, x, y, price):
        scene = self._scene
        icon = scene.CreateEntity("Prize", [x, y - 14], [SpriteRenderer(assets.Icon(ItemInfo(item)[2]), ORDER_MONSTER)])
        disc = Disc(x, y - 6, 11, 0.6)
        disc.solid = False
        pedestal = PedestalComponent(item, price, disc, icon)
        disc.owner = pedestal
        scene.CreateEntity("Pedestal", [x, y], [SpriteRenderer(assets.Picture("pedestal"), ORDER_STATIC), pedestal])
        scene.pinball.table.discs.append(disc)
        self.pedestals.append(pedestal)
        scene.fx.Poof(x, y)

    def OnPedestal(self, pedestal, speed):
        """The ball hit a prize. Returns False, so it bounces."""
        scene = self._scene
        run = scene.run
        if pedestal.cooldown > 0 or pedestal not in self.pedestals:
            return pedestal not in self.pedestals
        x, y = pedestal.disc.x, pedestal.disc.y
        if pedestal.price > run.gold:
            pedestal.cooldown = 0.6
            scene.fx.Float(x, y - 20, f"NEED {pedestal.price - run.gold} MORE", Pal.RED)
            Sfx("deny")
            return False
        run.gold -= pedestal.price
        name = ItemInfo(pedestal.item)[0]
        if pedestal.item == "potion":
            run.Heal(2)
        elif pedestal.item == "meal":
            run.Heal(3)
        elif pedestal.item == "toughen":
            run.maxHearts += 1
            run.Heal(1)
        else:
            run.AddRelic(pedestal.item)
        Sfx("heal" if pedestal.item in GOODS else "relic")
        run.score += 100
        scene.fx.Banner(name.upper() + "!", Pal.GOLD, 1.8)
        scene.fx.Ring(x, y, Pal.GOLD, 60)
        scene.fx.Burst(x, y, Pal.GOLD, 40, 160)
        scene.fx.Shake(4)
        scene.clock.HitStop(0.08)
        if pedestal.price:                  # A shop: the rest stay on sale
            self.pedestals.remove(pedestal)
            if pedestal.disc in scene.pinball.table.discs:
                scene.pinball.table.discs.remove(pedestal.disc)
            scene.DeleteEntity(pedestal.icon)
            scene.DeleteEntity(pedestal.parentEntity)
        else:
            self._RemovePedestals(poof=True)
            if self.phase == "reward":
                self._OpenDoors()
        return False

    def GiveGold(self, amount, x, y, quiet=False):
        run = self._scene.run
        run.gold += amount
        run.score += amount * 5
        self._scene.fx.Coins(x, y, min(10, amount))
        if not quiet:
            self._scene.fx.Float(x, y - 16, f"+{amount} GOLD", Pal.GOLD)
            Sfx("coin")

    # ------------------------------------------------------------ waves and clearing
    def OnTurn(self):
        self.turnsSinceWave += 1
        self.Hint("turn")
        if self._scene.run.turns >= 4:
            self.Hint("hold")
            self.Hint("aim")
        if self._scene.run.turns >= 9:
            self.Hint("nudge")

    def _SpawnWave(self):
        scene = self._scene
        wave = self.waves.pop(0)
        self.turnsSinceWave = 0
        backRow = [k for k in wave if k in ("archer", "necro")]
        cells = {True: scene.turns.FreeCells((0, 1)), False: scene.turns.FreeCells((1, 2, 3))}
        for group in cells.values():
            random.shuffle(group)
        for kind in wave:
            group = cells[kind in backRow]
            while group:
                cell = group.pop()
                if scene.turns.IsFree(*cell):
                    scene.turns.Spawn(kind, *cell)
                    break
        Sfx("summon", 0.5)

    def _UpdateFight(self, dt):
        if self.boss:
            return
        foes = [m for m in self._scene.turns.monsters if m.kindName not in ("bolt", "orb")]
        if self.waves:
            if len(foes) <= 1 or self.turnsSinceWave >= difficulty.Current().waveTurns:
                self._waveDelay += dt
                if self._waveDelay > 0.5:
                    self._waveDelay = 0
                    self._SpawnWave()
        elif not foes:
            self._Clear()

    def _Clear(self):
        scene = self._scene
        self.phase = "clearing"
        self._timer = 0.9
        scene.turns.KillAll()
        scene.fx.Banner("ROOM CLEAR", Pal.TEAL, 1.4)
        Sfx("clear")
        Music(f"act{scene.run.room.act}", False)
        self._Crumble()
        scene.run.score += 100 * scene.run.room.Number()

    def _Crumble(self):
        scene = self._scene
        for fixture in scene.pinball.fixtures[:]:
            x, y = fixture.parentEntity.position
            scene.fx.Poof(x, y)
            scene.pinball.RemoveFixture(fixture)
        scene.controls.webbed = [False, False]
        scene.pinball.tilt = 0

    def OnBossDead(self, boss):
        scene = self._scene
        x, y = boss.disc.x, boss.disc.y
        scene.turns.KillAll()
        self._Crumble()
        self.boss = None
        self.phase = "clearing"
        self._timer = 2.4
        for _ in range(4):
            scene.fx.Burst(x + random.randint(-16, 16), y + random.randint(-12, 12),
                           random.choice((Pal.GOLD, Pal.WHITE, Pal.RED)), 40, 220)
        scene.fx.Ring(x, y, Pal.WHITE, 200)
        scene.fx.Flash(Pal.WHITE, 0.5)
        scene.fx.Shake(14)
        scene.clock.HitStop(0.25)
        scene.clock.scale = 0.15
        Sfx("bossdie")
        Music("none")
        act = scene.run.room.act
        if act == 3:
            scene.fx.Banner("THE CURSE IS BROKEN", Pal.GOLD, 3)
        else:
            scene.fx.Banner("BOSS SLAIN", Pal.GOLD, 2.2)
        hero = {1: "golem", 2: "imp", 3: "witch"}[act]
        if scene.run.Unlock(hero):
            scene.hud.newHero = hero
        save["tutorialDone"] = True
        save.Save()

    def _AfterClear(self):
        scene = self._scene
        room = scene.run.room
        if room.kind == "boss":
            if room.act == 3:
                self._Win()
                return
            healed = scene.run.Heal(2)
            if healed:
                scene.fx.Float(112, 200, f"+{healed} HEARTS", Pal.RED)
            self.GiveGold(30, 112, 120)
        elif room.kind == "gold":
            self.GiveGold(20 + 5 * room.act, 112, 120)
            Sfx("relic")
        elif room.kind == "heal":
            scene.fx.Float(112, 150, f"+{scene.run.Heal(2)} HEARTS", Pal.RED, True)
            scene.fx.Burst(112, 160, Pal.RED, 30, 100, up=True)
            Sfx("heal")
        Music(f"act{room.act}", False)
        if room.kind in ("relic", "elite", "boss"):
            offers = self._RollRelics(3, 0.2, room.kind != "relic")
            if offers:
                self.phase = "reward"
                self.armed = False
                for x, item in zip(DOOR_X, offers):
                    self._AddPedestal(item, x, 112, 0)
                Sfx("reveal")
                self.Hint("relic")
                return
        self._OpenDoors()

    def _OpenDoors(self):
        self.phase = "doors"
        self.armed = False
        act = self._scene.run.room.act
        for door in self.doors:
            door.isOpen = True
            name = f"door{act}_boss" if door.room.kind == "boss" else f"door{act}_open"
            door.parentEntity.GetComponent(SpriteRenderer).sprite = assets.Picture(name)
            door.icon.GetComponent(SpriteRenderer).sprite = assets.Icon(DOORS[self.DoorKind(door)][1])
            self._scene.fx.Burst(DOOR_X[door.index], 30, Pal.WHITE, 12, 80)
        Sfx("door")
        self.Hint("door")

    @staticmethod
    def DoorKind(door):
        return "up" if door.room.step == 0 else door.room.kind

    def OnCeiling(self, component):
        if self.phase != "doors" or not self.armed:
            return False
        for door in self.doors:
            if abs(component.ball.x - DOOR_X[door.index]) <= DOOR_HALF + 2:
                self._Enter(door)
                return True
        return False

    # ------------------------------------------------------------ going through a door
    def _Enter(self, door):
        scene = self._scene
        self.phase = "enter"
        Sfx("enter")
        old = scene.rendering.CaptureTable()
        self._oldRoom = scene.CreateEntity("OldRoom", [112, 160 + TABLE_H], [SpriteRenderer(old, ORDER_WALLS + 20)])
        for component in scene.pinball.balls[:]:
            scene.pinball.RemoveBall(component)
        scene.fx.Clear()
        self.awaitingLaunch = False
        self.BuildRoom(door.room)
        self._pan = 1.0
        scene.rendering.panY = TABLE_H

    def _UpdateEnter(self, dt):
        if self._pan <= 0:
            return
        self._pan = max(0, self._pan - dt / 0.8)
        t = 1 - self._pan
        ease = t * t * (3 - 2 * t)
        self._scene.rendering.panY = TABLE_H * (1 - ease)
        if self._pan == 0:
            self._scene.DeleteEntity(self._oldRoom)
            self._oldRoom = None
            self._AddBalls(112, 306, random.uniform(-0.12, 0.12), 430)
            self._StartRoom()

    # ------------------------------------------------------------ launching and draining
    def BeginLaunch(self, delay=0.0):
        self.awaitingLaunch = True
        self.launchTime = -delay

    def Launch(self):
        if self.launchTime < 0:
            return
        self.awaitingLaunch = False
        self._AddBalls(LAUNCH_POS[0], LAUNCH_POS[1], self.aim, 440)
        self.armed = True
        self._scene.fx.Burst(LAUNCH_POS[0], LAUNCH_POS[1], Pal.TEAL, 24, 150)
        self._scene.fx.Shake(3)
        Sfx("launch")
        self.Hint("flip")

    def _AddBalls(self, x, y, angle, speed):
        pinball = self._scene.pinball
        if self._scene.run.Has("twin"):
            pinball.AddBall(x - 6, y, math.sin(angle - 0.18) * speed, -math.cos(angle - 0.18) * speed)
            pinball.AddBall(x + 6, y, math.sin(angle + 0.18) * speed, -math.cos(angle + 0.18) * speed)
        else:
            pinball.AddBall(x, y, math.sin(angle) * speed, -math.cos(angle) * speed)

    def OnDrain(self, component):
        scene = self._scene
        if scene.pinball.balls or self.phase in ("dead", "won", "enter"):
            Sfx("drain", 0.5)
            return
        if self.phase != "fight":
            Sfx("drain", 0.5)
        elif component.grace > 0:
            scene.fx.Float(112, 250, "WARDED", Pal.TEAL)
            Sfx("drain", 0.5)
        elif scene.run.Has("net") and not self.netUsed:
            self.netUsed = True
            scene.fx.Float(112, 250, "CAUGHT IN THE NET", Pal.WHITE)
            Sfx("web")
        else:
            Sfx("drain")
            self.Hurt(1, "the drain")
        if self.phase != "dead":
            scene.pinball.kickbacks = [True, True]
            self.BeginLaunch(0.35)

    def Forgives(self):
        """Someone's very first room lets two monsters through, with a warning."""
        if save["tutorialDone"] or self._scene.run.room.Number() > 1 or self._forgiven >= 2:
            return False
        self._forgiven += 1
        self._scene.fx.Float(112, 236, "CAREFUL!", Pal.ORANGE, True)
        self._scene.fx.Shake(5)
        Sfx("drain", 0.7)
        self.Hint("line")
        return True

    def Hurt(self, hearts, by):
        scene = self._scene
        if self.phase in ("dead", "won"):
            return
        run = scene.run
        run.hearts = max(0, run.hearts - hearts)
        scene.fx.Flash(Pal.RED, 0.35)
        scene.fx.Shake(9)
        scene.clock.HitStop(0.09)
        scene.hud.heartShake = 0.5
        scene.fx.Float(112, 236, f"-{hearts} HEART{'S' if hearts > 1 else ''}", Pal.RED, True)
        Sfx("hurt")
        self.Hint("line" if by != "the drain" else "hold")
        if run.hearts <= 0:
            if run.Has("phoenix") and not run.phoenixUsed:
                run.phoenixUsed = True
                run.hearts = min(3, run.maxHearts)
                scene.fx.Banner("PHOENIX QUILL!", Pal.ORANGE, 2)
                scene.fx.Burst(112, 240, Pal.ORANGE, 60, 200, up=True)
                Sfx("heal")
                return
            self._Die(by)

    def _Die(self, by):
        scene = self._scene
        self.phase = "dead"
        self.awaitingLaunch = False
        scene.run.killedBy = by
        self._timer = 2.0
        scene.clock.targetScale = 0.25
        for component in scene.pinball.balls[:]:
            ball = component.ball
            scene.fx.Burst(ball.x, ball.y, Pal.FOG, 40, 200)
            scene.pinball.RemoveBall(component)
        scene.fx.Banner("YOU ARE LOST", Pal.RED, 3)
        Music("none")
        Sfx("lose")

    def _Win(self):
        self.phase = "won"
        self._timer = 1.6
        self._scene.run.score += 2000 + self._scene.run.hearts * 500 + self._scene.run.gold * 5
        Music("win")

    # ------------------------------------------------------------ hints
    def Hint(self, name):
        if name in self._hintsShown or (save["tutorialDone"] and name not in ("web",)):
            return
        self._hintsShown.add(name)
        if name == "flip" or (name == "turn" and self.hint == HINTS["flip"]):
            self._hintQueue.clear()
            self.hintTime = 0
        self._hintQueue.append(HINTS[name])

    # ------------------------------------------------------------ frame
    def Update(self, currentScene : Scene):
        scene = currentScene
        dt = scene.clock.dt
        run = scene.run
        if self.phase not in ("dead", "won"):
            run.time += dt

        self.hintTime -= dt
        if self.hintTime <= 0:
            waiting = self.hint == HINTS["launch"] and self.awaitingLaunch
            if self._hintQueue:
                self.hint = self._hintQueue.pop(0)
                self.hintTime = 4.2
            elif not waiting:
                self.hint = ""

        if self.awaitingLaunch:
            self.launchTime += dt
            self.aim = math.sin(max(0, self.launchTime) * 2.3) * 0.62

        if not self.armed and self.phase in ("reward", "doors"):
            if any(component.ball.onFlipper < 0.05 for component in scene.pinball.balls):
                self.armed = True
        for pedestal in self.pedestals:
            pedestal.cooldown = max(0, pedestal.cooldown - dt)
            pedestal.disc.solid = self.armed
            bob = math.sin(scene.clock.time * 3 + pedestal.disc.x) * 2
            pedestal.icon.position[1] = pedestal.disc.y - 10 + bob
            pedestal.icon.GetComponent(SpriteRenderer).sprite = \
                assets.Icon(ItemInfo(pedestal.item)[2], None if self.armed else "faint")

        if self.phase == "fight" and not self.awaitingLaunch:
            self._UpdateFight(dt)
        elif self.phase == "clearing":
            self._timer -= dt
            if self._timer <= 0:
                self._AfterClear()
        elif self.phase == "enter":
            self._UpdateEnter(dt)
        elif self.phase in ("dead", "won"):
            self._timer -= scene.clock.realDt
            if self.phase == "won" and random.random() < dt * 5:
                scene.fx.Burst(random.randint(14, 210), random.randint(30, 300),
                               random.choice((Pal.GOLD, Pal.TEAL, Pal.PINK, Pal.SKY)), 24, 130)
            if self._timer <= 0 and not self._endShown:
                self._endShown = True
                scene.ShowEnding(self.phase == "won")

