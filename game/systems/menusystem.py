"""Menus, by keyboard or mouse. A scene opens one with menus.Open(Menu(...)), and they stack."""
import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game import controls, sound
from game.constants import AMBER, CREAM, INDIGO, INK, MIST, NAVY, NIGHT, SLATE, VIEW_H, VIEW_W
from game.ui import text

ROW = 17


class Button:
    def __init__(self, label, run, enabled=True, note=None):
        self.label = label          # Text, or a function returning it
        self.run = run
        self.enabled = enabled
        self.note = note            # Shown under the menu while selected. Text or function

    def Label(self):
        return self.label() if callable(self.label) else self.label

    def Adjust(self, direction):
        return False


class Slider(Button):
    """A 0 to 1 value in tenths."""
    def __init__(self, label, get, change):
        super().__init__(label, None)
        self.get = get
        self.change = change

    def Adjust(self, direction):
        self.change(max(0.0, min(1.0, round(self.get() * 10 + direction) / 10)))
        return True


class Choice(Button):
    """Left and right step through something."""
    def __init__(self, label, step, note=None):
        super().__init__(label, lambda: step(1), note=note)
        self.step = step

    def Adjust(self, direction):
        self.step(direction)
        return True


class Menu:
    def __init__(self, items, title=None, centre=(0, 0), width=150, draw=None, onBack=None, panel=True, dim=0):
        self.items = items
        self.title = title
        self.centre = centre
        self.width = width
        self.draw = draw            # Extra drawing: function(canvas, menu)
        self.onBack = onBack        # Run on Escape
        self.panel = panel
        self.dim = dim              # Darkness behind the menu, 0-255
        self.selected = next((i for i, item in enumerate(items) if item.enabled), 0)
        self.age = 0.0
        self.pop = 0.0


class MenuSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.stack = []
        self.lastMouse = None
        self.wasDown = True         # Ignore a button already held when the scene starts
        self.isDrawn = False
        self.openedFrame = False
        self.repeat = 0.0

    @property
    def current(self):
        return self.stack[-1] if self.stack else None

    def Open(self, menu):
        self.stack.append(menu)
        self.openedFrame = True     # The key that opened it shouldn't also press its first button.

    def Close(self):
        if self.stack:
            self.stack.pop()
        self.openedFrame = True

    def CloseAll(self):
        self.stack = []

    def Rects(self, menu):
        """The box around the menu, and one rectangle per item, in canvas pixels."""
        cx, cy = VIEW_W // 2 + menu.centre[0], VIEW_H // 2 + menu.centre[1]
        height = len(menu.items) * ROW + (24 if menu.title else 8)
        top = cy - height // 2
        box = pygame.Rect(cx - menu.width // 2, top, menu.width, height)
        first = top + (20 if menu.title else 4)
        return box, [pygame.Rect(box.x + 5, first + i * ROW, menu.width - 10, ROW - 2) for i in range(len(menu.items))]

    def Update(self, currentScene : Scene):
        menu = self.current
        if menu is None:
            if self.isDrawn:
                currentScene.menuCanvas.fill((0, 0, 0, 0))
                self.isDrawn = False
            self.wasDown = Input.MouseButtonPressed(0)
            return
        menu.age += currentScene.realDelta
        menu.pop = max(0.0, menu.pop - currentScene.realDelta * 6)
        if not self.openedFrame and not currentScene.IsBusy():
            self.HandleInput(currentScene, menu)
        self.openedFrame = False
        self.wasDown = Input.MouseButtonPressed(0)
        if self.current:
            self.Draw(currentScene, self.current)

    # ---- Input ----

    def Select(self, menu, index):
        if index != menu.selected:
            menu.selected = index
            menu.pop = 1.0
            sound.Play("ui_move", 0.35)

    def Press(self, menu, item):
        if not item.enabled:
            sound.Play("deny", 0.4)
        elif item.run:
            sound.Play("ui_ok", 0.5)
            item.run()

    def Nudge(self, menu, item, direction):
        if item.enabled and item.Adjust(direction):
            menu.pop = 1.0
            sound.Play("ui_move", 0.5)

    def HandleInput(self, currentScene, menu):
        step = controls.Pressed(controls.DOWN) - controls.Pressed(controls.UP)
        if step:
            index = menu.selected
            for _ in menu.items:
                index = (index + step) % len(menu.items)
                if menu.items[index].enabled:
                    break
            self.Select(menu, index)

        item = menu.items[menu.selected]
        side = controls.Pressed(controls.RIGHT) - controls.Pressed(controls.LEFT)
        if side:
            self.Nudge(menu, item, side)
        elif controls.Pressed(controls.CONFIRM):
            self.Press(menu, item)
            return
        elif controls.Pressed(controls.BACK) and menu.onBack:
            sound.Play("ui_back", 0.5)
            menu.onBack()
            return

        # The mouse only takes over when it's used, so it can't fight the keyboard.
        mouse = RenderingSystem.instance.screenMousePosition
        point = (mouse[0] + VIEW_W / 2, mouse[1] + VIEW_H / 2)
        isDown = Input.MouseButtonPressed(0)
        clicked = isDown and not self.wasDown
        if self.lastMouse is None:
            self.lastMouse = point
        if point != self.lastMouse or clicked:
            self.lastMouse = point
            for index, rect in enumerate(self.Rects(menu)[1]):
                if rect.collidepoint(point) and menu.items[index].enabled:
                    self.Select(menu, index)
                    if clicked:
                        item = menu.items[index]
                        if isinstance(item, Slider):
                            # Click a bar to set it. Anywhere left of them mutes.
                            item.change(max(0, min(10, int((point[0] - rect.right + 52) // 4))) / 10)
                            sound.Play("ui_move", 0.5)
                        elif isinstance(item, Choice):
                            self.Nudge(menu, item, 1 if point[0] > rect.centerx else -1)
                        else:
                            self.Press(menu, item)

    # ---- Drawing ----

    def Draw(self, currentScene, menu):
        canvas = currentScene.menuCanvas
        canvas.fill((8, 8, 20, menu.dim))
        self.isDrawn = True
        if menu.draw:
            menu.draw(canvas, menu)
        box, rects = self.Rects(menu)
        if menu.panel:
            text.Panel(canvas, box, NIGHT, SLATE)
        if menu.title:
            text.Draw(canvas, menu.title, (box.centerx, box.y + 5), AMBER, align=0.5)
        for index, (item, rect) in enumerate(zip(menu.items, rects)):
            isSelected = index == menu.selected
            if isSelected:
                grow = round(menu.pop * 2)
                text.Panel(canvas, rect.inflate(grow * 2, 0), INDIGO, AMBER, shadow=False)
            elif not menu.panel:
                text.Panel(canvas, rect, NIGHT, NAVY, shadow=False)
            colour = SLATE if not item.enabled else CREAM if isSelected else MIST
            if isinstance(item, Slider):
                text.Draw(canvas, item.Label(), (rect.x + 7, rect.y + 2), colour)
                filled = round(item.get() * 10)
                for i in range(10):
                    height = 3 + i * 0.6
                    canvas.fill(AMBER if i < filled else SLATE, (rect.right - 48 + i * 4, rect.bottom - 4 - height, 3, height))
            elif isinstance(item, Choice):
                text.Draw(canvas, item.Label(), (rect.centerx, rect.y + 2), colour, align=0.5)
                push = round(menu.pop) if isSelected else 0
                text.Draw(canvas, "<", (rect.x + 5 - push, rect.y + 2), colour)
                text.Draw(canvas, ">", (rect.right - 10 + push, rect.y + 2), colour)
            else:
                text.Draw(canvas, item.Label(), (rect.centerx, rect.y + 2), colour, align=0.5)
        note = menu.items[menu.selected].note
        if note:
            note = note() if callable(note) else note
            text.Draw(canvas, note, (box.centerx, box.bottom + 5), MIST, outline=INK, align=0.5)
