"""Text, panels and buttons."""
import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import ALIGN_CENTER
from engine.datatypes.font import Font
from engine.datatypes.sprites import Sprite
from game.keeptime.components.clickcomponent import ClickComponent
from game.keeptime.constants import FONT, FromTopLeft, INK, ORDER_UI, PAPER, PAPER_DARK

_fonts = {}


def GetFont(size, bold=False, italic=False):
    if (size, bold, italic) not in _fonts:
        _fonts[(size, bold, italic)] = Font(FONT).GetPygameFont(size, bold, italic)
    return _fonts[(size, bold, italic)]


def CreateLabel(scene, text, x, y, size=18, color=INK, align=ALIGN_CENTER, order=ORDER_UI + 10, bold=False, italic=False):
    """Returns the TextRenderer. x and y are from the top left of the screen."""
    label = TextRenderer(text, size, FONT)
    if bold or italic:
        label.SetFont(None, bold, italic)
    label.SetColor(color)
    label.SetAlign(align)
    label.drawOrder = order
    scene.CreateEntity("Label", FromTopLeft(x, y), [label])
    return label


def DrawPanel(width, height, fill=PAPER, border=INK, radius=8, alpha=255):
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.rect(surface, border + (alpha,), (0, 0, width, height), border_radius=radius)
    pygame.draw.rect(surface, fill + (alpha,), (3, 3, width - 6, height - 6), border_radius=max(0, radius - 3))
    return surface


def CreatePicture(scene, surface, x, y, order=ORDER_UI, name="Picture", screenSpace=True):
    """Returns the SpriteRenderer. The surface is used as it is, so it can be drawn on later."""
    renderer = SpriteRenderer(None, order, screenSpace)
    renderer.sprite = surface
    scene.CreateEntity(name, FromTopLeft(x, y), [renderer])
    return renderer


def CreateButton(scene, x, y, surface, onClick, layer=0, order=ORDER_UI, text=None, size=20, color=INK, bold=True,
                 quiet=False):
    """Returns the entity."""
    renderer = SpriteRenderer(Sprite(surface), order, True)
    components = [renderer]
    label = None
    if text is not None:
        label = TextRenderer(text, size, FONT)
        label.SetFont(None, bold)
        label.SetColor(color)
        label.SetRectMargin(None)
        label.drawOrder = order + 10
        components.append(label)
    button = ButtonComponent(renderer, label)
    button._anchorOffset = tuple(FromTopLeft(x, y))
    button.hoveringTint = (22, 18, 10)
    button.clickingTint = (50, 40, 24)
    return scene.CreateEntity("Button", FromTopLeft(x, y), [button] + components + [ClickComponent(onClick, layer, quiet)])


def CreateTextButton(scene, x, y, text, onClick, width=220, height=46, layer=0, order=ORDER_UI, size=20, fill=PAPER_DARK,
                     color=INK):
    return CreateButton(scene, x, y, DrawPanel(width, height, fill), onClick, layer, order, text, size, color)
