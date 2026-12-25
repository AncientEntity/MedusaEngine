---
name: medusa-sprites-and-effects
description: Sprites, sprite sheets, animation, tinting, particles, lighting and audio in MedusaEngine. Use when adding art, animations, visual effects, lights or sounds, or debugging a sprite that is invisible or tinted wrongly, an effect that changes every entity at once, or a sound that won't play.
---

# Sprites and effects

## Loading art

Sheets are loaded once, in `game/assets.py`:

```python
worldTileset = SpriteSheet("game/art/world_tileset.png", 16)            # grid of 16x16
dungeonTileSet = SpriteSheet("game/art/sheet.png", -1, "game/art/map")  # named regions
```

- Grid sheets: `sheet[(column, row)]`, or `sheet[index]` counting left to right, then down.
- Named sheets: `sheet["knight_f_idle_anim_f0"]`. Each line of the map file is `name x y width height`.
- Lookups return a `pygame.Surface`, not a `Sprite`.
- **Don't create a `Sprite` when a module is imported.** It needs the display and raises `cannot convert without pygame.display initialized`. Sheets are fine there; create sprites in components, prefabs or scenes.

## Sprite

`Sprite(path or surface)`, shown with `SpriteRenderer(sprite, drawOrder=0, screenSpace=False)`. Swap it later with `renderer.SetSprite(sprite)`. `renderer.offset` shifts it from the entity.

| Method | Effect |
|---|---|
| `SetTint((r, g, b))` | **Adds** to the colours, so it only brightens. `None` removes it |
| `SetColor((r, g, b))` | Replaces every pixel's colour, keeping the shape. Good for hit flashes |
| `SetAlpha(0-255)` | Transparency |
| `SetScale((x, y))` / `SetPixelScale((w, h))` | Multiplier / exact pixel size |
| `SetFlipX(bool)` / `SetFlipY(bool)` | Mirror |
| `SetRotation(degrees)` | Counter-clockwise |

- **Changes affect everything sharing the sprite.** Give each entity its own with `sprite.Copy()`.
- Each change rebuilds the image, so avoid changing many sprites every frame. Setting the same value again is free.
- Don't chain calls. A setter returns `None` when the value hasn't changed.

## AnimatedSprite

```python
idle = AnimatedSprite([sheet["run_f0"], sheet["run_f1"], sheet["run_f2"]], 8)   # frames, fps
```

It loops forever on its own clock. To change animation, assign another one to the renderer: `renderer.sprite = self.runAnim`.

- Only `SetTint`, `SetFlipX`, `SetRotation` and `SetPixelScale` work on it. **`SetColor`, `SetAlpha`, `SetScale` and `SetFlipY` silently do nothing.** Apply those to each frame, by passing `Sprite` objects as the frames.
- **`Copy()` shares the frames**, so tinting the copy tints the original. Build a new `AnimatedSprite` per entity from the sheet's surfaces, as `PlayerComponent` does.
- Flip the idle and run animations together, or the character turns around when it stops.

`StackedSprite` fakes 3D from layered slices. It pre-renders 360 angles, so create each one once and reuse it.

## Particles

```python
emitter = ParticleEmitterComponent()
emitter.sprite = Sprite("game/art/crate.png")   # optional
emitter.particlesPerSecond = 40
emitter.maxParticles = 100
emitter.lifeTimeRange = [0.2, 1.0]
emitter.gravity = [0, -35]                      # negative y floats up
emitter.spawnBounds = pygame.Rect(-5, -5, 5, 5)

def Initialize(particle):
    particle.velocity = [random.uniform(-40, 40), random.uniform(-40, 40)]
emitter.particleInitializeFunction = Initialize
```

- `spawnBounds` is read as **minX, minY, maxX, maxY**, not as a width and height. Use whole numbers, with each max at least its min, or it raises `ValueError`.
- One-off burst: set `doSpawning = False`, then call `emitter.NewParticle()` in a loop once the emitter is on an entity. This ignores `maxParticles`.
- Particles are drawn by the emitter, so deleting its entity removes them at once. Particles can't be screen space.

## Lighting

Add `LightingSystem()` (`engine.systems.lighting`) **after** `RenderingSystem`, then put a `LightComponent(brightness, radius, color)` on entities.

- `lightingSystem.worldBrightness` works backwards from its name: it is the **darkness**. 0 is full daylight, 255 is black, and the default is 200.
- `radius` must be an int.
- To change `color`, assign a new tuple. Editing a list in place isn't noticed.
- Changing brightness, radius or color redraws the light, which is slow for a big radius. Don't flicker many lights every frame.
- **The darkness covers the UI**, because it draws at `drawOrder` 1000 and text defaults to 100. Give UI a `drawOrder` above 1000.
- Lights from a Tiled map: add point objects named `light` with `brightness`, `radius` (int) and `color` properties, then call `CreateLightsFromLevelScene(self)` on the system in `LevelStart`. It raises `TypeError` if the map has no `light` objects, and stops at the first one without properties.

## Audio

Add `AudioSystem()` (`engine.systems.audio`) to the scene. Without it nothing plays, and there is no error.

```python
CreateAudioSingle(currentScene, "Jump", "game/art/jump.ogg", 0.5)   # engine.prefabs.audio.AudioSinglePrefab

music = AudioPlayer("game/art/music.ogg", playOnStart=True, volume=0.4)
music.loops = True
currentScene.CreateEntity("Music", [0, 0], [music])
```

- `CreateAudioSingle` plays once and deletes its entity. Use it for sound effects.
- For varied sounds, pass `RandomAudioClip(["a.ogg", "b.ogg"])` as the clip.
- For sounds played often, load an `AudioClip` once and pass that instead of a path, which reloads the file every time.
- **An `AudioPlayer` can't be restarted after `Stop()`**: it starts and is cut off on the next frame. Create a new one instead.
- `Play()` while it's already playing queues another play rather than overlapping. For overlap, use separate entities.
- Creating a clip raises `mixer not initialized` on a headless server. Skip it there with `IsHeadless()` from `engine.tools.platform`.
- Web builds only support OGG.

## Checking

Take a screenshot with `medusa-run-and-test` to confirm how something looks. It can't check sound or how smooth an animation is, so ask the user to try those.
