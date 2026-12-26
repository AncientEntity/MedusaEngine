import pygame

from engine.datatypes.assetmanager import assets
from engine.ecs import Scene
from engine.systems.audio import AudioSystem
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem
from game.constants import CAT_POSITION, INK, RENDER_SCALE
from game.runstate import RunState
from game.systems.catsystem import CatSystem
from game.systems.clicksystem import ClickSystem
from game.systems.clocksystem import ClockSystem
from game.systems.effectsystem import EffectSystem
from game.systems.fadesystem import FadeSystem
from game.systems.loopsystem import LoopSystem
from game.systems.needlesystem import NeedleSystem
from game.systems.nightmaresystem import NightmareSystem
from game.systems.pickupsystem import PickupSystem
from game.systems.quiltsystem import QuiltSystem
from game.systems.soundsystem import SoundSystem
import game.prefabs.stitchprefabs   # Registers the prefabs


class StitchScene(Scene):
    """A quilt, a cat, and a needle: what the menu, the night and the morning after all have in common.

    Systems reach each other through the attributes here, for example scene.fx.Burst(...).
    """
    def __init__(self, run=None, picture=None, extraSystems=()):
        super().__init__()
        self.run = run or RunState()
        self.dt = 0.0           # Set by ClockSystem
        self.time = 0.0

        self.clock = ClockSystem()
        self.fx = EffectSystem()
        self.loops = LoopSystem()
        self.quilt = QuiltSystem(picture)
        self.nightmares = NightmareSystem()
        self.cats = CatSystem()
        self.pickups = PickupSystem()
        self.needles = NeedleSystem()
        self.sound = SoundSystem()
        self.fade = FadeSystem()
        rendering = RenderingSystem()
        rendering.overrideRenderScale = RENDER_SCALE
        rendering.backgroundColor = INK
        # The clock sets the time step, and the effects wipe the canvases, so those go first. Drawing goes last.
        self.systems = [self.clock, self.fx, self.quilt, self.loops, self.nightmares, self.cats, self.pickups,
                        *extraSystems, self.needles, self.sound, self.fade,
                        rendering, UISystem(), ClickSystem(), AudioSystem()]

    def Init(self):
        pygame.mouse.set_visible(False)
        super().Init()
        self.Start()

    def Start(self):
        """Override to place things. The systems are ready by now."""
        assets.Instantiate("cat", self, position=list(CAT_POSITION))
        assets.Instantiate("needle", self, position=[-60, 40])
