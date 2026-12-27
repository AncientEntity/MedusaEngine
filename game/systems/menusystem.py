"""Menus, worked with the arrow keys, ENTER and ESC, or the mouse. Never with letters, as those are for typing."""
import pygame

from engine.ecs import EntitySystem
from game.components.panel import Panel
from game.core.gfx import *
from game.core.keys import Keys
from game.core.sound import Play

ITEM_HEIGHT = 20


class MenuItem:
    def __init__(self, label, action=None, slider=None, choice=None):
        self.label = label
        self.action = action
        self.slider = slider        # (get, set), 0 to 10
        self.choice = choice        # (get, set, options)

    def Change(self, step):
        if self.slider:
            get, set = self.slider
            set(max(0, min(10, get() + step)))
        elif self.choice:
            get, set, options = self.choice
            set(options[(options.index(get()) + step) % len(options)])

    def Value(self):
        return (self.slider or self.choice)[0]() if self.slider or self.choice else None


class Menu:
    def __init__(self, items, title=None, x=W // 2, y=130, width=150, dim=True, onBack=None, body=None, bodyHeight=0):
        self.items = items
        self.title = title
        self.x, self.y, self.width = x, y, width    # x is the centre, y the top of the first item
        self.dim = dim              # Also draws a sheet of paper behind the menu
        self.onBack = onBack
        self.body = body            # draw(surface, top), between the title and the items
        self.bodyHeight = bodyHeight
        self.index = 0

    def ItemRect(self, i):
        return pygame.Rect(self.x - self.width // 2, self.y + i * ITEM_HEIGHT, self.width, ITEM_HEIGHT - 3)


class MenuSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.menus = []         # Only the last one is active
        self.panel = None
        self.scene = None
        self._lastMouse = None
        self.age = 0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.panel = Panel((W, H), self.Draw, self.Key, drawOrder=900)
        currentScene.CreateEntity("Menu", [0, 0], [self.panel])

    def Open(self, menu):
        self.menus.append(menu)
        self._Changed()

    def Close(self):
        self.menus.pop()
        self._Changed()

    def CloseAll(self):
        self.menus.clear()
        self._Changed()

    def _Changed(self):
        self.age += 1
        self._lastMouse = pygame.mouse.get_pos()    # A resting mouse doesn't pick an item, only a moving one
        self.scene.paused = any(menu.dim for menu in self.menus)

    def Update(self, currentScene):
        self.panel.enabled = bool(self.menus)
        if currentScene.fade.Busy():
            Keys.Clear()
            return
        if not self.menus:
            if currentScene.canPause and (pygame.K_ESCAPE in Keys.down or Keys.focusLost):
                Play("click")
                currentScene.OpenPause()
                Keys.Clear()
            return

        menu = self.menus[-1]
        mouse = pygame.mouse.get_pos()
        hovered = next((i for i in range(len(menu.items)) if menu.ItemRect(i).collidepoint(mouse)), None)
        if mouse != self._lastMouse and hovered is not None and hovered != menu.index:
            menu.index = hovered
            Play("hover")
        self._lastMouse = mouse

        keys, clicked = Keys.down, Keys.clicked
        Keys.Clear()    # Nothing behind a menu may react
        for key in keys:
            if key in (pygame.K_UP, pygame.K_DOWN):
                menu.index = (menu.index + (1 if key == pygame.K_DOWN else -1)) % len(menu.items)
                Play("hover")
            elif key in (pygame.K_LEFT, pygame.K_RIGHT):
                self._Change(menu.items[menu.index], 1 if key == pygame.K_RIGHT else -1)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._Activate(menu.items[menu.index])
                return
            elif key == pygame.K_ESCAPE and menu.onBack:
                Play("click")
                menu.onBack()
                return
        if clicked and hovered is not None:
            item, rect = menu.items[hovered], menu.ItemRect(hovered)
            if item.slider:
                item.slider[1](max(0, min(10, round((mouse[0] - self._SliderX(rect)) / 7 + 0.5))))
                Play("click")
            elif item.choice:
                self._Change(item, 1)
            else:
                self._Activate(item)

    def _Change(self, item, step):
        if item.Value() is not None:
            item.Change(step)
            Play("click")

    def _Activate(self, item):
        if item.action:
            Play("click")
            item.action()
        else:
            self._Change(item, 1)

    # -------- Drawing

    def _SliderX(self, rect):
        return rect.right - 80

    def Key(self):
        if not self.menus:
            return None
        menu = self.menus[-1]
        return self.age, menu.index, tuple(item.Value() for item in menu.items), menu.title

    def Draw(self, surface):
        if not self.menus:
            return
        menu = self.menus[-1]
        if menu.dim:
            surface.fill((*INK, 190))
            top = menu.y - menu.bodyHeight - (34 if menu.title else 10)
            height = menu.y + len(menu.items) * ITEM_HEIGHT + 10 - top
            width = max(menu.width + 28, 300 if menu.body else 0)
            Paper(surface, (menu.x - width // 2, top, width, height))
            pygame.draw.rect(surface, PAPER_DARK, (menu.x - width // 2 + 4, top + 4, width - 8, height - 8), 1)
            if menu.title:
                Text(surface, menu.title, menu.x, top + 13, RED_DARK, "big", 0.5)
            if menu.body:
                menu.body(surface, top + 32)
        for i, item in enumerate(menu.items):
            rect = menu.ItemRect(i)
            active = i == menu.index
            fill = RED if active else (PAPER_DARK if menu.dim else PAPER)
            pygame.draw.rect(surface, INK, rect.inflate(2, 2))
            pygame.draw.rect(surface, fill, rect)
            pygame.draw.line(surface, RED_DARK if active else FADED, (rect.x, rect.bottom - 1), (rect.right - 1, rect.bottom - 1))
            color = WHITE if active else PAPER_INK
            if item.Value() is None:
                Text(surface, item.label, rect.centerx, rect.y + 5, color, align=0.5)
                if active:
                    Text(surface, ">", rect.x + 6, rect.y + 5, GOLD)
                    Text(surface, "<", rect.right - 6, rect.y + 5, GOLD, align=1)
                continue
            Text(surface, item.label, rect.x + 7, rect.y + 5, color)
            if item.slider:
                for step in range(10):
                    on = step < item.Value()
                    pygame.draw.rect(surface, (GOLD if active else RED_DARK) if on else (RED_DARK if active else (178, 150, 116)),
                                     (self._SliderX(rect) + step * 7, rect.y + 4, 5, 9))
            else:
                value = item.Value()
                value = {True: "On", False: "Off"}.get(value, value) if isinstance(value, bool) else value
                Text(surface, f"< {value} >", rect.right - 7, rect.y + 5, GOLD if active else RED_DARK, align=1)
