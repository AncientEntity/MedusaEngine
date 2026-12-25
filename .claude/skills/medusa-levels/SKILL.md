---
name: medusa-levels
description: Building levels in MedusaEngine with Tiled maps and LevelScene - map export settings, layer and object properties, spawn points, triggers, tile collision, changing tiles from code, and tilemap pathfinding. Use when adding or editing a level, placing enemies or triggers, or debugging a map that won't load, has no collision, or is offset.
---

# Levels

`LevelScene` (`engine/scenes/levelscene.py`) loads a map made in [Tiled](https://www.mapeditor.org/). See `medusa-overview` for the scene class itself, and `game/scenes/tiledtestscene.py` for a working one.

## Map requirements

Keep editable `.tmx`/`.tsx` files in `game/art/tiled/raw/`, and export as JSON (`.tmj`) to `game/art/tiled/`. The game reads only the `.tmj`, so **export again after every edit**.

The loader supports a subset of Tiled:

| Setting | Must be |
|---|---|
| Orientation | Orthogonal, with square tiles |
| Infinite map | Off |
| Tile layer format | CSV (plain numbers), not Base64 |
| Tilesets | Exactly one, matching the `SpriteSheet` passed to `LevelScene` |
| Flipped or rotated tiles | Not supported, and crash the load |
| Layer types | Tile and object layers only. Image and group layers crash the load |

The map is centred on world position (0, 0). Positions in Tiled count from the top left, so use the converted `object["position"]` in code, not `x`/`y`.

A layer's offset only applies when the file has both `offsetx` and `offsety`. Its opacity is used; its visible checkbox is ignored.

## Layer properties

Custom properties on a tile layer. Names are case sensitive:

| Property | Type | Effect |
|---|---|---|
| `physicsLayer` | int | Makes every tile on the layer solid to bodies with this number in `collidesWithLayers`. Without it, the layer is -1: no collision |
| `drawOrder` | int | Overrides the default, which starts at -1000 and rises by 1 per layer. Use a positive number to draw in front of characters, which default to 0 |

The scene also needs a `PhysicsSystem` for collision. To make one tile non-solid on a solid layer: `scene.tileMapLayersByName["Front"].tileMap.tileSet[tileID].ignoreCollision = True`.

## Objects

- **Spawning**: the third argument to `LevelScene.__init__` maps an object name to a function that takes the scene and returns an entity. The entity is then moved to the object. Use point objects; for sized ones, the position is the top-left corner.
- **Lookup**: `GetTiledObjectByName("SPAWN")` (first), `GetTiledObjectsByName` (all), `GetRandomTiledObjectByName`. They return the raw Tiled object, or `None`. Copy the position before using it: `obj["position"][:]`.
- **Custom data**: `self.GetPropertyOfObject(obj, "name")`, or `None` if it isn't set.
- **`CAMERA`**: an object with this name sets the starting camera position.

## Triggers

**Any object with a width and height becomes a trigger**, whatever its name. Give it:

| Property | Type | Meaning |
|---|---|---|
| `triggersLayer` | **string** | Physics layers that set it off, comma separated: `"0"` or `"0,2"` |
| `physicsLayer` | int | The trigger's own layer. Pick one that nothing else uses |

**`triggersLayer` is required.** If it's missing, or is an int rather than a string, the map fails to load with `has no attribute 'split'`. If you only want to mark a place, use a point.

```python
def LevelStart(self):
    door = self.GetTriggerByName("DOOR")   # the trigger's PhysicsComponent, or None
    if door:
        door.onTriggerStart.append(self.OnDoor)

def OnDoor(self, trigger, other):
    if other.parentEntity.name == "Player":
        self.game.LoadScene(NextLevel)
```

It fires on entering, not every frame while inside. `GetTriggersByName` returns all matches, but raises `TypeError` when no object has that name.

## Tiles from code

Positions are tile indexes: `(0, 0)` is the map's top left.

```python
self.SetTile((x, y), "Front", 12)     # 12 is the tile's ID in Tiled; -1 clears it
self.GetTile((x, y), "Front")         # -1 when empty
self.GetTileAtWorldPosition(player.position, "Front")   # None outside the map

layer = self.tileMapLayersByName["Front"]   # a TilemapRenderer
index = layer.WorldPositionToTileIndex(worldPosition)
centre = layer.TileIndexToWorldPosition(index, centered=True)
```

- `SetTile` outside the map, or with an unknown ID, **raises an exception**. Pass `ignoreInvalidPosition=True` if that can happen normally.
- `GetTile` does not check its range.
- Tile changes are not replicated in multiplayer. Send them with an RPC, and give late joiners the current state.

## Pathfinding

```python
from engine.datatypes.pathfinding import TilemapPathfinder

pathfinder = TilemapPathfinder([self.tileMapLayersByName["Front"]], blockingPhysicsLayers=[1], avoidEmptyTiles=False)
path = pathfinder.Solve(tuple(startIndex), tuple(endIndex))   # list of tile indexes, or None if an end is blocked
```

- Pass **tuples**. `WorldPositionToTileIndex` returns a list, so convert it.
- `avoidEmptyTiles=True` (the default) treats tiles that are empty on every layer as walls. That suits top-down maps with a floor, not side-scrollers.
- All layers must have the same size and offset.
- Don't solve every frame. Recalculate on a timer or when the target's tile changes.

## Checking a level

Load it with `medusa-run-and-test`: `smoke.py --scene module:Class --state --at 60 shot level.png`. `--state` confirms that objects spawned, and where.
