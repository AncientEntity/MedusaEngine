"""Escape opens this over anything. Clock.paused stops all gameplay time while it is up."""
import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.constants import *
from game.deckhand.core import ButtonSystem, Clock, DrawComponent, Mouse, Wipe
from game.deckhand.save import Save


def VolumeRows(add, x, y, layer):
    """Music and sound sliders made of ten steps. Shared by the pause menu and the options screen."""
    buttons = []
    for row, (key, icon) in enumerate((("music", "music"), ("sound", "sound"))):
        ry = y + row * 24

        def Change(delta, key=key):
            Save.data[key] = max(0, min(10, Save.data[key] + delta))
            Save.Write()
            Audio.Play("card")

        def DrawBar(target, b, key=key, icon=icon, ry=ry):
            target.blit(gfx.Icon(icon), (x + 2, ry + 3))
            for i in range(10):
                on = i < Save.data[key]
                pygame.draw.rect(target, INK, (x + 37 + i * 8, ry + 2, 7, 13))
                pygame.draw.rect(target, YELLOW if on else SLATE, (x + 38 + i * 8, ry + 3, 5, 11))
            gfx.Box(target, (x + 18, ry, 15, 17), TEAL, YELLOW if b.focused else CREAM, shadow=False)
            gfx.Text(target, "-", x + 26, ry + 5, CREAM, .5)
        buttons.append(add((x + 18, ry, 15, 17), "-", lambda c=Change: c(-1), layer=layer, draw=DrawBar, sound=None))
        buttons.append(add((x + 120, ry, 15, 17), "+", lambda c=Change: c(1), layer=layer, sound=None))
    return buttons


class PauseSystem(EntitySystem):
    """onRestart and onMenu are what the two leaving buttons do."""
    def __init__(self, onRestart, onMenu):
        super().__init__([])
        self.onRestart, self.onMenu = onRestart, onMenu
        self.buttons = []
        self.open = False
        self.show = 0.0

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.pause = self
        currentScene.CreateEntity("Pause", [0, 0], [DrawComponent(self.Draw, ORDER_PAUSE)])
        Audio.duck = 1

    def OnDisable(self, currentScene):
        Audio.duck = 1

    def Update(self, currentScene):
        if Input.KeyDown(pygame.K_ESCAPE) and not Wipe.busy:
            self.Close() if self.open else self.Open()
        self.show += ((1 if self.open else 0) - self.show) * min(1, Clock.raw * 16)

    def Open(self):
        self.open = True
        Clock.paused = True
        Audio.duck = .35
        Audio.Play("click")
        add = ButtonSystem.instance.Add
        x, y = VIEW_W // 2 - 60, 84
        self.buttons = [
            add((x, y, 120, 20), "Resume", self.Close, layer=LAYER_PAUSE),
            add((x, y + 24, 120, 20), "New voyage", lambda: self._Leave(self.onRestart), layer=LAYER_PAUSE, color=BLUE),
            add((x, y + 48, 120, 20), "Main menu", lambda: self._Leave(self.onMenu), layer=LAYER_PAUSE, color=BLUE),
        ] + VolumeRows(add, x - 9, y + 78, LAYER_PAUSE)

    def Close(self):
        self.open = False
        Clock.paused = False
        Audio.duck = 1
        ButtonSystem.instance.Remove(self.buttons)
        self.buttons = []
        Mouse._swallow = True

    def _Leave(self, action):
        self.Close()
        action()

    def Draw(self, target):
        if self.show < .02:
            return
        gfx.Shade(target, (0, 0, VIEW_W, VIEW_H), 150 * self.show)
        if self.open:
            gfx.Box(target, (VIEW_W // 2 - 82, 44, 164, 176), NAVY, CREAM)
            gfx.Text(target, "Paused", VIEW_W / 2, 54, YELLOW, .5, 2, shadow=INK)
