"""Small helpers over the engine's UI: panels, labels and buttons placed by their centre, with (0, 0) the middle of the screen."""
import pygame

from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import ALIGN_CENTER, ALIGN_CENTERLEFT, ALIGN_CENTERRIGHT, CURSOR_NONE, CURSOR_HOVERING, CURSOR_PRESSED
from engine.datatypes.sprites import Sprite
from engine.ecs import Component, EntitySystem, Scene
from engine.prefabs.ui.ButtonPrefab import CreateButtonPrefab
from engine.systems.renderer import RenderingSystem
from game import assets, session
from game.prefabs import ORDER_PANEL, ORDER_BUTTON, ORDER_TEXT
from game.systems.soundsystem import SoundSystem

SCREEN_WIDTH, SCREEN_HEIGHT = 640, 360


def SetUpRenderer():
    """One game pixel is always 1/640 of the window's width."""
    renderer = RenderingSystem()
    renderer.worldPixelsToScreenPixels = 1 / SCREEN_WIDTH
    renderer.backgroundColor = assets.INK
    return renderer


class PixelText(TextRenderer):
    """Text with a one pixel shadow. The engine's own shadow is always two pixels away, which blurs a small pixel font."""
    pixelShadow = False

    def Render(self, siblingRectComponent=None):
        super().Render(siblingRectComponent)
        if not self.pixelShadow or not self._text:
            return
        front = self._pygameFont.render(self._text, False, self._color)
        step = max(self._textSize // 10, 1)
        surface = pygame.Surface((front.get_width() + step, front.get_height() + step), pygame.SRCALPHA)
        surface.blit(self._pygameFont.render(self._text, False, assets.INK), (step, step))
        surface.blit(front, (0, 0))
        self._render = Sprite(surface)
        self.CalculateAlignmentOffset()


class Canvas:
    """A picture that is redrawn by code every frame. Give it to a SpriteRenderer in place of a Sprite."""
    def __init__(self, width=SCREEN_WIDTH, height=SCREEN_HEIGHT, alpha=True):
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA) if alpha else pygame.Surface((width, height))

    def GetSprite(self):
        return self.surface

    def get_width(self):
        return self.surface.get_width()

    def get_height(self):
        return self.surface.get_height()

def CreateCanvas(scene, name, order, x=0, y=0, width=SCREEN_WIDTH, height=SCREEN_HEIGHT, alpha=True):
    canvas = Canvas(width, height, alpha)
    canvas.renderer = SpriteRenderer(canvas, order, True)
    scene.CreateEntity(name, [x, y], [canvas.renderer])
    return canvas


class ClickComponent(Component):
    def __init__(self, onClick):
        super().__init__()
        self.onClick = onClick
        self.lastState = None       # None until first seen, so a held mouse can't press a button that just appeared
        self.enabled = True


class ClickSystem(EntitySystem):
    """Turns the engine's button states into clicks."""
    def __init__(self):
        super().__init__([ClickComponent])
        self.removeOnHeadless = True

    def Update(self, currentScene : Scene):
        for click in currentScene.components[ClickComponent][:]:
            if not click.parentEntity.IsAlive():
                continue            # Deleted by another button this frame
            state = click.parentEntity.GetComponent(ButtonComponent).cursorState
            last, click.lastState = click.lastState, state
            if state == CURSOR_HOVERING and last == CURSOR_NONE:
                SoundSystem.Play("hover", 0.3)
            if state == CURSOR_PRESSED and last == CURSOR_HOVERING:
                if click.enabled:
                    SoundSystem.Play("click", 0.8)
                    click.onClick()
                else:
                    SoundSystem.Play("deny", 0.6)


class Group:
    """UI that is made and removed together."""
    def __init__(self, scene):
        self.scene = scene
        self.entities = []

    def Panel(self, x, y, width, height, art="panel", order=ORDER_PANEL):
        rect = RectTransformComponent(ALIGN_CENTER, (x, y), (width, height))
        renderer = SpriteRenderer(Sprite(assets.Slice(art, width, height)), order, True)
        return self._Add(self.scene.CreateEntity("Panel", [x, y], [rect, renderer]))

    def Picture(self, surface, x, y, order=ORDER_BUTTON):
        """Accepts a Surface, or anything the renderer can draw."""
        return self._Add(self.scene.CreateEntity("Picture", [x, y], [SpriteRenderer(surface, order, True)]))

    def Label(self, text, x, y, color=assets.CREAM, size=10, align=0.5, shadow=True, order=ORDER_TEXT):
        label = PixelText(text, size, assets.FONT)
        label.drawOrder = order
        label.SetAntialiased(False)
        label.SetColor(color)
        if shadow:
            label.pixelShadow = True
            label.Render()
        label.SetAlign({0: ALIGN_CENTERLEFT, 0.5: ALIGN_CENTER, 1: ALIGN_CENTERRIGHT}[align])
        self._Add(self.scene.CreateEntity("Label", [x, y], [label]))
        return label

    def Button(self, text, x, y, onClick, width=110, height=22, enabled=True, size=10):
        entity = CreateButtonPrefab(self.scene, Sprite(assets.Slice("button" if enabled else "button_off", width, height)), text, assets.FONT)
        button = entity.GetComponent(ButtonComponent)
        button.SetAnchorOffset((x, y))
        button.hoveringTint = (34, 34, 22) if enabled else (6, 6, 6)
        button.clickingTint = (70, 70, 50) if enabled else (6, 6, 6)
        entity.GetComponent(SpriteRenderer).drawOrder = ORDER_BUTTON
        label = entity.GetComponent(TextRenderer)
        label.drawOrder = ORDER_TEXT
        label.SetAntialiased(False)
        label.SetRectMargin(None)
        label.SetTextSize(size)
        label.SetColor(assets.CREAM if enabled else assets.GREY)
        click = ClickComponent(onClick)
        click.enabled = enabled
        self.scene.AddComponent(click, entity)
        self._Add(entity)
        return label

    def _Add(self, entity):
        self.entities.append(entity)
        return entity

    def Clear(self):
        for entity in self.entities:
            rect = entity.GetComponent(RectTransformComponent)
            self.scene.DeleteEntity(entity)
            if rect:
                rect.SetParent(None)
        self.entities = []


def ToggleFullscreen(game):
    try:
        pygame.display.toggle_fullscreen()
    except pygame.error:
        return False
    game.display = pygame.display.get_surface()
    RenderingSystem.instance.InitializeScreenData()
    return True


def BuildSettings(group, onBack):
    """The settings page, used by the title screen and the pause menu."""
    settings = session.settings
    group.Panel(0, 14, 300, 196)
    group.Label("Settings", 0, -64, assets.GOLD, 20)

    def Row(name, y, value, less, more):
        group.Label(name, -126, y, align=0)
        label = group.Label(value(), 72, y)
        def Change(func):
            func()
            session.Save()
            label.SetText(value())
        if more:
            group.Button("-", 26, y, lambda: Change(less), 20, 20)
            group.Button("+", 118, y, lambda: Change(more), 20, 20)
        else:
            group.Button("Change", 118, y, lambda: Change(less), 46, 20)

    def Volume(key, step):
        def Change():
            settings[key] = min(max(settings[key] + step, 0), 10)
            SoundSystem.UpdateVolume()
        return Change
    def Bar(key):
        return lambda: "Off" if settings[key] == 0 else f"{settings[key] * 10}%"
    def FlipShake():
        settings["shake"] = not settings["shake"]
    def FlipFullscreen():
        if ToggleFullscreen(group.scene.game):
            settings["fullscreen"] = not settings["fullscreen"]
    Row("Music", -32, Bar("music"), Volume("music", -1), Volume("music", 1))
    Row("Sound effects", -6, Bar("sound"), Volume("sound", -1), Volume("sound", 1))
    Row("Screen shake", 20, lambda: "On" if settings["shake"] else "Off", FlipShake, None)
    Row("Fullscreen", 46, lambda: "On" if settings["fullscreen"] else "Off", FlipFullscreen, None)
    group.Button("Back", 0, 84, onBack)
