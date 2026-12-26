import math

import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.assets import GetImage
from game.components.stitchcomponents import ChoiceComponent, LoopableComponent
from game.constants import CREAM, INK, MUSTARD


class ChoiceSystem(EntitySystem):
    """Menu words and upgrades: draws them, and picks the one that was circled or clicked."""
    def __init__(self, clickable=True):
        super().__init__([ChoiceComponent])
        self.clickable = clickable
        self.hint = None            # Entity to draw a "circle me" guide around
        self._scene = None
        self._looped = []
        self._mouseWasDown = True

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        currentScene.loops.onLoopFinished.append(self._OnLoopFinished)

    def Create(self, scene, name, position, halfSize, onChosen, icon=None):
        return scene.CreateEntity("Choice " + name, list(position), [
            ChoiceComponent(onChosen, halfSize, icon), LoopableComponent(self._OnLooped)])

    def _OnLooped(self, loopable, loop):
        self._looped.append(loopable.parentEntity)
        loop.touched = True

    def _OnLoopFinished(self, loop):
        """If the loop went round several, the one nearest the middle is the one that was meant."""
        if self._looped:
            chosen = min(self._looped, key=lambda entity: math.dist(entity.position, loop.center))
            self._looped = []
            self._Choose(chosen)

    def _Choose(self, entity):
        self._scene.sound.Play("select", 0.8)
        self._scene.fx.Burst(entity.position, MUSTARD, 14, 90)
        entity.GetComponent(ChoiceComponent).onChosen()

    def Update(self, currentScene : Scene):
        down = Input.MouseButtonPressed(0)
        clicked = down and not self._mouseWasDown and self.clickable and currentScene.dt > 0
        self._mouseWasDown = down
        mouse = currentScene.needles.MouseWorldPosition()
        for choice in currentScene.components[ChoiceComponent][:]:
            entity = choice.parentEntity
            if not entity.IsAlive():
                continue
            x, y = entity.position
            hovered = abs(mouse[0] - x) < choice.halfSize[0] and abs(mouse[1] - y) < choice.halfSize[1]
            if hovered and not choice.hovered and self.clickable:
                currentScene.sound.Play("hover", 0.5)
            choice.hovered = hovered
            if choice.icon:
                image = GetImage(choice.icon)
                px, py = currentScene.fx.ToCanvas((x, y + math.sin(currentScene.time * 2.4 + x) * 2))
                pygame.draw.ellipse(currentScene.fx.under, INK + (90,), (px - 11, py + 11, 22, 6))
                currentScene.fx.under.blit(image, (px - image.get_width() // 2, py - image.get_height() // 2))
            if entity is self.hint:
                self._DrawHint(currentScene, choice)
            if hovered and clicked:
                clicked = False
                self._Choose(entity)

    @staticmethod
    def _DrawHint(scene, choice):
        x, y = choice.parentEntity.position
        for i in range(26):
            angle = i / 26 * math.tau
            point = scene.fx.ToCanvas((x + math.cos(angle) * (choice.halfSize[0] + 12), y + math.sin(angle) * (choice.halfSize[1] + 9)))
            lit = (i - int(scene.time * 16)) % 26 < 7
            pygame.draw.circle(scene.fx.under, MUSTARD if lit else CREAM + (110,), point, 2 if lit else 1)
