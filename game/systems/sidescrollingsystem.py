import random

from engine.components.rendering.tilemaprenderer import Tilemap, TilemapRenderer
from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene
from game.assets import dungeonTileSet


# Generates a random level with skeletons.
class SideScrollingSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.activeInEditMode = True # To be able to see a level while editing
        self.seed = None # None for a different level every time
        self.wallPercentage = 8
        self.skeletonPercentage = 10

    def OnEnable(self, currentScene : Scene):
        # Don't change the level on every edit.
        generator = random.Random(0 if self.IsEditMode() and self.seed is None else self.seed)

        tilemap = Tilemap([50, 11])
        tilemap.tileSize = 16
        tilemap.SetTileSetFromSpriteSheet(dungeonTileSet)
        for x in range(50):
            for y in range(11):
                if y == 9 or generator.randint(0, 100) <= self.wallPercentage:
                    tilemap.SetTile("wall_left", x, y)
        tilemapRenderer = TilemapRenderer(tilemap)
        tilemapRenderer.physicsLayer = 1
        currentScene.CreateEntity("Map Entity", [0, 0], [tilemapRenderer])

        for i in range(100):
            if generator.randint(0, 100) <= self.skeletonPercentage:
                assets.Instantiate("game/prefabs/skeleton.prefab", currentScene, position=[16 * i - 50, -20])
