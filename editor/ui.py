# Helpers for creating the editor's UI elements. Everything is positioned in pixels from an anchor of its parent.
import pygame

from editor import theme
from editor.components.clickcomponent import ClickComponent
from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import ALIGN_CENTER, ALIGN_CENTERLEFT, ALIGN_TOPLEFT
from engine.datatypes.sprites import Sprite
from engine.ecs import Scene

MAX_ROWS = 60 # Per list. Enough to fill a 1440 pixels high window.
REMOVE_WIDTH = 20


def _ColorSprite(color):
    surface = pygame.Surface((1, 1))
    surface.fill(color)
    return Sprite(surface)

def _Text(text, size, color, align):
    textRenderer = TextRenderer(text, size, theme.FONT)
    textRenderer.SetRectMargin(None) # Keep the text size, instead of scaling it to the rect.
    textRenderer.SetColor(color)
    textRenderer.SetAlign(align)
    return textRenderer

# Shortens the text if it is too wide. If keepEnd is True the start of the text is removed, instead of the end.
def SetFittedText(textRenderer, text, width, keepEnd=False):
    if getattr(textRenderer, "_fullText", None) == (text, width, keepEnd):
        return
    textRenderer._fullText = (text, width, keepEnd)
    font = textRenderer._pygameFont
    shown = text = " ".join(text.split("\n"))
    while text and font.size(shown)[0] > width:
        text = text[1:] if keepEnd else text[:-1]
        shown = "..." + text if keepEnd else text + "..."
    textRenderer.SetText(shown)

def CreatePanel(scene : Scene, name, color, anchor, bounds, parent=None, offset=(0, 0), drawOrder=0):
    rect = RectTransformComponent(anchor, offset, bounds, parent)
    scene.CreateEntity(name, [0, 0], [rect, SpriteRenderer(_ColorSprite(color), drawOrder, True)])
    return rect

def CreateLabel(scene : Scene, text, parent, offset, bounds, anchor=ALIGN_TOPLEFT, size=13, color=theme.COLOR_TEXT,
                align=ALIGN_CENTERLEFT):
    textRenderer = _Text(text, size, color, align)
    scene.CreateEntity("Label", [0, 0], [RectTransformComponent(anchor, offset, bounds, parent), textRenderer])
    return textRenderer


class Button:
    def __init__(self, scene : Scene, text, parent, offset, bounds, onClick, anchor=ALIGN_TOPLEFT,
                 color=theme.COLOR_BUTTON, align=ALIGN_CENTER, drawOrder=60):
        self.color = color
        self.sprite = SpriteRenderer(_ColorSprite(color), drawOrder, True)
        self.text = _Text(text, 13, theme.COLOR_TEXT, align)
        self.click = ClickComponent(onClick)

        button = ButtonComponent(self.sprite, self.text)
        button._anchor = anchor
        button.SetAnchorOffset(offset)
        button.SetBounds(bounds)
        button.SetParent(parent)
        scene.CreateEntity("Button", [0, 0], [button, self.sprite, self.text, self.click])
        self.button = button

    def SetVisible(self, visible):
        self.sprite.enabled = self.text.enabled = self.click.enabled = visible

    def SetClickable(self, clickable):
        self.click.enabled = clickable
        self.button.hoveringTint = (25, 25, 25) if clickable else None
        self.button.clickingTint = (80, 80, 80) if clickable else None

    def SetColor(self, color):
        if color == self.color:
            return
        self.color = color
        self.sprite.sprite._unmodifiedSprite.fill(color)
        self.sprite.sprite.RefreshSprite()


# What a RowList shows in one of its rows. value is shown in a second column, and onRemove adds an x button.
class Row:
    def __init__(self, text, value=None, onClick=None, onRemove=None, color=theme.COLOR_TEXT,
                 valueColor=theme.COLOR_TEXT, background=theme.COLOR_ROW, isTyping=False):
        self.text = text
        self.value = value
        self.onClick = onClick
        self.onRemove = onRemove
        self.color = color
        self.valueColor = valueColor
        self.background = background
        self.isTyping = isTyping


# A scrollable list. There is a fixed amount of UI elements, which show whichever rows are scrolled into view.
class RowList:
    def __init__(self, scene : Scene, parent, top, width, valueX=None):
        self.scroll = 0
        self.rows = []
        self.visibleCount = 0
        self.width = width - 16
        self.valueX = valueX or self.width
        self.buttons, self.values, self.removes = [], [], []
        for i in range(MAX_ROWS):
            y = top + i * theme.ROW_HEIGHT
            self.buttons.append(Button(scene, "", parent, (8, y), (self.width, theme.ROW_HEIGHT - 1),
                                       lambda index=i: self._Click(index, "onClick"), color=theme.COLOR_ROW,
                                       align=ALIGN_CENTERLEFT, drawOrder=10))
            self.values.append(CreateLabel(scene, "", parent, (8 + self.valueX, y), (max(2, self.width - self.valueX), theme.ROW_HEIGHT - 1)))
            self.removes.append(Button(scene, "x", parent, (8 + self.width - REMOVE_WIDTH, y), (REMOVE_WIDTH, theme.ROW_HEIGHT - 1),
                                       lambda index=i: self._Click(index, "onRemove"), color=theme.COLOR_ROW, drawOrder=11))

    def _Click(self, index, name):
        # The x button is on top of the row's button, so ignore the row when it gets clicked.
        if name == "onClick" and self.removes[index].click.enabled and self.removes[index].button.cursorState:
            return
        index += self.scroll
        if index < len(self.rows) and getattr(self.rows[index], name):
            getattr(self.rows[index], name)()

    def Scroll(self, amount):
        self.scroll -= amount * 3

    def Show(self, rows, availableHeight):
        self.rows = rows
        self.visibleCount = max(0, min(MAX_ROWS, int(availableHeight // theme.ROW_HEIGHT)))
        self.scroll = max(0, min(self.scroll, len(rows) - self.visibleCount))

        for i in range(MAX_ROWS):
            index = i + self.scroll
            row = rows[index] if i < self.visibleCount and index < len(rows) else None
            button, value, remove = self.buttons[i], self.values[i], self.removes[i]
            button.SetVisible(row is not None)
            value.enabled = row is not None and row.value is not None
            remove.SetVisible(row is not None and row.onRemove is not None)
            if not row:
                continue

            button.SetClickable(row.onClick is not None)
            button.SetColor(row.background)
            button.text.SetColor(row.color)
            rightEdge = self.width - (REMOVE_WIDTH if row.onRemove else 4)
            SetFittedText(button.text, "  " + row.text, (self.valueX if row.value is not None else rightEdge) - 6)
            if row.value is not None:
                value.SetColor(row.valueColor)
                SetFittedText(value, row.value, rightEdge - self.valueX, keepEnd=row.isTyping)
            if row.onRemove:
                remove.SetColor(row.background)
