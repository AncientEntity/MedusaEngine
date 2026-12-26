from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import CURSOR_HOVERING, CURSOR_NONE, CURSOR_PRESSED
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.keeptime.components.clickcomponent import ClickComponent
from game.keeptime.systems.soundsystem import SoundSystem


class ClickSystem(EntitySystem):
    """Runs buttons, and tells other systems about clicks that didn't land on one."""
    def __init__(self):
        super().__init__([ClickComponent])
        self.removeOnHeadless = True
        self.layer = 0
        self.leftClicked = False    # Somewhere other than a button, with no menu open
        self.rightClicked = False
        self.overButton = False
        self._wasDown = [True, True]

    def Update(self, currentScene: Scene):
        down = [bool(Input.MouseButtonPressed(0)), bool(Input.MouseButtonPressed(2))]
        pressed = [now and not before for now, before in zip(down, self._wasDown)]
        self._wasDown = down

        clicks = currentScene.components[ClickComponent][:]
        self.layer = max((click.layer for click in clicks), default=0)
        self.overButton = False
        clicked = None
        for click in clicks:
            state = click.parentEntity.GetComponent(ButtonComponent).cursorState
            before, click.lastState = click.lastState, state
            if click.layer != self.layer or state == CURSOR_NONE:
                continue
            self.overButton = True
            if before == CURSOR_NONE and state == CURSOR_HOVERING:
                SoundSystem.Sound("hover")
            if state == CURSOR_PRESSED and pressed[0]:
                clicked = click
        self.leftClicked = pressed[0] and not self.overButton and self.layer == 0
        self.rightClicked = pressed[1] and self.layer == 0
        if clicked:
            if not clicked.quiet:
                SoundSystem.Sound("click")
            clicked.onClick()
