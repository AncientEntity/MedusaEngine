import math

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game.keeptime.components.stackcomponent import StackComponent
from game.keeptime.constants import ORDER_STACKS, STEPS_PER_BEAT
from game.keeptime.systems.conductorsystem import ConductorSystem


class StackSystem(EntitySystem):
    """Turns the stacked models with the beat, and draws the ones nearer the bottom of the page on top."""
    def __init__(self):
        super().__init__([StackComponent])
        self.removeOnHeadless = True
        self.time = 0.0

    def Update(self, currentScene: Scene):
        if currentScene.stage.paused:
            return
        conductor = currentScene.GetSystemByClass(ConductorSystem)
        beat = (conductor.pulse + conductor.fraction) / STEPS_PER_BEAT
        self.time += self.game.deltaTime
        for stack in currentScene.components[StackComponent]:
            stack.kick = max(0, stack.kick - self.game.deltaTime * 4)
            twist = math.sin(stack.kick * math.pi * 3) * stack.kick * 40
            stack.stack.rotation = (stack.angle + stack.sway * math.sin((beat / 2 + stack.phase * 0.25) * math.pi) +
                                    stack.spin * self.time + twist)
            jump = math.sin(stack.kick * math.pi) * 12
            stack.renderer.offset = [0, stack.stack.lift - stack.height - jump]
            stack.renderer.drawOrder = ORDER_STACKS + stack.parentEntity.position[1]
        # The engine only sorts by this when something is added, but things here move
        RenderingSystem.instance._sortedDrawOrder.sort(key=lambda renderer: renderer.drawOrder)
