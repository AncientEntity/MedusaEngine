---
name: medusa-overview
description: Structure of the MedusaEngine 2D Python/pygame engine - what lives in engine/ vs game/, and how Engine, Game, Scene, Entity, NetworkEntity, Component, EntitySystem and prefabs fit together. Use when starting work in this repo, deciding where new code belongs, adding a scene, prefab or input action, or tracing startup and the frame loop.
---

# MedusaEngine overview

The engine is embedded in the project as source (it is not an installed package). Imports are absolute from the repo root (`from engine.ecs import Scene`), and asset paths are relative to it, so always run from the repo root.

Related skills: `medusa-entity-systems`, `medusa-multiplayer`, `medusa-ui`.

## Where code goes

| Path | Contents |
|---|---|
| `main.py` | Builds `Engine(BulletGame())` and runs `Start()` |
| `engine/` | Reusable engine code. Must never import from `game/` |
| `engine/ecs.py` | `Component`, `Scene`, `Entity`, `NetworkEntity`, `EntitySystem` |
| `engine/engine.py` | Main loop, scene loading, display, networking API |
| `engine/game.py` | `Game` base class: window, input actions, transport settings |
| `engine/constants.py` | Engine constants only (`ALIGN_*`, `NET_*`, `CURSOR_*`, `SPLASH_*`) |
| `engine/components/`, `engine/systems/` | Built-in components, and the systems that run them |
| `engine/datatypes/` | `Sprite`, `AnimatedSprite`, `SpriteSheet`, `Font`, `TimedEvent`, `assets`, ... |
| `engine/networking/` | Transports, snapshots, RPCs, network variables |
| `engine/scenes/` | `LevelScene` (loads Tiled maps), splash scene |
| `game/` | This game: `bulletgame.py` (its `Game` subclass), `assets.py`, `prefabs.py`, `components/`, `systems/`, `scenes/`, `art/` |
| `build/` | Web, Windows and clean scripts |

Something any game could use goes in `engine/`; anything specific to this game goes in `game/`.

## The pieces

- **Component**: data attached to an entity. Call `super().__init__()`.
- **Entity**: `name`, `position` (use a list, since systems change it in place), `components`, `ownerId`, `prefabName`. Created through a scene or prefab, not directly.
- **NetworkEntity**: an entity replicated to other machines. Its ID is negative, `position` is backed by a network variable, and it has an `ownerId`.
- **EntitySystem**: the logic. Declares the component types it cares about and gets `Update` every frame.
- **Scene**: owns `systems`, `entities` and `components` (a dict of exact type to list).
- **Prefab**: a function `(entity, scene) -> entity` registered by name in `assets.prefabs`.
- **Game**: configuration. **Engine**: the running instance. Systems reach it as `self.game`, and the `Game` object as `self.game._game`.

## Frame order

`Engine.Start` repeats:

1. Swap in the queued scene, if there is one
2. `Input.InputTick()`
3. `NetworkTick()`, then `NetworkVariableTick()`
4. `scene.Update()`: runs `OnNewComponent` for newly added components, then each system's `Update` and timed events **in `scene.systems` order**
5. `pygame.display.update()`

`self.game.deltaTime` is in seconds, capped at 0.1.

## Scenes

Subclass `Scene`, or `LevelScene` for a Tiled `.tmj` map. The constructor must work with no arguments, because the engine calls it.

```python
class MyLevel(LevelScene):
    def __init__(self):
        super().__init__("game/art/tiled/testmap1.tmj", worldTileset,
                         {"SKELETON": assets.FactoryInstantiate("skeleton")})
        self.name = "My Level"
        self.systems.append(PlayerSystem())   # LevelScene already has a RenderingSystem
        self.systems.append(PhysicsSystem())

    def LevelStart(self):   # spawn things here
        assets.Instantiate("player", self, position=self.GetRandomTiledObjectByName("SPAWN")["position"][:])
```

- `LevelScene.Init` clears the scene before loading the map, so entities created in `__init__` are lost. Use `LevelStart`.
- The dict maps a Tiled object name to a function that takes the scene and returns an entity.
- In a plain `Scene`, set `self.systems`, override `Init` to create entities, and call `super().Init()` **last**.
- Load with `self.game.LoadScene(MyLevel)`. Pass the class, not an instance. The swap happens at the start of the next frame.
- Set the first scene with `startingScene` in `game/bulletgame.py`.

## Prefabs

```python
def CreateCrate(entity : Entity, currentScene : Scene):
    entity.name = "Crate"
    currentScene.AddComponents([SpriteRenderer(crateSprite), PhysicsComponent()], entity)
    return entity   # required

assets.prefabs["crate"] = CreateCrate
```

- `assets` comes from `engine.datatypes.assetmanager`. Spawn with `assets.Instantiate("crate", scene, position=[x, y])`, or `NetInstantiate` for a replicated entity.
- Registration happens on import, so the module must be imported somewhere before it is used.
- There is also a `@DefinePrefab("crate")` decorator, but it returns nothing, so the decorated name becomes `None`. Spawn those by prefab name only.

## Input

- Actions are defined in `Game.inputActions`. To add one, in the `Game` subclass after `super().__init__()`: `self.inputActions["shoot"] = InputAction("shoot", pygame.K_SPACE, True)`. The key and the action name must match.
- Read with `Input.ActionPressed/ActionDown/ActionUp("shoot")` (held / first frame / released), or `Input.KeyPressed/KeyDown/KeyUp(pygame.K_x)` for raw keys. Import `Input` from `engine.input`.
- Saved binds in `config/binds.cfg` (gitignored) override the defaults in code. If a changed default has no effect, that file is why.

## Coordinates and drawing

- Sprites are centred on `position`, and y points down. Positions are in world units, not window pixels (see `RenderingSystem.CalculateRenderScale`).
- Higher `drawOrder` draws on top. It is only read when the component is added, so set it before then. With equal values, the one added later is drawn *underneath*.
- The camera is `RenderingSystem.instance.cameraPosition`.

## Running

- `python main.py` in the project's virtual environment, with the repo root as the working directory.
- `python main.py headless` runs with no window, as a dedicated server. Systems with `removeOnHeadless = True` (rendering, UI, audio, debug) are removed from the scene.
- The engine starts a separate network process, which on Windows imports `main.py` again. Keep the `if __name__ == "__main__":` guard, and avoid import-time side effects.
- `Log(message, level)` from `engine.logging` also writes to `logging/`. **`Log(..., LOG_ERRORS)` shows an error box and raises an exception**; use `LOG_WARNINGS` for problems the game can survive.
- There is no test suite. Check changes by running the game.

## Style

Follow the existing code: PascalCase methods, camelCase attributes and variables, a leading underscore for internals, and lowercase module filenames.
