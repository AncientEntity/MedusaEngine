import pygame

from engine.components.rendering.textrenderer import TextRenderer
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game import save
from game.constants import INK, LAVENDER, MUSTARD, ORDER_PAUSE, SCREEN_HEIGHT, SCREEN_WIDTH
from game.display import SetFullscreen
from game.prefabs.stitchprefabs import ShowSurface
from game.prefabs.uiprefabs import CreateLabel, CreateMenuButton


class PauseSystem(EntitySystem):
    """Escape, P, or leaving the window. Built from the engine's UI buttons."""
    def __init__(self, onRestart, onQuit):
        super().__init__([])
        self.removeOnHeadless = True
        self._onRestart = onRestart
        self._onQuit = onQuit
        self._entities = []
        self._buttons = []
        self._hadFocus = False

    @property
    def open(self):
        return bool(self._entities)

    def Update(self, currentScene : Scene):
        focused = pygame.key.get_focused()
        lostFocus = self._hadFocus and not focused
        self._hadFocus = focused
        pressed = Input.ActionDown("pause") or Input.KeyDown(pygame.K_p)
        if currentScene.fade.closing:
            return
        if self.open and pressed:
            self.Close(currentScene)
        elif not self.open and (pressed or lostFocus):
            self.Open(currentScene)

    def Open(self, scene):
        scene.clock.paused = True
        scene.sound.duck = 0.35
        pygame.mouse.set_visible(True)
        shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        shade.fill(INK + (205,))
        self._entities = [
            scene.CreateEntity("PauseShade", [0, 0], [ShowSurface(shade, ORDER_PAUSE, True)]),
            CreateLabel(scene, "PAUSED", (0, -68), 24, MUSTARD, order=ORDER_PAUSE + 5).parentEntity,
            CreateLabel(scene, "LOOP: SEW   CLICK/SPACE: DASH   LOOP CAT: BLANKET", (0, 79), 8, LAVENDER, order=ORDER_PAUSE + 5).parentEntity,
        ]
        rows = (("RESUME", self.Close), (self._MusicText(), self._Music), (self._SoundText(), self._Sound),
                (self._ScreenText(), self._Fullscreen), ("START AGAIN", self._Restart), ("GIVE UP", self._Quit))
        self._buttons = []
        for i, (text, action) in enumerate(rows):
            button, holder = CreateMenuButton(scene, text, (0, -44 + i * 21), lambda action=action: action(scene))
            self._buttons.append(button)
            self._entities += [button, holder]

    def Close(self, scene):
        for button in self._buttons:
            button.GetComponent(ButtonComponent).SetParent(None)
        for entity in self._entities:
            scene.DeleteEntity(entity)
        self._entities, self._buttons = [], []
        scene.clock.paused = False
        scene.sound.duck = 1.0
        pygame.mouse.set_visible(False)

    # ------------------------------------------------------------ rows
    @staticmethod
    def _MusicText():
        return f"MUSIC {save.data['music']}"

    @staticmethod
    def _SoundText():
        return f"SOUND {save.data['sound']}"

    @staticmethod
    def _ScreenText():
        return "WINDOWED" if save.data["fullscreen"] else "FULL SCREEN"

    def _SetText(self, row, text):
        self._buttons[row].GetComponent(TextRenderer).SetText(text)

    def _Music(self, scene):
        save.data["music"] = NextVolume(save.data["music"])
        save.Store()
        self._SetText(1, self._MusicText())

    def _Sound(self, scene):
        save.data["sound"] = NextVolume(save.data["sound"])
        save.Store()
        self._SetText(2, self._SoundText())

    def _Fullscreen(self, scene):
        SetFullscreen(self.game, not save.data["fullscreen"])
        self._SetText(3, self._ScreenText())

    def _Restart(self, scene):
        self.Close(scene)
        scene.fade.Close(self._onRestart)

    def _Quit(self, scene):
        self.Close(scene)
        scene.fade.Close(self._onQuit)


def NextVolume(volume):
    """Down from 10 to 0 in steps, then back to the top."""
    steps = (10, 7, 5, 3, 1, 0)
    lower = [step for step in steps if step < volume]
    return lower[0] if lower else steps[0]
