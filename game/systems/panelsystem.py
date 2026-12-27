from engine.ecs import EntitySystem
from game.components.panel import Panel


class PanelSystem(EntitySystem):
    def __init__(self):
        super().__init__([Panel])
        self.removeOnHeadless = True

    def Update(self, currentScene):
        for panel in currentScene.components[Panel]:
            if not panel.enabled:
                continue
            key = panel.key()
            if key != panel.lastKey:
                panel.lastKey = key
                panel.sprite.fill((0, 0, 0, 0))
                panel.draw(panel.sprite)
