from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.tilldeath.assets import BONE, INK, MAUVE, STRAW, Panel
from game.tilldeath.entities import CreateSprite, SafeDelete
from game.tilldeath.components.menuitemcomponent import MenuItemComponent
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.sound import audio

import pygame

ITEM_HEIGHT = 16


class MenuPage:
    """A panel with a title, optional pictures or text, and items. Items are MenuItemComponents."""
    def __init__(self, title, items, x=0, y=0, width=190, body=None, bodyHeight=0, onBack=None, titleColor=STRAW, art=(), panel=True, guard=0.0):
        self.title, self.items = title, items
        self.x, self.y, self.width = x, y, width
        self.body, self.bodyHeight = body, bodyHeight     # A surface drawn under the title, and room to leave for it.
        self.onBack = onBack
        self.titleColor = titleColor
        self.art = art                                    # (surface, x, y) from the panel's centre.
        self.panel = panel
        self.guard = guard                                # Seconds before it accepts a press, for panels that appear mid-action.


class MenuSystem(EntitySystem):
    """Opens one page at a time. Works with the arrow keys and Enter, or the mouse."""
    def __init__(self, drawOrder=200):
        super().__init__([MenuItemComponent])
        self.removeOnHeadless = True
        self.drawOrder = drawOrder
        self.page = None
        self.index = 0
        self.age = 0.0
        self.locked = False           # Set while a transition is running.
        self._entities = []
        self._scene = None
        self._itemTop = 0
        self._lastMouse = None
        self._mouseWasDown = True

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene

    @property
    def isOpen(self):
        return self.page is not None

    def Open(self, page, index=0):
        self.Close()
        self.page = page
        self.index = index
        self.age = 0.0
        self._mouseWasDown = True     # A click that opened this page must not also press something on it.
        titleHeight = 24 if page.title else 6
        height = titleHeight + page.bodyHeight + len(page.items) * ITEM_HEIGHT + 8
        if page.panel:
            self._Add("Panel", page.x, page.y, Panel(page.width, height), 0)
        top = page.y - height / 2
        if page.title:
            title = RenderText(page.title, page.titleColor, 2)
            if title.get_width() > page.width - 12:
                title = RenderText(page.title, page.titleColor)
            self._Add("Title", page.x, top + 14, title, 1)
        if page.body:
            self._Add("Body", page.x, top + titleHeight + page.bodyHeight / 2, page.body, 1)
        for surface, x, y in page.art:
            self._Add("Picture", page.x + x, page.y + y, surface, 1)
        self._itemTop = top + titleHeight + page.bodyHeight + ITEM_HEIGHT / 2 + 1
        for i, item in enumerate(page.items):
            item.selected = i == index
            self._entities.append(self._scene.CreateEntity(
                "Menu Item", [page.x, self._itemTop + i * ITEM_HEIGHT], [item, SpriteRenderer(None, self.drawOrder + 2, True)]))
        self._Refresh()

    def _Add(self, name, x, y, surface, order):
        self._entities.append(CreateSprite(self._scene, name, surface, (round(x), round(y)), self.drawOrder + order, True)[0])

    def Close(self):
        for entity in self._entities:
            SafeDelete(self._scene, entity)
        self._entities = []
        self.page = None

    def _Refresh(self):
        for i, item in enumerate(self.page.items):
            enabled = item.isEnabled()
            color = INK if item.selected else BONE if enabled else MAUVE
            text = RenderText(item.label(), color, outline=None if item.selected else INK)
            surface = _ItemSurface(text, item.width, item.selected, enabled)
            item.parentEntity.GetComponent(SpriteRenderer).sprite = surface

    def Update(self, currentScene : Scene):
        if self.page is None or self.locked:
            return
        self.age += self.game.deltaTime
        page = self.page
        items = page.items
        old = self.index
        if items:
            if Input.KeyDown(pygame.K_DOWN) or Input.KeyDown(pygame.K_s):
                self.index = (self.index + 1) % len(items)
            if Input.KeyDown(pygame.K_UP) or Input.KeyDown(pygame.K_w):
                self.index = (self.index - 1) % len(items)

            mouse = RenderingSystem.instance.screenMousePosition
            hovered = None
            for i, item in enumerate(items):
                x, y = item.parentEntity.position
                if abs(mouse[0] - x) <= item.width / 2 and abs(mouse[1] - y) < ITEM_HEIGHT / 2:
                    hovered = i
            if self._lastMouse is not None and mouse != self._lastMouse and hovered is not None:
                self.index = hovered
            self._lastMouse = mouse
            down = Input.MouseButtonPressed(0)
            clicked = down and not self._mouseWasDown and hovered is not None
            self._mouseWasDown = down
            if clicked:
                self.index = hovered
            if self.index != old:
                audio.Play("move")

            item = items[self.index]
            for i, other in enumerate(items):
                other.selected = i == self.index
            direction = ((Input.KeyDown(pygame.K_RIGHT) or Input.KeyDown(pygame.K_d))
                         - (Input.KeyDown(pygame.K_LEFT) or Input.KeyDown(pygame.K_a)))
            enter = Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_SPACE) or Input.KeyDown(pygame.K_x)
            if self.age < page.guard:
                enter = clicked = False
            if item.onAdjust and clicked:
                direction = 1 if mouse[0] >= item.parentEntity.position[0] else -1
            if item.onAdjust and direction:
                item.onAdjust(direction)
                audio.Play("swap")
            elif (enter or clicked) and item.onSelect:
                if item.isEnabled():
                    audio.Play("confirm")
                    item.onSelect()
                else:
                    audio.Play("deny")
        if self.page is page and page.onBack and Input.KeyDown(pygame.K_ESCAPE) and self.age > 0.05:
            audio.Play("back")
            page.onBack()
        if self.page is not None:
            self._Refresh()


_itemCache = {}


def _ItemSurface(text, width, selected, enabled):
    key = (text, width, selected, enabled)
    if key not in _itemCache:
        if len(_itemCache) > 300:
            _itemCache.clear()
        surface = pygame.Surface((width, ITEM_HEIGHT - 2), pygame.SRCALPHA)
        if selected:
            color = STRAW if enabled else MAUVE
            pygame.draw.rect(surface, INK, (0, 0, width, ITEM_HEIGHT - 2))
            pygame.draw.rect(surface, color, (1, 1, width - 2, ITEM_HEIGHT - 4))
            pygame.draw.line(surface, BONE, (1, 1), (width - 2, 1))
        surface.blit(text, ((width - text.get_width()) // 2, (ITEM_HEIGHT - 2 - text.get_height()) // 2 + 1))
        _itemCache[key] = surface.convert_alpha()
    return _itemCache[key]
