from game.leadthemhome.assets import PlaySound
from game.leadthemhome.components.seacomponents import MonsterComponent, ShipComponent
from game.leadthemhome.constants import BLOOD, BONE, CONVOY_WINDOW, LAMP, MAX_NIGHT
from game.leadthemhome.runstate import StartRun
from game.leadthemhome.save import save
from game.leadthemhome.scenes.seascene import SeaScene
from game.leadthemhome.systems.clocksystem import GameClock
from game.leadthemhome.systems.hudsystem import HudSystem
from game.leadthemhome.systems.leviathansystem import LeviathanSystem
from game.leadthemhome.systems.nightsystem import NightSystem
from game.leadthemhome.systems.pausesystem import PauseSystem


class NightScene(SeaScene):
    """The game itself. One night, from the horn until dawn."""
    snapshot = None  # What the run looked like at the start of the night, for restarting it

    def __init__(self):
        super().__init__()
        self.name = "Night"
        self.night = NightSystem()
        self.leviathan = LeviathanSystem()
        self.convoy = 0
        self.convoyTimer = 0.0
        self.lampOut = None  # Seconds since the lamp went out
        self.over = False

    def ExtraSystems(self):
        return [self.night, self.leviathan, HudSystem(), PauseSystem()]

    def Build(self):
        super().Build()
        NightScene.snapshot = {name: list(value) if isinstance(value, list) else value
                               for name, value in self.run.__dict__.items()}
        self.run.wrecksTonight = self.run.homeTonight = self.run.burnedTonight = 0
        self.fade.pointer = "cursor"
        self.lamp.power = 0.0
        self.monsterSpeed = 1 + 0.05 * (self.run.night - 1)
        self.playing = True

    def Init(self):
        super().Init()
        self.night.Begin(self)

    def Update(self):
        super().Update()
        dt = GameClock.dt
        self.convoyTimer -= dt
        if self.convoyTimer <= 0:
            self.convoy = 0
        if self.run.longNight:
            self.monsterSpeed = 1 + self.night.elapsed / 60 * 0.06
        if self.lampOut is not None:
            self.lampOut += dt
            if self.lampOut > 3.5 and not self.over:
                self.over = True
                from game.leadthemhome.scenes.endscene import EndScene
                self.fade.GoTo(EndScene, 1.0)
        self.Score()

    def Score(self):
        """Mixes the music to match how things are going."""
        monsters = self.components.get(MonsterComponent, [])
        boss = self.leviathan.phase in (1, 2, 3)
        danger = 0.16 * len(monsters) + (0.3 if self.run.hope <= 2 else 0)
        if any(ship.heldBy for ship in self.components.get(ShipComponent, [])):
            danger += 0.35
        danger = 1 if boss else min(1, danger)
        burning = any(monster.burning > 0 for monster in monsters)
        if self.lampOut is not None:
            self.soundtrack.Set(music_base=0, music_melody=0, music_drums=0, music_danger=0, sea=0.6, rain=0, burn=0)
        elif self.night.isDawn:
            self.soundtrack.Set(music_base=0, music_melody=0, music_drums=0, music_danger=0, music_dawn=0.9, sea=0.3, rain=0, burn=0)
        else:
            drums = 0.75 if boss or self.run.night >= 4 or self.night.elapsed > 20 else 0.0
            self.soundtrack.Set(music_base=0.75, music_melody=0.42 * (1 - danger * 0.6), music_drums=drums,
                                music_danger=danger * 0.85, music_dawn=0, sea=0.3, rain=0.5 if self.night.storm else 0,
                                burn=(0.75 if burning else 0.22) if self.lamp.burning else 0)

    # ---------------------------------------- What happens
    def ShipHome(self, ship):
        position = ship.parentEntity.position
        if ship.name == "plague":
            super().ShipHome(ship)
            if not self.night.isDawn:
                self.effects.Burst(position, 40, ((143, 209, 106), (63, 111, 74)), 60)
                self.Hurt(2, position, "it has docked")
            return
        self.convoy = self.convoy + 1 if self.convoyTimer > 0 else 1
        self.convoyTimer = CONVOY_WINDOW
        multiplier = min(5, self.convoy)
        run = self.run
        run.souls += ship.kind.souls
        run.shipsHome += 1
        run.homeTonight += 1
        run.bestConvoy = max(run.bestConvoy, self.convoy)
        points = ship.kind.souls * 10 * multiplier
        run.score += points
        self.lamp.oil = min(run.maxOil, self.lamp.oil + ship.kind.oil)
        self.effects.Label(position, f"+{points}", LAMP)
        if multiplier > 1:
            self.effects.Label([position[0], position[1] - 11], f"convoy x{multiplier}", BONE)
        self.effects.Ring(self.home, 30, 60, LAMP, 0.7)
        self.effects.Burst([self.home[0], self.home[1] - 61], 8, ((255, 250, 225), LAMP), 30, 0.8)
        PlaySound(self, f"dock_{min(3, multiplier - 1)}", 0.75)
        super().ShipHome(ship)

    def ShipLost(self, ship, reason):
        position = ship.parentEntity.position[:]
        super().ShipLost(ship, reason)
        if ship.name == "plague":
            if reason == "wrecked":
                self.run.score += 100
                self.effects.Label(position, "+100 good riddance", LAMP)
            return
        self.run.shipsLost += 1
        self.run.wrecksTonight += 1
        self.effects.Burst(position, ship.kind.souls * 2, ((242, 234, 208), (127, 166, 163)), 16, 2.0, -14)  # The crew
        self.Hurt(1, position, reason)

    def MonsterBurned(self, monster):
        run = self.run
        run.burned += 1
        run.burnedTonight += 1
        run.score += monster.kind.score
        self.effects.Label(monster.parentEntity.position, f"+{monster.kind.score}", (232, 137, 74))
        if monster.name == "heart":
            self.leviathan.Die(self)
            self.night.BreakDawn(self)

    def Hurt(self, amount, position, reason):
        if not self.playing:
            return
        self.run.hope = max(0, self.run.hope - amount)
        self.effects.Label(position, reason, BLOOD, life=2.0)
        self.effects.Shake(5)
        GameClock.Freeze(0.07)
        PlaySound(self, "hurt", 0.8)
        if self.run.hope <= 0:
            self.playing = False
            self.lampOut = 0.0
            self.lamp.on = False
            self.night.Banner("THE LAMP IS OUT", "", 6)
            self.night.hint = None
            PlaySound(self, "lose")
            glass = [self.home[0], self.home[1] - 61]
            self.effects.Burst(glass, 40, ((255, 250, 225), LAMP, (232, 137, 74)), 70, 1.3, 60)

    def NightOver(self):
        if self.over:
            return
        self.over = True
        self.run.score += self.run.hope * 25
        if self.run.night >= MAX_NIGHT:
            self.run.won = True
            from game.leadthemhome.scenes.endscene import EndScene
            self.fade.GoTo(EndScene, 1.0)
        else:
            self.run.night += 1
            self.run.Heal(1)
            from game.leadthemhome.scenes.logscene import LogScene
            self.fade.GoTo(LogScene, 1.2)

    # ---------------------------------------- From the pause menu
    def Restart(self):
        if self.run.longNight:
            StartRun(True)
        else:
            NightScene.Rewind(self.run)
        self.fade.GoTo(NightScene)

    @staticmethod
    def Rewind(run):
        """Puts the run back to how it was when the night began."""
        for name, value in NightScene.snapshot.items():
            setattr(run, name, list(value) if isinstance(value, list) else value)

    def ToMenu(self):
        from game.leadthemhome.scenes.menuscene import MenuScene
        if self.run.longNight:
            save.bestLongNight = max(save.bestLongNight, int(self.run.timeSurvived))
        save.bestScore = max(save.bestScore, self.run.score)
        save.Store()
        self.fade.GoTo(MenuScene)
