from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import CURSOR_HOVERING, CURSOR_PRESSED
from engine.ecs import EntitySystem, Scene
from game.components.clickcomponent import ClickComponent


class ClickSystem(EntitySystem):
    """The engine's buttons only say whether the cursor is on them. This calls a function on the press. Goes after UISystem."""
    def __init__(self):
        super().__init__([ClickComponent])
        self.removeOnHeadless = True

    def Update(self, currentScene : Scene):
        for click in currentScene.components[ClickComponent][:]:
            state = click.parentEntity.GetComponent(ButtonComponent).cursorState
            before, click.lastState = click.lastState, state
            if state == CURSOR_PRESSED and before == CURSOR_HOVERING:
                currentScene.sound.Play("select", 0.7)
                click.onClick()
                return      # That may have removed the other buttons
            if state == CURSOR_HOVERING and before != CURSOR_HOVERING and before != CURSOR_PRESSED:
                currentScene.sound.Play("hover", 0.5)
