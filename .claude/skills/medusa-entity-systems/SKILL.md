---
name: medusa-entity-systems
description: How to write Components and EntitySystems in MedusaEngine - system lifecycle, querying and changing components, creating and deleting entities, timed events, and physics hooks. Use when adding or changing gameplay logic, creating a new system or component, or debugging a system that isn't running or can't find its components.
---

# Components and EntitySystems

Components hold data and systems hold logic. Game code goes in `game/components/` and `game/systems/`; a small component can share a file with its system, as in `game/systems/NPCSystem.py`.

## Example

```python
from engine.ecs import Component, EntitySystem, Scene


class HealthComponent(Component):
    def __init__(self, maxHealth=100):
        super().__init__()
        self.maxHealth = maxHealth
        self.health = maxHealth
        self.regenPerSecond = 5


class HealthSystem(EntitySystem):
    def __init__(self):
        super().__init__([HealthComponent])   # target components

    def OnNewComponent(self, component : HealthComponent):
        component.health = component.maxHealth

    def Update(self, currentScene : Scene):
        for health in currentScene.components[HealthComponent][:]:   # copied, as we may delete
            health.health = min(health.maxHealth, health.health + health.regenPerSecond * self.game.deltaTime)
            if health.health <= 0:
                currentScene.DeleteEntity(health.parentEntity)
```

Then add the system to the scene's `systems` list. **A system does nothing until a scene includes it.**

## Lifecycle

| Method | When |
|---|---|
| `__init__` | Scene is constructed. `self.game` is still `None` |
| `OnEnable(scene)` | Scene starts. `self.game` is set, but `scene.components` lists are still empty, even for entities the scene already created |
| `OnNewComponent(component)` | Start of the next `scene.Update()` after a target component is added. Do per-component setup here |
| `Update(scene)` | Every frame, in `scene.systems` order |
| `OnDeleteComponent(component)` | Component or its entity is removed |
| `OnDisable(scene)` | Scene is being replaced. Remove any global hooks here |

- The PyCharm template in `.idea/fileTemplates` uses the name `OnDestroyComponent`. The engine never calls that; the method is `OnDeleteComponent`.
- Set `self.removeOnHeadless = True` in `__init__` for systems that only matter with a window. Other systems must cope without them: `RenderingSystem.instance` is `None` on a headless server.

## Finding things

- All of a type: `currentScene.components[HealthComponent]`
- On the same entity: `component.parentEntity.GetComponent(PhysicsComponent)` (or `None`), and `GetComponents` for all of them
- Another system: `currentScene.GetSystemByClass(PhysicsSystem)`, exact class only

**Inheritance works differently in each place.** `targetComponents`, `GetComponent` and `GetComponents` include subclasses. `scene.components[X]` holds only components whose type is exactly `X`. To loop over a family of types, keep your own list in `OnNewComponent`/`OnDeleteComponent`, as `UISystem` does.

`scene.components[X]` raises `KeyError` if no active system targets `X` and none was ever added. Either target it or use `.get(X, [])`.

## Creating and removing

- Entity: `currentScene.CreateEntity("Name", [x, y], [components])`, or a prefab through `assets.Instantiate`
- Remove an entity: `currentScene.DeleteEntity(entity)`
- Add to an existing entity: `currentScene.AddComponent(component, entity)`. Don't append to `entity.components`; systems won't see it.
- Remove a component: `currentScene.RemoveComponent(component)`. This unregisters it from systems but leaves it in `entity.components`, so `GetComponent` still finds it. Also call `entity.components.remove(component)` if that matters.
- New components are visible to `GetComponent` at once, but reach `scene.components` and `OnNewComponent` only on the next `scene.Update()`.
- Loop over a copy (`[:]`) whenever the loop can delete entities.
- Pass each entity its own position list. Copy shared ones, such as Tiled object positions: `obj["position"][:]`.
- `component.enabled` is only respected by `RenderingSystem`. Check it yourself in your own systems.

## Timed events

```python
event = TimedEvent(self.Explode, args=(bomb,), startDelay=2.0, repeatDelay=0, repeatCount=1)
self.StartTimedEvent(event)     # self.CancelTimedEvent(event) to stop it
```

`TimedEvent` is in `engine.datatypes.timedevents`. `repeatCount=None` repeats forever, waiting `repeatDelay` between runs.

**Known bug:** a system's events are sorted the wrong way round, so a longer event can hold up shorter ones. For example, start a 0.2s event and then a 1s event, and both fire at 1s. Where one system needs several different delays at once, count down with `deltaTime` on the component instead.

## Physics

Add `PhysicsSystem()` to the scene, and a `PhysicsComponent` to the entity.

- Move with `physics.AddVelocity((x, y))`, `physics.velocity = [x, y]`, or `physics.Move((dx, dy))` for a one-off step. Scale by `self.game.deltaTime`. Setting `position` directly teleports, ignoring collisions.
- `physicsLayer` is the entity's own layer; `collidesWithLayers` blocks; `triggersWithLayers` only fires callbacks.
- Callbacks: `physics.onTriggerStart.append(func)`, where `func(selfPhysics, otherPhysics)` receives components. Use `.parentEntity` to get the entity.
- Ground check: `physics.touchingDirections["bottom"]` or `physics.IsTouchingDirection("down")`.
- `bounds` is taken from the sprite unless `mapToSpriteOnStart = False`. Set that to `False` when you give your own bounds.
- `static = True` for things that never move.
- `PhysicsSystem` reads the scene's tilemaps, so a scene without a `RenderingSystem` or any `TilemapRenderer` fails with a `KeyError`.

## Checklist

1. Component calls `super().__init__()`; system passes its target list to `super().__init__([...])`.
2. System is added to every scene that needs it, in a sensible order.
3. Movement and timers use `self.game.deltaTime`.
4. No setup in `OnEnable` that depends on components existing.
5. In multiplayer, decide who runs the logic. See `medusa-multiplayer`.
