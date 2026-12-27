import math

import pygame

from engine.constants import CURSOR_NONE
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.jellylinks import controls, ui
from game.jellylinks.components.canvasrenderer import CanvasRenderer
from game.jellylinks.components.menuitem import MenuItem
from game.jellylinks.sound import PlaySound

MENU_ORDER = 500
REPEAT_DELAY = 0.35
REPEAT_RATE = 0.09


class MenuSystem(EntitySystem):
    """Runs menus with the keyboard and the mouse. Has to come after the UISystem in a scene."""
    def __init__(self):
        super().__init__([MenuItem])
        self.removeOnHeadless = True
        self.items = []
        self.selected = None
        self.onBack = None
        self.scene = None

        self._lastMouse = None
        self._mouseWasDown = True
        self._dragging = None
        self._held = None
        self._holdTime = 0.0
        self._capture = None    # Function waiting for a key press
        self._fresh = 0         # Frames to ignore input for after opening

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene

    # ---- Opening and closing ----
    def Open(self, items, onBack=None, selected=0):
        self.Close()
        self.items = items
        self.onBack = onBack
        for item in items:
            canvas = CanvasRenderer(item.bounds, MENU_ORDER)
            self.scene.CreateEntity("Menu " + item.label, [0, 0], [item, canvas])
        self.selected = items[selected] if items else None
        self._mouseWasDown = True
        self._fresh = 2
        for item in items:
            self._Draw(item)

    def Close(self):
        for item in self.items:
            if item.parentEntity:
                self.scene.DeleteEntity(item.parentEntity)
            item.SetParent(None)
        self.items = []
        self.selected = None
        self.onBack = None
        self._dragging = None
        self._capture = None

    def IsOpen(self):
        return bool(self.items)

    def CaptureKey(self, function):
        """Sends the next key press to a function, for rebinding. Escape sends None."""
        self._capture = function
        self._fresh = 1

    def Refresh(self):
        for item in self.items:
            item.lastLook = None

    # ---- Frame ----
    def Update(self, currentScene: Scene):
        if not self.items:
            return
        if self._fresh > 0:
            self._fresh -= 1
        elif self._capture:
            key = controls.FirstKeyDown()
            if key is not None:
                function, self._capture = self._capture, None
                function(None if key == pygame.K_ESCAPE else key)
                self._fresh = 1
        else:
            self._UpdateMouse()
            self._UpdateKeys()
        for item in self.items:
            self._Draw(item)

    def _UpdateMouse(self):
        mouse = RenderingSystem.instance.screenMousePosition
        isDown = Input.MouseButtonPressed(0)
        clicked = isDown and not self._mouseWasDown
        self._mouseWasDown = isDown
        moved = self._lastMouse is not None and mouse != self._lastMouse
        self._lastMouse = mouse
        if not isDown:
            self._dragging = None
        if self._dragging:
            self._DragSlider(self._dragging, mouse[0])
            return
        if not moved and not clicked:
            return
        for item in self.items:
            if item.cursorState != CURSOR_NONE:
                if item is not self.selected:
                    self._Select(item)
                if clicked:
                    if item.onAdjust and isinstance(item.getValue(), float):
                        self._dragging = item
                    elif item.onAdjust and not item.onSelect:
                        self._Adjust(item, 1 if mouse[0] >= item.parentEntity.position[0] else -1)
                    else:
                        self._Activate(item)
                return

    def _UpdateKeys(self):
        if controls.Down("back") and self.onBack:
            PlaySound(self.scene, "ui_back")
            self.onBack()
            return
        if controls.Down("confirm") and self.selected:
            self._Activate(self.selected)
            return
        for name, direction in (("up", (0, -1)), ("down", (0, 1)), ("left", (-1, 0)), ("right", (1, 0))):
            if controls.Down(name):
                self._held, self._holdTime = name, 0.0
                self._Move(direction)
                return
            if self._held == name:
                if not controls.Pressed(name):
                    self._held = None
                    continue
                self._holdTime += self.game.deltaTime
                if self._holdTime > REPEAT_DELAY:
                    self._holdTime -= REPEAT_RATE
                    self._Move(direction)
                    return

    def _Move(self, direction):
        if self.selected is None:
            return
        if direction[0] and self.selected.onAdjust:
            self._Adjust(self.selected, direction[0])
            return
        best, bestScore = None, math.inf
        fromX, fromY = self.selected._anchorOffset
        for wrap in (False, True):      # Nothing further on that way, so go around to the other side
            for item in self.items:
                dx, dy = item._anchorOffset[0] - fromX, item._anchorOffset[1] - fromY
                ahead = dx * direction[0] + dy * direction[1]
                aside = abs(dx * direction[1]) + abs(dy * direction[0])
                if item is self.selected or (ahead <= 1 if not wrap else ahead >= -1):
                    continue
                if wrap and direction[0]:
                    continue
                score = ahead + aside * 2.5
                if score < bestScore:
                    best, bestScore = item, score
            if best:
                break
        if best:
            self._Select(best)

    def _Select(self, item):
        self.selected = item
        PlaySound(self.scene, "ui_move")

    def _Activate(self, item):
        if not item.usable:
            PlaySound(self.scene, "ui_deny")
            if item.onDeny:
                item.onDeny()
        elif item.onSelect:
            PlaySound(self.scene, "ui_select")
            item.onSelect()
        elif item.onAdjust:
            self._Adjust(item, 1)

    def _Adjust(self, item, direction):
        item.onAdjust(direction)
        PlaySound(self.scene, "ui_move")

    def _DragSlider(self, item, mouseX):
        left, width = self._SliderSpan(item)
        target = (mouseX - (item.parentEntity.position[0] - item.bounds[0] / 2 + left)) / width
        for _ in range(20):     # Sliders only know how to move by a step
            value = item.getValue()
            if abs(target - value) < 0.051 or not 0 <= round(value + math.copysign(0.05, target - value), 2) <= 1:
                break
            before = value
            item.onAdjust(1 if target > value else -1)
            if item.getValue() == before:
                break

    @staticmethod
    def _SliderSpan(item):
        return item.bounds[0] // 2 + 4, item.bounds[0] // 2 - 20

    # ---- Looks ----
    def _Draw(self, item):
        selected = item is self.selected
        value = item.getValue() if item.getValue else None
        look = (selected, value, item.label, item.usable)
        if look == item.lastLook:
            return
        item.lastLook = look
        canvas = item.parentEntity.GetComponent(CanvasRenderer).surface
        canvas.fill((0, 0, 0, 0))
        if item.draw:
            item.draw(canvas, item, selected)
            return
        width, height = item.bounds
        style = ui.BUTTON_SELECTED if selected else ui.BUTTON if item.usable else ui.SLOT
        canvas.blit(ui.Panel(width, height, style), (0, 0))
        color = ui.WHITE if item.usable else ui.GREY
        size = 2 if height >= 26 and value is None else 1
        textY = height // 2 - (10 if size == 2 else 6)
        if value is None:
            ui.DrawText(canvas, item.label, (width // 2, textY), size, color)
            return
        ui.DrawText(canvas, item.label, (10, textY), 1, color, align="left")
        if isinstance(value, float):
            left, span = self._SliderSpan(item)
            pygame.draw.rect(canvas, ui.INK, (left - 2, height // 2 - 4, span + 4, 8), border_radius=3)
            pygame.draw.rect(canvas, ui.AQUA, (left, height // 2 - 2, max(1, int(span * value)), 4), border_radius=2)
            pygame.draw.circle(canvas, ui.INK, (left + int(span * value), height // 2), 6)
            pygame.draw.circle(canvas, ui.CREAM, (left + int(span * value), height // 2), 4)
        else:
            text = f"< {value} >" if item.onAdjust else value
            ui.DrawText(canvas, text, (width - 10, textY), 1, ui.CREAM if selected else ui.GOLD, align="right")
