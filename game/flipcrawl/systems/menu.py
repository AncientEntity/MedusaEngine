"""Menus, driven by keyboard or mouse. Each menu is painted onto one surface, and only when it changes."""
import math

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Component, EntitySystem, Scene
from engine.input import Input
from game.flipcrawl import difficulty, pixelfont
from game.flipcrawl.audio import Sfx
from game.flipcrawl.savedata import save
from game.flipcrawl.settings import *
from game.flipcrawl.systems.camera import MousePosition

ROW = 15


class Item:
    """onSelect() runs on Enter or click. onAdjust(-1 or 1) runs on left and right. label may be a function."""
    def __init__(self, label, onSelect=None, onAdjust=None, enabled=True):
        self.label = label
        self.onSelect = onSelect
        self.onAdjust = onAdjust
        self.enabled = enabled

    def Text(self):
        return self.label() if callable(self.label) else self.label


class MenuComponent(Component):
    """paint(surface, menu) can draw extra things. onBack runs on Escape."""
    def __init__(self, title, items, width=170, top=0, onBack=None, paint=None, x=0, y=0, titleColor=Pal.GOLD, frame=True):
        super().__init__()
        self.title = title
        self.items = items
        self.width = width
        self.top = top                      # Space between title and items, for paint to use
        self.onBack = onBack
        self.paint = paint
        self.x, self.y = x, y               # From the centre of the view
        self.titleColor = titleColor
        self.frame = frame
        self.index = next((i for i, item in enumerate(items) if item.enabled), 0)
        self.age = 0.0
        self.key = None
        self.head = 26 if title else 8
        self.height = self.head + top + len(items) * ROW + 9


def SettingsItems(onDifficulty=None):
    """onDifficulty() runs after the difficulty changes."""
    def Volume(key):
        def Adjust(step):
            save[key] = max(0, min(10, save[key] + step))
            save.Save()
        return Adjust

    def ToggleShake(step=0):
        save["shake"] = not save["shake"]
        save.Save()

    def AdjustDifficulty(step):
        difficulty.Step(step)
        if onDifficulty:
            onDifficulty()

    def Bar(name, key):
        return lambda: f"{name}  < {pixelfont.FULL * save[key]}{pixelfont.EMPTY * (10 - save[key])} >"
    return [Item(lambda: f"Difficulty  < {difficulty.Current().name} >", onAdjust=AdjustDifficulty),
            Item(Bar("Music", "music"), onAdjust=Volume("music")),
            Item(Bar("Sound", "sfx"), onAdjust=Volume("sfx")),
            Item(lambda: f"Screen shake  < {'on' if save['shake'] else 'off'} >", ToggleShake, ToggleShake)]


class MenuSystem(EntitySystem):
    def __init__(self):
        super().__init__([MenuComponent])
        self.stack = []
        self._lastMouse = None
        self._veil = None
        self.veiled = True
        self._mouseWasDown = True
        self._scene = None

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        # Darkens the game behind a menu
        veil = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        veil.fill(Pal.BLACK + (150,))
        self._veil = SpriteRenderer(veil, ORDER_OVERLAY, screenSpace=True)
        self._veil.enabled = False
        currentScene.CreateEntity("Veil", [0, 0], [self._veil])

    def Open(self, menu):
        """Shows a menu on top of any other."""
        renderer = SpriteRenderer(None, ORDER_MENU + len(self.stack), screenSpace=True)
        if self.stack:
            self._Renderer(self.stack[-1]).enabled = False
        self._scene.CreateEntity("Menu", [menu.x, menu.y], [renderer, menu])
        self.stack.append(menu)
        self._mouseWasDown = True

    def Back(self):
        menu = self.stack.pop()
        self._scene.DeleteEntity(menu.parentEntity)
        if self.stack:
            self._Renderer(self.stack[-1]).enabled = True
            self.stack[-1].key = None

    def CloseAll(self):
        while self.stack:
            self.Back()

    @staticmethod
    def _Renderer(menu):
        return menu.parentEntity.GetComponent(SpriteRenderer)

    def Update(self, currentScene : Scene):
        self._veil.enabled = self.veiled and bool(self.stack)
        if not self.stack:
            return
        menu = self.stack[-1]
        menu.age += min(0.05, self.game.deltaTime)
        busy = getattr(currentScene, "transition", None) and currentScene.transition.busy
        if not busy and menu.age > 0.12:
            self._HandleInput(menu)
        if self.stack:
            self._Draw(self.stack[-1])

    def _HandleInput(self, menu):
        def Down(*keys):
            return any(Input.KeyDown(key) for key in keys)

        if Down(pygame.K_ESCAPE) and menu.onBack:
            Sfx("back")
            menu.onBack()
            return
        step = Down(pygame.K_DOWN, pygame.K_s) - Down(pygame.K_UP, pygame.K_w)
        if step:
            count = len(menu.items)
            for _ in range(count):
                menu.index = (menu.index + step) % count
                if menu.items[menu.index].enabled:
                    break
            Sfx("move")

        mouse = MousePosition()
        row, across = self._RowAt(menu, mouse)
        if mouse != self._lastMouse and self._lastMouse is not None and row is not None and menu.items[row].enabled \
                and row != menu.index:
            menu.index = row
            Sfx("move")
        self._lastMouse = mouse
        down = Input.MouseButtonPressed(0)
        clicked = down and not self._mouseWasDown and row is not None and menu.items[row].enabled
        self._mouseWasDown = down
        if clicked:
            menu.index = row

        item = menu.items[menu.index]
        adjust = Down(pygame.K_RIGHT, pygame.K_d) - Down(pygame.K_LEFT, pygame.K_a)
        if clicked and item.onAdjust:
            adjust = 1 if across > 0.5 else -1
        if adjust and item.onAdjust:
            item.onAdjust(adjust)
            menu.key = None
            Sfx("move")
        elif item.onSelect and ((clicked and not item.onAdjust) or
                                Down(pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)):
            Sfx("select")
            item.onSelect()
            menu.key = None

    @staticmethod
    def _RowAt(menu, mouse):
        left = VIEW_W / 2 + menu.x - menu.width / 2
        top = VIEW_H / 2 + menu.y - menu.height / 2 + menu.head + menu.top
        across = (mouse[0] - left) / menu.width
        row = int((mouse[1] - top) // ROW)
        if 0 <= across <= 1 and 0 <= row < len(menu.items):
            return row, across
        return None, across

    def _Draw(self, menu):
        pulse = int(menu.age * 4) % 2
        key = (menu.index, pulse, tuple(item.Text() for item in menu.items))
        if key == menu.key:
            return
        menu.key = key
        surface = pygame.Surface((menu.width, menu.height), pygame.SRCALPHA)
        if menu.frame:
            surface.fill(Pal.BLACK)
            surface.fill(Pal.GOLD, (1, 1, menu.width - 2, menu.height - 2))
            surface.fill(Pal.BROWN, (2, 2, menu.width - 4, menu.height - 4))
            surface.fill(Pal.INK, (3, 3, menu.width - 6, menu.height - 6))
        if menu.title:
            scale = 2 if pixelfont.Width(menu.title, 2) < menu.width - 12 else 1
            pixelfont.Write(surface, menu.title, menu.width // 2 + 1, 7 if scale == 2 else 10, menu.titleColor, 0.5, scale)
        if menu.paint:
            menu.paint(surface, menu)
        for i, item in enumerate(menu.items):
            y = menu.head + menu.top + i * ROW
            chosen = i == menu.index
            if chosen:
                surface.fill(Pal.WINE, (6, y, menu.width - 12, ROW - 2))
                surface.fill(Pal.RED, (6, y, 2, ROW - 2))
                surface.fill(Pal.RED, (menu.width - 8, y, 2, ROW - 2))
            color = Pal.WHITE if chosen else Pal.FOG if item.enabled else Pal.SLATE
            pixelfont.Write(surface, item.Text(), menu.width // 2 + 1, y + 3, color, 0.5)
            if chosen and item.onSelect:
                pixelfont.Write(surface, ">", 11 + pulse, y + 3, Pal.GOLD)
        self._Renderer(menu).SetSprite(surface)


class TransitionSystem(EntitySystem):
    """A closing and opening circle between scenes."""
    def __init__(self):
        super().__init__()
        self._surface = None
        self._renderer = None
        self._progress = 0.0        # 0 shut, 1 open
        self._then = None

    @property
    def busy(self):
        return self._then is not None

    def OnEnable(self, currentScene : Scene):
        self._surface = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        from game.flipcrawl.systems.fx import Canvas
        canvas = Canvas((VIEW_W, VIEW_H))
        self._surface = canvas.surface
        self._surface.fill(Pal.BLACK)
        self._renderer = SpriteRenderer(canvas, ORDER_FADE, screenSpace=True)
        currentScene.CreateEntity("Transition", [0, 0], [self._renderer])

    def Leave(self, then):
        if not self.busy:
            self._then = then

    def Update(self, currentScene : Scene):
        dt = min(0.04, self.game.deltaTime)
        before = self._progress
        self._progress = max(0, before - dt / 0.35) if self._then else min(1, before + dt / 0.45)
        if self._then and self._progress == 0 and before == 0:
            then, self._then = self._then, None
            self._progress = -99           # Stay shut until the next scene
            then()
            return
        self._renderer.enabled = self._progress < 1
        if self._renderer.enabled:
            radius = int(262 * math.sin(max(0, self._progress) * math.pi / 2))
            self._surface.fill(Pal.BLACK)
            if radius > 0:
                pygame.draw.circle(self._surface, (0, 0, 0, 0), (VIEW_W // 2, VIEW_H // 2), radius)
