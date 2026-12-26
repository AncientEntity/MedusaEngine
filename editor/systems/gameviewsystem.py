import pygame

from editor import theme
from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.constants import MODE_EDIT
from engine.datatypes.sprites import GetSprite
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem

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
        if rendering and embedded.mode == MODE_EDIT:
            self.EditWithMouse(currentScene, rendering)
        else:
            self.dragOffset = None
            self.lastPanPosition = None

        if rendering and currentScene.selectedEntity and (embedded.mode == MODE_EDIT or embedded.paused):
            self.DrawSelection(currentScene, rendering)

        self.game.display.blit(pygame.transform.scale(embedded.display, embedded.viewport.rect.size), embedded.viewport.rect)

    def EditWithMouse(self, currentScene, rendering):
        embedded = currentScene.embedded
        mouse = Input.MousePosition()
        inView = embedded.viewport.Contains(mouse)
        displayPosition = embedded.viewport.WindowToDisplay(mouse)
        screenPosition = [displayPosition[0] / rendering._renderScale, displayPosition[1] / rendering._renderScale]
        worldPosition = rendering.ScreenToWorldPosition(screenPosition)

        # Select and drag entities
        isPressed = Input.MouseButtonPressed(0)
        if isPressed and not self.wasPressed and inView:
            entity = self.FindEntityAt(currentScene, rendering, worldPosition)
            currentScene.Select(entity)
            self.hasDragged = False
            self.pressPosition = mouse
            # In a scene file only its own entities can be moved, others are part of the map.
            if entity and (currentScene.document is None or currentScene.selectedIndex is not None):
                self.dragOffset = (entity.position[0] - worldPosition[0], entity.position[1] - worldPosition[1])
        elif isPressed and self.dragOffset and currentScene.selectedEntity and (self.hasDragged or mouse != self.pressPosition):
            self.hasDragged = True
            target = [round(worldPosition[0] + self.dragOffset[0]), round(worldPosition[1] + self.dragOffset[1])]
            embedded.MoveEntity(currentScene.selectedEntity, target)
        elif not isPressed:
            if self.dragOffset and self.hasDragged:
                currentScene.CommitMove()
            self.dragOffset = None
        self.wasPressed = isPressed

        # Move the camera
        if Input.MouseButtonPressed(2) and (inView or self.lastPanPosition):
            if self.lastPanPosition:
                rendering.cameraPosition = [rendering.cameraPosition[0] - screenPosition[0] + self.lastPanPosition[0],
                                            rendering.cameraPosition[1] - screenPosition[1] + self.lastPanPosition[1]]
            self.lastPanPosition = screenPosition
        else:
            self.lastPanPosition = None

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
        bounds = self.GetWorldBounds(currentScene.selectedEntity)
        if not bounds:
            return
        scale = rendering._renderScale
        topLeft = rendering.WorldToScreenPosition(bounds.topleft)
        outline = pygame.Rect(topLeft[0] * scale, topLeft[1] * scale, bounds.width * scale, bounds.height * scale)
        pygame.draw.rect(currentScene.embedded.display, theme.COLOR_EDIT, outline.inflate(6, 6), 2)
