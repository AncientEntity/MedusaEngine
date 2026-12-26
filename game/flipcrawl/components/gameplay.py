"""The data on things in the dungeon. Logic is in game/flipcrawl/systems."""
from engine.ecs import Component
from game.flipcrawl.monsters import KINDS


class BallComponent(Component):
    def __init__(self, ball):
        super().__init__()
        self.ball = ball            # The simulated game.pinball.Ball
        self.charge = 0
        self.combo = 0              # Kills since it last touched a flipper
        self.spin = 0.0
        self.trail = []
        self.stuckTime = 0.0
        self.slingHits = 0          # Slingshots hit since it last left them, for a flipper or up the table
        self.grace = 0.0            # Draining is free while above 0
        self.touchedFlipper = True


class MonsterComponent(Component):
    def __init__(self, kindName, col, row, disc, bonusHp=0):
        super().__init__()
        self.kindName = kindName
        self.kind = KINDS.get(kindName)
        self.col, self.row = col, row
        self.disc = disc
        self.maxHp = self.hp = (self.kind.hp if self.kind else 1) + bonusHp
        self.turnsAlive = 0
        self.ethereal = False
        self.frozen = 0
        self.burning = 0
        self.shield = kindName == "shielder"
        self.dead = False
        self.guard = False          # Bosses: blocks hits from below until their next turn
        # Animation
        self.fromPos = None
        self.moveTime = 1.0         # 0 to 1 along the current hop
        self.dropTime = 0.0         # Falling in from above
        self.flash = 0.0
        self.hitCooldown = 0.0
        self.recoil = [0.0, 0.0]
        self.animOffset = (col * 5 + row * 3) % 7 / 7
        self.isBoss = False


class BossComponent(MonsterComponent):
    def __init__(self, boss, col, row, disc, hp):
        super().__init__("boss_" + boss.name, col, row, disc)
        self.boss = boss
        self.maxHp = self.hp = hp
        self.isBoss = True
        self.moveIndex = 0
        self.raging = False

    def Moves(self):
        return self.boss.rage if self.raging else self.boss.moves

    def NextMove(self):
        moves = self.Moves()
        return moves[self.moveIndex % len(moves)]


class FixtureComponent(Component):
    """Bumpers, pillars, kegs and chests."""
    def __init__(self, kind, col, row, disc):
        super().__init__()
        self.kind = kind
        self.col, self.row = col, row
        self.disc = disc
        self.flash = 0.0
        self.hp = 3 if kind == "chest" else 1


class PedestalComponent(Component):
    """Something the player takes by hitting it with the ball."""
    def __init__(self, item, price, disc, icon):
        super().__init__()
        self.item = item            # A relic id, or "potion"
        self.price = price
        self.disc = disc
        self.icon = icon            # The entity that floats above
        self.cooldown = 0.0


class DoorComponent(Component):
    def __init__(self, index, room, icon):
        super().__init__()
        self.index = index
        self.room = room
        self.icon = icon
        self.isOpen = False
