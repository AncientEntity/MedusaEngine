"""Keeps things lower on the screen in front of things higher up. Must run just before RenderingSystem."""
from engine.ecs import EntitySystem, Scene
from game.hushpuppies.components.actors import DepthComponent
from game.hushpuppies.constants import DEPTH_ACTORS, MAP_Y


class DepthSystem(EntitySystem):
    def __init__(self):
        super().__init__([DepthComponent])
        self.moving = []

    def Place(self, component):
        depth = DEPTH_ACTORS + component.parentEntity.position[1] - MAP_Y + component.bias
        for index, renderer in enumerate(component.renderers):
            renderer.drawOrder = depth + index * 0.1

    def OnNewComponent(self, component):
        self.Place(component)
        if not component.static:
            self.moving.append(component)

    def OnDeleteComponent(self, component):
        if component in self.moving:
            self.moving.remove(component)

    def Update(self, currentScene : Scene):
        for component in self.moving:
            self.Place(component)
        # RenderingSystem only sorts on insertion. The list is nearly in order already, so this is cheap.
        currentScene.rendering._sortedDrawOrder.sort(key=lambda renderer: renderer.drawOrder)
