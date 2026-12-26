from engine.ecs import Scene
from game.deadheat.controls import Controls
from game.deadheat.sound import SoundSystem
from game.deadheat.systems.director import CaseDirector
from game.deadheat.systems.driving import DrivingSystem
from game.deadheat.systems.effects import EffectsSystem
from game.deadheat.systems.hud import HudSystem
from game.deadheat.systems.leads import LeadSystem, PlayerSystem
from game.deadheat.systems.panels import PanelSystem
from game.deadheat.systems.rendering import ClockSystem, GameClock, NoirRenderingSystem
from game.deadheat.systems.traffic import CleanerSystem, TrafficSystem
from game.deadheat.systems.world import WorldSystem


class CaseScene(Scene):
    """One case, from briefing to verdict. Session says which."""
    def __init__(self):
        super().__init__()
        self.name = "Case"
        clock = GameClock()
        director = CaseDirector(clock)
        self.systems = [
            NoirRenderingSystem(),  # First, as OnEnable elsewhere uses it. Draws the state left by the last frame.
            ClockSystem(clock), SoundSystem(), DrivingSystem(clock), WorldSystem(clock), EffectsSystem(clock), TrafficSystem(clock),
            CleanerSystem(clock), LeadSystem(clock), PlayerSystem(clock), PanelSystem(clock), director, HudSystem(clock, director),
        ]

    def Update(self):
        Controls.Tick()
        super().Update()
