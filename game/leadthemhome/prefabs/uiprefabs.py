import pygame

from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import ALIGN_CENTER
from engine.datatypes.sprites import Sprite
from engine.prefabs.ui.ButtonPrefab import CreateButtonPrefab
from game.leadthemhome.assets import sheet
from game.leadthemhome.components.uicomponents import ClickComponent, SliderComponent
from game.leadthemhome.constants import BONE, FOAM, INK, LAMP, ORDER_BUTTON, ORDER_BUTTON_TEXT, ORDER_TEXT, SLATE
from game.leadthemhome.datatypes.canvas import CanvasRenderer
from game.leadthemhome.datatypes.pixelfont import RenderText, pixelFont


def CreateText(scene, text, position, color=BONE, size=8, align=ALIGN_CENTER, drawOrder=ORDER_TEXT, shadow=True):
    renderer = TextRenderer(text, size, pixelFont)
    renderer.SetAlign(align)
    renderer.SetColor(color)
    if shadow:
        renderer.SetShadow(True, INK, 1)
    renderer.drawOrder = drawOrder
    return scene.CreateEntity("Text", list(position), [renderer])


def CreateCanvas(scene, draw, drawOrder):
    return scene.CreateEntity("Canvas", [0, 0], [CanvasRenderer(draw, drawOrder)])


def CreateButton(scene, text, position, onClick, sprite="button", sound="click", color=BONE):
    entity = CreateButtonPrefab(scene, Sprite(sheet[sprite]), text, pixelFont)  # Its own sprite, as UISystem tints it
    entity.name = "Button " + text
    entity.GetComponent(SpriteRenderer).drawOrder = ORDER_BUTTON
    label = entity.GetComponent(TextRenderer)
    label.drawOrder = ORDER_BUTTON_TEXT
    label.SetColor(color)
    if sprite == "card":
        label.SetText("")
    button = entity.GetComponent(ButtonComponent)
    button.hoveringTint = (22, 28, 34)
    button.clickingTint = (60, 50, 30)
    button.SetAnchorOffset(tuple(position))
    scene.AddComponent(ClickComponent(onClick, sound), entity)
    return entity


def CreateSlider(scene, label, position, value, onChange):
    entity = CreateButtonPrefab(scene, Sprite(sheet["button"]), "", pixelFont)
    entity.name = "Slider " + label
    entity.GetComponent(SpriteRenderer).drawOrder = ORDER_BUTTON
    entity.GetComponent(ButtonComponent).SetAnchorOffset(tuple(position))
    slider = SliderComponent(value, onChange)
    scene.AddComponent(slider, entity)

    def Draw(target):
        x, y = position[0] + target.get_width() // 2, position[1] + target.get_height() // 2
        bar = pygame.Rect(x - 51, y - 4, 102, 9)
        pygame.draw.rect(target, INK, bar)
        pygame.draw.rect(target, SLATE, (bar.x, bar.y, int(102 * slider.value), 9))
        pygame.draw.rect(target, LAMP, (bar.x + int(99 * slider.value), bar.y, 3, 9))
        text = RenderText(f"{label} {round(slider.value * 100)}", BONE if slider.value else FOAM)
        target.blit(text, (x - text.get_width() // 2, y - text.get_height() // 2 + 1))

    scene.AddComponent(CanvasRenderer(Draw, ORDER_BUTTON_TEXT), entity)
    return entity


def DeleteUI(scene, entities):
    for entity in entities:
        if entity.IsAlive():
            rect = entity.GetComponent(RectTransformComponent)
            scene.DeleteEntity(entity)
            if rect:
                rect.SetParent(None)
