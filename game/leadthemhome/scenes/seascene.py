import math

from engine.datatypes.assetmanager import assets
from engine.ecs import Scene
from engine.systems.audio import AudioSystem
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem
from engine.input import Input
from game.leadthemhome.constants import INK, SCREEN_SCALE
from game.leadthemhome.prefabs import seaprefabs  # Registers the prefabs
from game.leadthemhome.runstate import CurrentRun
from game.leadthemhome.systems.atmospheresystem import AtmosphereSystem
from game.leadthemhome.systems.buttonsystem import ButtonSystem
from game.leadthemhome.systems.clocksystem import ClockSystem
from game.leadthemhome.systems.effectssystem import EffectsSystem
from game.leadthemhome.systems.fadesystem import FadeSystem
from game.leadthemhome.systems.lampsystem import LampSystem
from game.leadthemhome.systems.monstersystem import MonsterSystem
from game.leadthemhome.systems.shipsystem import ShipSystem
from game.leadthemhome.systems.soundtracksystem import SoundtrackSystem


class BaseScene(Scene):
    """What every scene in the game has: rendering, UI, fades and sound."""
    def __init__(self):
        super().__init__()
        self.run = CurrentRun()
        self.fade = FadeSystem()
        self.soundtrack = SoundtrackSystem()
        self.rendering = RenderingSystem()
        self.rendering.overrideRenderScale = SCREEN_SCALE
        self.rendering.backgroundColor = INK
        self.systems = [ClockSystem(), self.rendering, UISystem(), ButtonSystem()]

    def Init(self):
        self.systems += [self.fade, self.soundtrack, AudioSystem()]
        self.Build()
        super().Init()

    def Build(self):
        """Create the scene's entities here."""

    def Disable(self):
        super().Disable()
        Input.onWindowResized.pop(self.rendering, None)  # Otherwise it keeps every old scene's renderer alive


class SeaScene(BaseScene):
    """A scene with the lighthouse, water and light in it. Also what the game systems use to reach each other."""
    def __init__(self):
        super().__init__()
        self.home = [0, 14]        # Middle of the lighthouse's rock
        self.cameraHome = [0, 0]
        self.playing = False       # The player is in control
        self.daylight = 0.0
        self.monsterSpeed = 1.0

        self.lamp = LampSystem()
        self.ships = ShipSystem()
        self.monsters = MonsterSystem()
        self.effects = EffectsSystem()
        self.atmosphere = AtmosphereSystem()
        self.night = None
        self.leviathan = None

    def Init(self):
        self.ships.litSpeed = self.run.litSpeed
        self.systems += [self.lamp, self.ships, self.monsters, *self.ExtraSystems(), self.effects, self.atmosphere]
        super().Init()

    def ExtraSystems(self):
        return []

    def Build(self):
        assets.Instantiate("lighthouse", self, position=self.home)

    # ---------------------------------------- Called by the systems when something happens
    def RemoveShip(self, ship):
        if ship.heldBy:
            ship.heldBy.victim = None
        self.DeleteEntity(ship.parentEntity)

    def ShipHome(self, ship):
        self.effects.Splash([self.home[0] + math.copysign(34, ship.parentEntity.position[0] - self.home[0]), self.home[1] + 6], 6, 16)
        self.RemoveShip(ship)

    def ShipLost(self, ship, reason):
        self.RemoveShip(ship)

    def MonsterBurned(self, monster):
        pass

    def Hurt(self, amount, position, reason):
        pass
