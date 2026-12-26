"""The first thing you see: a row of arcade cabinets, one for each game."""
from engine.ecs import Scene
from game.arcade.catalog import CATALOG
from game.arcade import websaves
from game.arcade.selectorsystem import CabinetComponent, SelectorSystem


class SelectorScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Arcade"
        self.systems = [SelectorSystem()]

    def Init(self):
        websaves.Start()
        for index, entry in enumerate(CATALOG):
            self.CreateEntity(entry.title, [10 + index * 94, 55], [CabinetComponent(entry, index)])
        super().Init()
