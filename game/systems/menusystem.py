import math

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.components.canvas import CanvasRenderer
from game.components.menucomponent import MenuComponent, MenuItem
from game.core import art, pixelfont
from game.core.session import session
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import Play
from game.systems.stage import HEIGHT, WIDTH


def AnyKey(*keys):
    return any(Input.KeyDown(key) for key in keys)


class MenuSystem(EntitySystem):
    """Runs whichever MenuComponent was opened last."""
    def __init__(self):
        super().__init__([MenuComponent])
        self.removeOnHeadless = True
        self.menu = None
        self.entity = None
        self.lastMouse = None
        self.mouseWasDown = True
        self.clicked = False
        self.dragging = None

    def OnEnable(self, currentScene):
        currentScene.CreateEntity("Menu Canvas", [0, 0], [CanvasRenderer(self.Draw, 1500)])

    def Open(self, currentScene, menu):
        self.Close(currentScene)
        self.menu = menu
        self.entity = currentScene.CreateEntity("Menu", [0, 0], [menu])
        self.mouseWasDown = True

    def Close(self, currentScene):
        if self.entity:
            currentScene.DeleteEntity(self.entity)
        self.menu = self.entity = self.dragging = None

    def Rect(self, index):
        menu = self.menu
        return pygame.Rect(menu.x - menu.width // 2, menu.y + index * menu.spacing, menu.width, menu.spacing)

    def Slider(self, index):
        rect = self.Rect(index)
        return pygame.Rect(rect.right - 78, rect.y + rect.h // 2 - 3, 66, 6)

    def Update(self, currentScene):
        mouse = pygame.mouse.get_pos()
        mouse = (mouse[0] * WIDTH // self.game.display.get_width(), mouse[1] * HEIGHT // self.game.display.get_height())
        down = Input.MouseButtonPressed(0)
        self.clicked = down and not self.mouseWasDown
        self.mouseWasDown = down
        moved = self.lastMouse is not None and mouse != self.lastMouse
        self.lastMouse = mouse
        menu = self.menu
        if not menu:
            return
        menu.age += self.game.deltaTime
        if currentScene.GetSystemByClass(CurtainSystem).closing:
            return

        if self.dragging is not None:
            if down:
                self.SetSlider(self.dragging, mouse[0])
                return
            self.dragging = None

        hovered = next((i for i, item in enumerate(menu.items) if item.enabled and self.Rect(i).collidepoint(mouse)), None)
        if hovered is not None and (moved or self.clicked) and hovered != menu.selected:
            menu.selected = hovered
            Play("uimove")
        if self.clicked and hovered is not None:
            item = menu.items[hovered]
            if item.change and not isinstance(item.value(), bool):
                if self.Slider(hovered).inflate(12, 10).collidepoint(mouse):
                    self.dragging = hovered
                    self.SetSlider(hovered, mouse[0])
            else:
                self.Pick(item)
            return

        step = AnyKey(pygame.K_DOWN, pygame.K_s) - AnyKey(pygame.K_UP, pygame.K_w)
        if step:
            for _ in menu.items:
                menu.selected = (menu.selected + step) % len(menu.items)
                if menu.items[menu.selected].enabled:
                    break
            Play("uimove")
        item = menu.items[menu.selected]
        turn = AnyKey(pygame.K_RIGHT, pygame.K_d) - AnyKey(pygame.K_LEFT, pygame.K_a)
        if turn and item.change:
            value = item.value()
            item.change(not value if isinstance(value, bool) else max(0, min(10, value + turn)))
            Play("uimove")
        elif AnyKey(pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER) and item.enabled:
            self.Pick(item)
        elif AnyKey(pygame.K_ESCAPE, pygame.K_BACKSPACE) and menu.onBack:
            Play("uipick")
            menu.onBack()

    def SetSlider(self, index, x):
        slider = self.Slider(index)
        value = max(0, min(10, round((x - slider.x) / slider.w * 10)))
        item = self.menu.items[index]
        if value != item.value():
            item.change(value)
            Play("uimove")

    def Pick(self, item):
        if item.change:
            value = item.value()
            if isinstance(value, bool):
                item.change(not value)
                Play("uipick")
        elif item.action:
            Play("uipick")
            item.action()

    def Draw(self, target, stage):
        menu = self.menu
        if not menu:
            return
        height = len(menu.items) * menu.spacing
        left = menu.x - menu.width // 2
        noted = any(item.note for item in menu.items)
        if menu.panel:
            top = menu.y - (28 if menu.title else 8)
            art.Panel(target, (left - 10, top, menu.width + 20, menu.y + height - top + (24 if noted else 8)))
        if menu.title:
            pixelfont.Draw(target, menu.title, menu.x, menu.y - 21, art.LAMP, 1, "center", art.INK)
            pygame.draw.line(target, art.UMBER, (left, menu.y - 8), (left + menu.width, menu.y - 8))
        for index, item in enumerate(menu.items):
            rect = self.Rect(index)
            chosen = index == menu.selected and item.enabled
            colour = art.LAMP if chosen else art.BONE if item.enabled else (92, 78, 100)
            if chosen:
                pygame.draw.rect(target, art.DUSK, rect.inflate(0, -2))
                bob = round(math.sin(menu.age * 7) * 1.2)
                pixelfont.Draw(target, ">", rect.x + 4 + bob, rect.centery - 4, art.LAMP)
            pixelfont.Draw(target, item.label, rect.x + 14, rect.centery - 5, colour, 1, "left", art.INK)
            if item.value:
                value = item.value()
                if isinstance(value, bool):
                    box = pygame.Rect(rect.right - 20, rect.centery - 5, 9, 9)
                    pygame.draw.rect(target, art.INK, box)
                    pygame.draw.rect(target, colour, box, 1)
                    if value:
                        pygame.draw.rect(target, art.LAMP, box.inflate(-4, -4))
                elif isinstance(value, int):
                    slider = self.Slider(index)
                    pygame.draw.rect(target, art.INK, slider)
                    pygame.draw.rect(target, colour, (slider.x, slider.y, slider.w * value // 10, slider.h))
                    pygame.draw.rect(target, art.MAUVE, slider, 1)
                    pygame.draw.rect(target, art.BONE, (slider.x + slider.w * value // 10 - 1, slider.y - 2, 3, 10))
                else:
                    pixelfont.Draw(target, value, rect.right - 8, rect.centery - 5, colour, 1, "right", art.INK)
        if noted and menu.panel:
            note = menu.items[menu.selected].note
            pixelfont.Draw(target, note, menu.x, menu.y + height + 7, art.MAUVE, 1, "center")


def SettingsItems(system, back):
    """Shared by the main menu and the pause menu"""
    settings = session.settings
    def Setter(name):
        def Change(value):
            settings[name] = value
            session.Save()
        return Change
    def Fullscreen(value):
        pygame.display.toggle_fullscreen()
    return [
        MenuItem("Music", value=lambda: settings["music"], change=Setter("music")),
        MenuItem("Sound", value=lambda: settings["sound"], change=Setter("sound")),
        MenuItem("Full screen", value=lambda: bool(pygame.display.is_fullscreen()), change=Fullscreen),
        MenuItem("Screen shake", value=lambda: settings["shake"], change=Setter("shake")),
        MenuItem("Frights", value=lambda: settings["frights"], change=Setter("frights"), note="The face when you are caught"),
        MenuItem("Gentle shift", value=lambda: settings["gentle"], change=Setter("gentle"), note="No sons lost, endless tea"),
        MenuItem("Open every room", value=lambda: settings["allRooms"], change=Setter("allRooms"), note="In the job list"),
        MenuItem("Back", back),
    ]
