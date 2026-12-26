"""The first thing you see: a row of arcade cabinets, one for each game."""
from engine.ecs import Scene
from game.arcade.catalog import CATALOG
from game.arcade import websaves
from game.arcade.selectorsystem import CabinetComponent, SelectorSystem
from game.arcade.settings import CABINET_Y, MARGIN, SPACING


class SelectorScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Arcade"
        self.systems = [SelectorSystem()]

    def Init(self):
        websaves.Start()
        for index, entry in enumerate(CATALOG):
            self.CreateEntity(entry.title, [MARGIN + index * SPACING, CABINET_Y], [CabinetComponent(entry, index)])
        super().Init()
