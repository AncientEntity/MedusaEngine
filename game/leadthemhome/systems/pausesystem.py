import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.tools.platform import IsPlatformWeb
from game.leadthemhome.assets import Frame, PlaySound
from game.leadthemhome.constants import FOAM, INK, ORDER_OVERLAY, SCREEN_SIZE
from game.leadthemhome.prefabs.uiprefabs import CreateButton, CreateCanvas, CreateSlider, CreateText, DeleteUI
from game.leadthemhome.save import save
from game.leadthemhome.systems.clocksystem import GameClock


def _SetMusic(value):
    save.musicVolume = value


def _SetSound(value):
    save.sfxVolume = value


def CreateVolumeSliders(scene, x, y):
    return [CreateSlider(scene, "Music", (x, y), save.musicVolume, _SetMusic),
            CreateSlider(scene, "Sound", (x, y + 20), save.sfxVolume, _SetSound)]


class PauseSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self._entities = []
        self._shade = pygame.Surface(SCREEN_SIZE)
        self._shade.fill(INK)
        self._shade.set_alpha(150)

    def Update(self, currentScene: Scene):
        if Input.ActionDown("pause") and not currentScene.fade.leaving:
            if GameClock.paused:
                self.Resume(currentScene)
            elif currentScene.playing:
                self.Pause(currentScene)

    def Pause(self, scene):
        GameClock.paused = True
        scene.fade.pointer = "pointer"
        PlaySound(scene, "click")
        restart = "Start over" if scene.run.longNight else "Restart night"
        hint = "Esc to go back" if IsPlatformWeb() else "Esc to go back   F11 fullscreen"
        self._entities = [
            CreateCanvas(scene, lambda target: target.blit(self._shade, (0, 0)), ORDER_OVERLAY - 2),
            scene.CreateEntity("Pause panel", [0, 6], [SpriteRenderer(Frame("panel"), ORDER_OVERLAY, True)]),
            CreateText(scene, "THE LAMP HOLDS", (0, -50), size=16, drawOrder=ORDER_OVERLAY + 1),
            CreateText(scene, hint, (0, 72), FOAM, drawOrder=ORDER_OVERLAY + 1),
            CreateButton(scene, "Resume", (0, -28), lambda: self.Resume(scene)),
            *CreateVolumeSliders(scene, 0, -8),
            CreateButton(scene, restart, (0, 34), lambda: self.Leave(scene, scene.Restart)),
            CreateButton(scene, "Quit to menu", (0, 54), lambda: self.Leave(scene, scene.ToMenu)),
        ]

    def Resume(self, scene):
        self.Close(scene)
        GameClock.paused = False
        scene.lamp.IgnoreHeldMouse()
        scene.fade.pointer = "cursor"

    def Close(self, scene):
        DeleteUI(scene, self._entities)
        self._entities = []
        save.Store()

    def Leave(self, scene, action):
        self.Close(scene)
        action()
