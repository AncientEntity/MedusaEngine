from engine.ecs import EntitySystem, Scene
from game.components.stitchcomponents import LoopableComponent
from game.geometry import DistanceToPolygon, PointInPolygon, PolygonArea, PolygonCenter


class Loop:
    """One closed loop, passed to everything it went round."""
    def __init__(self, polygon):
        self.polygon = polygon
        self.center = PolygonCenter(polygon)
        self.area = PolygonArea(polygon)
        self.inside = []            # Entities
        self.caught = []            # NightmareComponents that this loop finished off
        self.touched = False        # Whether it did anything at all. If so, it leaves a patch


class LoopSystem(EntitySystem):
    """Works out what a loop caught and tells each thing. What happens next is up to that thing's own system."""
    def __init__(self):
        super().__init__([LoopableComponent])
        self.onLoopFinished = []    # function(loop), once everything inside has reacted

    def CloseLoop(self, currentScene : Scene, polygon):
        loop = Loop(polygon)
        reach = currentScene.run.loopReach
        found = []
        for loopable in currentScene.components[LoopableComponent]:
            position = loopable.parentEntity.position
            if PointInPolygon(position, polygon) or DistanceToPolygon(position, polygon) < reach:
                found.append(loopable)
        loop.inside = [loopable.parentEntity for loopable in found]
        for loopable in found:
            if loopable.parentEntity.IsAlive():
                loopable.onLooped(loopable, loop)
        for hook in self.onLoopFinished:
            hook(loop)
