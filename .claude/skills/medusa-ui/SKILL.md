---
name: medusa-ui
description: Building UI in MedusaEngine with UISystem, RectTransformComponent anchors and bounds, TextRenderer, SpriteRenderer and ButtonComponent. Use when adding or debugging HUDs, menus, buttons, text or layout, including UI that is misplaced, wrongly sized, not clickable or not updating.
---

# UI

UI is made of ordinary entities. A `RectTransformComponent` handles layout, and a `TextRenderer` or `SpriteRenderer` on the same entity does the drawing.

The scene needs both systems, **`RenderingSystem` before `UISystem`**, or it crashes on load. `LevelScene` already has a `RenderingSystem`, so there just append `UISystem()`. Neither system exists on a headless server.

## Example

```python
from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.constants import ALIGN_TOPLEFT, ALIGN_CENTER

panelRect = RectTransformComponent(ALIGN_TOPLEFT, anchorOffset=(4, 4), bounds=(0.4, 0.15))
self.CreateEntity("Panel", [0, 0], [panelRect, SpriteRenderer(panelSprite, drawOrder=50, screenSpace=True)])

self.scoreText = TextRenderer("Score: 0", 12, "Arial")
self.CreateEntity("Score", [0, 0], [self.scoreText,
                  RectTransformComponent(ALIGN_CENTER, bounds=(0.9, 0.8), parent=panelRect)])

self.scoreText.SetText("Score: 10")   # later
```

## Coordinates

- (0, 0) is the **centre** of the screen, and y points down.
- Units are scaled pixels, not window pixels. An 800x600 window is about 267x200 units at the default scale.
- With a `RectTransformComponent`, the layout sets the entity's `position`. Setting it yourself gets overwritten.

## RectTransformComponent

`RectTransformComponent(anchor, anchorOffset, bounds, parent, screenSpace)`

- **`anchor`**: an `ALIGN_*` constant. The matching edge or corner of the element is placed on that point of the parent.
- **`parent`**: another `RectTransformComponent` (not an entity). The default is the whole screen.
- **`bounds`**: width and height, each value read separately:
  - up to and including 1: fraction of the parent
  - above 1: units
  - `None`: square, copying the other side, e.g. `(None, 0.6)`
- **`anchorOffset`**: each value read separately:
  - between 0 and 1: fraction of the parent, moving **inward** from the anchored edge. Does nothing on an axis where the anchor is centred.
  - anything else, including all negatives: units, in plain screen directions. So 10 units in from the bottom right is `(-10, -10)`.

**Create parents before their children.** A child that is registered first crashes with `'NoneType' object has no attribute 'position'`.

To change the layout later, use `SetBounds`, `SetAnchorOffset` or `SetParent`, passing a new tuple rather than an edited list. There is no setter for the anchor: set `rect._anchor` and then `rect.changed = True`.

Deleting a parent does not delete its children, and a deleted child stays linked to its parent. When removing UI, delete the children yourself and call `childRect.SetParent(None)` on each one.

Layout updates by itself when the window is resized.

## Text

`TextRenderer(text, textSize, font)`, where the font is a system font name, a font file path, or an `engine.datatypes.font.Font`.

- Setters: `SetText`, `SetColor` (default black), `SetFont(font, bold, italic)`, `SetAlign`, `SetAlpha`, `SetShadow`. Each redraws only if the value changed.
- **With a rect on the same entity, text is resized to fit it** (70% of the rect's height, reduced if too wide) and `textSize` is ignored. To keep your size, call `SetRectMargin(None)` before creating the entity; text that is too wide still shrinks.
- `SetAlign` places the text within its rect and is separate from the rect's anchor. `ALIGN_CENTERBOTTOM` isn't handled properly for text; use another alignment and position the rect instead.
- `screenSpace` defaults to `True` for text but **`False` for `SpriteRenderer`**. Pass `screenSpace=True` for UI sprites.
- For text in the world, such as name tags, set `screenSpace = False` and don't add a rect.

## Sprites

A sprite with a rect on the same entity is stretched to the rect's size. Set `spriteRenderer.rectMargin = (0.9, 0.9)` to make it smaller than the rect.

Text defaults to `drawOrder` 100 and sprites to 0, so text appears above its panel. Set `drawOrder` before the entity is created.

## Buttons

```python
from engine.prefabs.ui.ButtonPrefab import CreateButtonPrefab
from engine.components.ui.buttoncomponent import ButtonComponent

playButton = CreateButtonPrefab(self, Sprite("game/art/button.png"), "Play", "Arial")
playButton.GetComponent(ButtonComponent).SetParent(panelRect)
```

- `ButtonComponent` **is** a `RectTransformComponent`, so don't add a second one. It starts centred, at the sprite's size.
- To put a button somewhere, create an invisible rect there and parent the button to it, or set `_anchor` as described above.
- Give each button its own `Sprite`. `UISystem` sets the tint every frame (`hoveringTint`, `clickingTint`), so a shared sprite would tint every button, and your own `SetTint` calls are overwritten.

**There is no click callback.** A button only has `cursorState`: `CURSOR_NONE`, `CURSOR_HOVERING` or `CURSOR_PRESSED`. Pressed lasts for as long as the mouse is held, so detect the change yourself:

```python
class ClickComponent(Component):
    def __init__(self, onClick):
        super().__init__()
        self.onClick = onClick
        self.lastState = CURSOR_NONE


class ClickSystem(EntitySystem):
    def __init__(self):
        super().__init__([ClickComponent])
        self.removeOnHeadless = True

    def Update(self, currentScene : Scene):
        for click in currentScene.components[ClickComponent][:]:
            state = click.parentEntity.GetComponent(ButtonComponent).cursorState
            wasHovering = click.lastState == CURSOR_HOVERING
            click.lastState = state   # before onClick, which may delete the button
            if state == CURSOR_PRESSED and wasHovering:
                click.onClick()
```

Add `ClickSystem()` after `UISystem()`, then `scene.AddComponent(ClickComponent(self.StartGame), playButton)`. Checking for `CURSOR_HOVERING` first ignores a press that began elsewhere and was dragged onto the button.

## Debugging

- Draw every rect and anchor point: temporarily call `currentScene.GetSystemByClass(UISystem).DebugDrawRects()` inside `RenderingSystem.Update`, just before the final `self.game.display.blit(...)`. Called from any other system it shows nothing, because the render target is cleared at the start of that method and copied to the window at the end.
- Find an element by entity name: `uiSystem.GetRectTransformByName("Panel")`.
- Not visible? Check `screenSpace`, `drawOrder`, that `UISystem` is in the scene, and text colour against the background.
- In a system, use `RenderingSystem.instance`. `UISystem` writes `RenderingSystem().instance`, which builds a whole new system each time; don't copy that.
