import math

from engine.ecs import EntitySystem, Scene
from game.components.stackcomponent import StackComponent
from game.constants import STEPS_PER_BEAT
from game.systems.conductorsystem import ConductorSystem

MODELS = 5


class MetronomeSystem(EntitySystem):
    """Swings the metronome on the desk from side to side, once a beat."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True

    def Update(self, currentScene: Scene):
        conductor = currentScene.GetSystemByClass(ConductorSystem)
        beat = (conductor.pulse + conductor.fraction) / STEPS_PER_BEAT
        lean = math.sin(beat * math.pi) * 0.5 + 0.5
        model = min(MODELS - 1, int(lean * MODELS))
        currentScene.metronome.GetComponent(StackComponent).stack.SetModel(f"metronome{model}")
