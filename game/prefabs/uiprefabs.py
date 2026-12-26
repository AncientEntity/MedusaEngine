from engine.components.rendering.textrenderer import TextRenderer
from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import ALIGN_CENTER
from engine.datatypes.sprites import Sprite
from engine.prefabs.ui.ButtonPrefab import CreateButtonPrefab
from game.assets import GetImage
from game.components.clickcomponent import ClickComponent
from game.constants import CREAM, INK, ORDER_HUD, ORDER_PAUSE
from game.datatypes.pixelfont import PixelFont


def CreateLabel(scene, text, position, size=8, color=CREAM, align=ALIGN_CENTER, order=ORDER_HUD, outline=INK, screenSpace=True):
    """Text at a fixed place. (0, 0) is the middle of the screen. Returns the TextRenderer."""
    label = TextRenderer(text, size, PixelFont(outline))
    label.SetColor(color)
    label.SetAlign(align)
    label.drawOrder = order
    label.screenSpace = screenSpace
    scene.CreateEntity("Label", list(position), [label])
    return label


def CreateMenuButton(scene, text, position, onClick):
    """An engine UI button, held in place by an invisible rect. Returns (button entity, rect entity)."""
    rect = RectTransformComponent(ALIGN_CENTER, position, (110, 18))
    holder = scene.CreateEntity("ButtonHolder", [0, 0], [rect])
    button = CreateButtonPrefab(scene, Sprite(GetImage("button")), text, PixelFont(INK))
    button.name = "Button " + text
    button.GetComponent(ButtonComponent).SetParent(rect)
    button.GetComponent(ButtonComponent).spriteRenderer.drawOrder = ORDER_PAUSE + 10
    label = button.GetComponent(TextRenderer)
    label.drawOrder = ORDER_PAUSE + 20
    label.SetColor(CREAM)
    scene.AddComponent(ClickComponent(onClick), button)
    return button, holder
