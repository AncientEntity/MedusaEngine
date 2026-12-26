from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import CURSOR_HOVERING, CURSOR_NONE, CURSOR_PRESSED
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.leadthemhome.assets import PlaySound
from game.leadthemhome.components.uicomponents import ClickComponent, SliderComponent


class ButtonSystem(EntitySystem):
    """Turns the hover state that UISystem gives buttons into clicks and drags. Has to come after UISystem."""
    def __init__(self):
        super().__init__([ClickComponent, SliderComponent])
        self.removeOnHeadless = True

    def Update(self, currentScene: Scene):
        for click in currentScene.components[ClickComponent][:]:
            if not click.parentEntity.IsAlive():
                continue  # Deleted by an earlier button in this loop
            state = click.parentEntity.GetComponent(ButtonComponent).cursorState
            lastState, click.lastState = click.lastState, state
            if state == CURSOR_HOVERING and lastState == CURSOR_NONE:
                PlaySound(currentScene, "hover", 0.5)
            # A press that started somewhere else and was dragged here doesn't count.
            elif state == CURSOR_PRESSED and lastState == CURSOR_HOVERING:
                PlaySound(currentScene, click.sound, 0.8)
                click.onClick()

        for slider in currentScene.components[SliderComponent][:]:
            button = slider.parentEntity.GetComponent(ButtonComponent)
            if button.cursorState == CURSOR_PRESSED:
                slider.dragging = True
            elif not Input.MouseButtonPressed(0):
                if slider.dragging:
                    PlaySound(currentScene, "click", 0.8)
                slider.dragging = False
            if slider.dragging:
                width = button.bounds[0] - 8
                left = slider.parentEntity.position[0] - width / 2
                value = (RenderingSystem.instance.screenMousePosition[0] - left) / width
                slider.value = round(max(0, min(1, value)) * 20) / 20
                slider.onChange(slider.value)
