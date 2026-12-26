from editor.components.clickcomponent import ClickComponent
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import CURSOR_HOVERING, CURSOR_PRESSED
from engine.ecs import EntitySystem, Scene


class ClickSystem(EntitySystem):
    def __init__(self):
        super().__init__([ClickComponent])
        self.removeOnHeadless = True

    def Update(self, currentScene: Scene):
        for click in currentScene.components[ClickComponent][:]:
            state = click.parentEntity.GetComponent(ButtonComponent).cursorState
            wasHovering = click.lastState == CURSOR_HOVERING # Ignores presses that started somewhere else.
            click.lastState = state
            if click.enabled and state == CURSOR_PRESSED and wasHovering:
                click.onClick()
