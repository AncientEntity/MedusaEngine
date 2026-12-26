import math

import pygame

from editor import theme
from editor.embeddedengine import FILE_ENTITY
from editor.textinput import IsAltPressed, IsCtrlPressed, IsShiftPressed
from engine.components.physicscomponent import PhysicsComponent
from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.constants import MODE_EDIT
from engine.datatypes.sprites import GetSprite
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem

ZOOM_LEVELS = (0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4)
MIN_GRID_SPACING = 6 # Pixels between grid lines. Lines are left out if they would be closer.
ARROW_LENGTH = 56 # Window pixels
ARROW_WIDTH = 7 # On both sides of the line, for clicking it.
HANDLE_SIZE = 12 # Size in world units of entities that don't have a sprite or text.


# Runs the embedded game, draws it into the middle of the window, and lets the mouse edit its scene.
class GameViewSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True

        self.hasDragged = False
        self.dragOffset = None # From the mouse to the dragged entity's position, None if nothing is dragged.
        self.lastPanPosition = None
        self.wasPressed = False
        self.pressPosition = None
        self.dragAxis = None # 0 or 1 when dragging one of the arrows, which only moves along that axis.
        self.hovered = None # Entity below the mouse
        self.dragStarts = {} # {entity : its position before it was dragged}
        self.boxStart = None # World position where a box select started, None if there isn't one.
        self.worldPosition = None # Of the mouse, None if it isn't over the scene.

    def Update(self, currentScene : Scene):
        embedded = currentScene.embedded
        window = self.game.display.get_rect()
        area = pygame.Rect(theme.LEFT_WIDTH, theme.TOOLBAR_HEIGHT, max(1, window.width - theme.LEFT_WIDTH - theme.RIGHT_WIDTH),
                           max(1, window.height - theme.TOOLBAR_HEIGHT - theme.STATUS_HEIGHT))
        embedded.viewport.FitInside(area)

        embedded.Tick()
        currentScene.RefreshSelection() # The tick may have deleted entities or changed scene.

        gameScene = embedded.GetCurrentScene()
        if not gameScene:
            return # Failed to load, the status bar shows why.

        rendering = gameScene.GetSystemByClass(RenderingSystem)
        self.hovered = None
        if rendering and (embedded.mode == MODE_EDIT or embedded.paused): # While paused things can only be selected.
            self.EditWithMouse(currentScene, rendering)
        else:
            self.dragOffset = self.boxStart = self.worldPosition = None
            self.lastPanPosition = None

        if rendering and embedded.mode == MODE_EDIT and currentScene.preferences.Get("showGrid"):
            self.DrawGrid(currentScene, rendering)
        if rendering and currentScene.preferences.Get("showColliders"):
            self.DrawColliders(currentScene, rendering)
        if self.hovered:
            pygame.draw.rect(embedded.display, theme.COLOR_HOVER, self.WorldToDisplayRect(rendering, self.GetWorldBounds(self.hovered)).inflate(4, 4), 1)
        if rendering and currentScene.selectedEntity and (embedded.mode == MODE_EDIT or embedded.paused):
            self.DrawSelection(currentScene, rendering)
        if rendering and self.boxStart:
            pygame.draw.rect(embedded.display, theme.COLOR_EDIT, self.WorldToDisplayRect(rendering, self.GetBox()), 1)

        self.game.display.blit(pygame.transform.scale(embedded.display, embedded.viewport.rect.size), embedded.viewport.rect)
        if rendering and embedded.mode == MODE_EDIT:
            self.DrawArrows(currentScene, rendering)

    def EditWithMouse(self, currentScene, rendering):
        embedded = currentScene.embedded
        mouse = Input.MousePosition()
        inView = embedded.viewport.Contains(mouse)
        displayPosition = embedded.viewport.WindowToDisplay(mouse)
        screenPosition = [displayPosition[0] / rendering._renderScale, displayPosition[1] / rendering._renderScale]
        isEditing = embedded.mode == MODE_EDIT
        if inView and Input.scroll and isEditing:
            self.Zoom(embedded, rendering, displayPosition)
            screenPosition = [displayPosition[0] / rendering._renderScale, displayPosition[1] / rendering._renderScale]
        worldPosition = rendering.ScreenToWorldPosition(screenPosition)
        self.worldPosition = worldPosition if inView or self.boxStart else None

        # Select and drag entities
        isPressed = Input.MouseButtonPressed(0)
        if isPressed and not self.wasPressed and inView:
            self.hasDragged = False
            self.pressPosition = mouse
            self.Press(currentScene, rendering, worldPosition, mouse)
        elif isPressed and self.dragOffset and currentScene.selectedEntity and (self.hasDragged or mouse != self.pressPosition):
            self.hasDragged = True
            self.Drag(currentScene, worldPosition)
        elif not isPressed:
            if self.dragOffset and self.hasDragged:
                currentScene.CommitMove(self.dragStarts)
            elif self.dragOffset and self.dragAxis is None and len(currentScene.selectedIndices) > 1:
                currentScene.Select(currentScene.selectedEntity) # Clicked one of the selected entities, without dragging them.
            if self.boxStart:
                self.SelectBox(currentScene)
            self.dragOffset = self.boxStart = self.dragAxis = None
            if inView and self.GetArrowAt(currentScene, rendering, mouse) is None:
                self.hovered = self.FindEntityAt(currentScene, rendering, worldPosition)
        self.wasPressed = isPressed

        # Move the camera
        if isEditing and (Input.MouseButtonPressed(1) or Input.MouseButtonPressed(2)) and (inView or self.lastPanPosition):
            if self.lastPanPosition:
                rendering.cameraPosition = [rendering.cameraPosition[0] - screenPosition[0] + self.lastPanPosition[0],
                                            rendering.cameraPosition[1] - screenPosition[1] + self.lastPanPosition[1]]
            self.lastPanPosition = screenPosition
        else:
            self.lastPanPosition = None

    def IsDragging(self):
        return self.dragOffset is not None or self.boxStart is not None

    def Press(self, currentScene, rendering, worldPosition, mouse):
        self.dragAxis = self.GetArrowAt(currentScene, rendering, mouse)
        if self.dragAxis is not None:
            self.StartDragging(currentScene, worldPosition)
            return

        entity = self.FindEntityAt(currentScene, rendering, worldPosition)
        key = currentScene.embedded.GetEntityKey(entity) if entity else None
        index = key[1] if key and key[0] == FILE_ENTITY else None
        isAdding = IsCtrlPressed() or IsShiftPressed()
        if not entity:
            if not isAdding:
                currentScene.Select(None)
            if currentScene.CanEditEntities():
                self.boxStart = worldPosition
            return
        if isAdding and index is not None and currentScene.CanEditEntities():
            currentScene.ToggleSelected(index)
            return

        if index is not None and index in currentScene.selectedIndices:
            # Keep the others selected so they can be dragged along, but make this the main one.
            currentScene.SelectIndices([i for i in currentScene.selectedIndices if i != index] + [index])
        else:
            currentScene.Select(entity)
        # Other entities are created by the map or by code.
        if currentScene.CanEditEntities() and index is not None:
            self.StartDragging(currentScene, worldPosition)

    # Drags the selected entities.
    def StartDragging(self, currentScene, worldPosition):
        position = currentScene.selectedEntity.position
        self.dragOffset = (position[0] - worldPosition[0], position[1] - worldPosition[1])
        # Things on the screen don't move along with those in the world.
        self.dragStarts = {entity: list(entity.position) for entity in currentScene.GetSelectedFileEntities().values()
                           if self.GetWorldBounds(entity)}

    def Drag(self, currentScene, worldPosition):
        dragged = currentScene.selectedEntity
        if dragged not in self.dragStarts:
            return
        target = [worldPosition[0] + self.dragOffset[0], worldPosition[1] + self.dragOffset[1]]
        target = self.Snap(currentScene, target)
        start = self.dragStarts[dragged]
        if self.dragAxis is not None:
            target[1 - self.dragAxis] = start[1 - self.dragAxis]
        for entity, position in self.dragStarts.items():
            entity.position = [position[0] + target[0] - start[0], position[1] + target[1] - start[1]]

    # ---- Arrows on the selected entity ----

    # In window pixels, None if the selected entity can't be moved with them.
    def GetArrowOrigin(self, currentScene, rendering):
        entity = currentScene.selectedEntity
        if not entity or not currentScene.CanEditEntities() or currentScene.selectedIndex is None or not self.GetWorldBounds(entity):
            return None
        viewport = currentScene.embedded.viewport
        position = rendering.WorldToScreenPosition(entity.position)
        return [viewport.rect[axis] + position[axis] * rendering._renderScale * viewport.rect.size[axis] / viewport.displaySize[axis]
                for axis in (0, 1)]

    # 0 for x, 1 for y, or None. The middle is left out, as that drags the entity in any direction.
    def GetArrowAt(self, currentScene, rendering, mouse):
        origin = self.GetArrowOrigin(currentScene, rendering)
        if origin:
            distance = (mouse[0] - origin[0], origin[1] - mouse[1]) # The y arrow points up.
            for axis in (0, 1):
                if ARROW_WIDTH < distance[axis] <= ARROW_LENGTH + ARROW_WIDTH and abs(distance[1 - axis]) <= ARROW_WIDTH:
                    return axis
        return None

    # Drawn on the window instead of the game's display, so they always have the same size.
    def DrawArrows(self, currentScene, rendering):
        origin = self.GetArrowOrigin(currentScene, rendering)
        if not origin:
            return
        window = self.game.display
        active = self.dragAxis if self.dragOffset else self.GetArrowAt(currentScene, rendering, Input.MousePosition())
        x, y = origin
        window.set_clip(currentScene.embedded.viewport.rect)
        for axis, (end, head) in enumerate((((x + ARROW_LENGTH, y), ((8, 0), (-6, -6), (-6, 6))),
                                            ((x, y - ARROW_LENGTH), ((0, -8), (-6, 6), (6, 6))))):
            color = theme.COLOR_AXIS_ACTIVE if axis == active else theme.COLOR_AXES[axis]
            pygame.draw.line(window, color, origin, end, 3)
            pygame.draw.polygon(window, color, [(end[0] + point[0], end[1] + point[1]) for point in head])
        pygame.draw.rect(window, theme.COLOR_TEXT, (x - 4, y - 4, 8, 8))
        window.set_clip(None)

    # To the grid, or else to whole pixels.
    def Snap(self, currentScene, position):
        preferences = currentScene.preferences
        size = preferences.Get("gridSize") if preferences.Get("snapToGrid") != IsAltPressed() else 1
        return [round(round(value / size) * size, 3) for value in position]

    # None if pasted entities should keep their position.
    def GetPastePosition(self):
        currentScene = self.game.GetCurrentScene()
        if not self.worldPosition or not currentScene.preferences.Get("pasteAtMouse"):
            return None
        return self.Snap(currentScene, self.worldPosition)

    # Keeps what is under the mouse in the same place.
    def Zoom(self, embedded, rendering, displayPosition):
        level = min(range(len(ZOOM_LEVELS)), key=lambda i: abs(ZOOM_LEVELS[i] - rendering._zoom))
        level = max(0, min(level + (1 if Input.scroll > 0 else -1), len(ZOOM_LEVELS) - 1))
        def GetMouseWorldPosition():
            return rendering.ScreenToWorldPosition([value / rendering._renderScale for value in displayPosition])
        before = GetMouseWorldPosition()
        embedded.SetZoom(ZOOM_LEVELS[level])
        after = GetMouseWorldPosition()
        rendering.cameraPosition = [rendering.cameraPosition[axis] + before[axis] - after[axis] for axis in (0, 1)]
        self.lastPanPosition = None

    def GetBox(self):
        end = self.worldPosition or self.boxStart
        return pygame.FRect(min(self.boxStart[0], end[0]), min(self.boxStart[1], end[1]),
                            abs(self.boxStart[0] - end[0]), abs(self.boxStart[1] - end[1]))

    def SelectBox(self, currentScene):
        box = self.GetBox()
        if box.width < 1 and box.height < 1:
            return # Only a click
        found = []
        for index, entity in currentScene.embedded.GetFileEntities().items():
            bounds = self.GetWorldBounds(entity)
            if bounds and bounds.colliderect(box):
                found.append(index)
        if found:
            isAdding = IsCtrlPressed() or IsShiftPressed()
            others = [index for index in currentScene.selectedIndices if index not in found] if isAdding else []
            currentScene.SelectIndices(others + sorted(found))

    # The topmost entity at the position. The selected entity goes first, so it can be dragged from behind others.
    def FindEntityAt(self, currentScene, rendering, worldPosition):
        entities = [component.parentEntity for component in reversed(rendering._sortedDrawOrder)
                    if isinstance(component, (SpriteRenderer, TextRenderer, ParticleEmitterComponent))]
        if currentScene.selectedEntity:
            entities.insert(0, currentScene.selectedEntity)
        for entity in entities:
            bounds = self.GetWorldBounds(entity)
            if bounds and bounds.collidepoint(worldPosition):
                return entity
        return None

    # None if the entity can't be edited in the world, as its position is decided by the UI layout.
    def GetWorldBounds(self, entity):
        if entity.GetComponent(RectTransformComponent):
            return None
        sprite = entity.GetComponent(SpriteRenderer)
        text = entity.GetComponent(TextRenderer)
        if (sprite and sprite.screenSpace) or (text and text.screenSpace):
            return None

        bounds = pygame.FRect(0, 0, HANDLE_SIZE, HANDLE_SIZE)
        bounds.center = entity.position
        if sprite and sprite.sprite:
            surface = GetSprite(sprite.sprite)
            if surface:
                bounds.size = surface.get_size()
                bounds.center = (entity.position[0] + sprite.offset[0], entity.position[1] + sprite.offset[1])
        elif text and text._render:
            bounds.size = (text._render.get_width(), text._render.get_height())
            bounds.topleft = (entity.position[0] - text._alignOffset[0], entity.position[1] - text._alignOffset[1])
        return bounds

    def DrawSelection(self, currentScene, rendering):
        for entity in {currentScene.selectedEntity, *currentScene.GetSelectedFileEntities().values()}:
            bounds = self.GetWorldBounds(entity)
            if bounds:
                outline = self.WorldToDisplayRect(rendering, bounds).inflate(6, 6)
                pygame.draw.rect(currentScene.embedded.display, theme.COLOR_EDIT, outline, 2)

    def WorldToDisplayRect(self, rendering, rect):
        scale = rendering._renderScale
        topLeft = rendering.WorldToScreenPosition(rect.topleft)
        return pygame.Rect(topLeft[0] * scale, topLeft[1] * scale, rect.width * scale, rect.height * scale)

    # Where PhysicsSystem collides. Only those of entities, not of the map's tiles.
    def DrawColliders(self, currentScene, rendering):
        for entity in currentScene.GetGameEntities():
            body = entity.GetComponent(PhysicsComponent)
            if not body:
                continue
            bounds, sprite = body.bounds, entity.GetComponent(SpriteRenderer)
            if body.mapToSpriteOnStart and sprite and sprite.sprite and currentScene.embedded.mode == MODE_EDIT:
                bounds = (sprite.sprite.get_width(), sprite.sprite.get_height()) # It gets this size when the game starts.
            rect = pygame.FRect(0, 0, *bounds)
            rect.center = (entity.position[0] + body.offset[0], entity.position[1] + body.offset[1])
            pygame.draw.rect(currentScene.embedded.display, theme.COLOR_COLLIDER, self.WorldToDisplayRect(rendering, rect), 2)

    def DrawGrid(self, currentScene, rendering):
        display, scale = currentScene.embedded.display, rendering._renderScale
        spacing = currentScene.preferences.Get("gridSize")
        while spacing * scale < MIN_GRID_SPACING:
            spacing *= 2
        overlay = pygame.Surface(display.get_size(), pygame.SRCALPHA)
        for axis in (0, 1):
            start = rendering.ScreenToWorldPosition((0, 0))[axis]
            for i in range(math.ceil(start / spacing), int((start + display.get_size()[axis] / scale) // spacing) + 1):
                position = (i * spacing - start) * scale
                color = theme.COLOR_GRID_ORIGIN if i == 0 else theme.COLOR_GRID
                if axis == 0:
                    pygame.draw.line(overlay, color, (position, 0), (position, display.get_height()))
                else:
                    pygame.draw.line(overlay, color, (0, position), (display.get_width(), position))
        display.blit(overlay, (0, 0))

