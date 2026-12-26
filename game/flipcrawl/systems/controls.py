"""Flippers, nudging and launching: everything the player does during play."""
import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.components.rendering.spriterenderer import SpriteRenderer
from game.flipcrawl import assets
from game.flipcrawl.audio import Sfx
from game.flipcrawl.settings import *


class ControlSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self._renderers = []
        self._wasHeld = [False, False]
        self.webbed = [False, False]
        self._webShake = [0.0, 0.0]
        self._sinceTurn = 1.0       # Pressing both flippers together is one turn
        self.locked = True          # Flippers ignore input until the buttons that chose a menu item are released

    def OnEnable(self, currentScene : Scene):
        for index, position in enumerate((FLIPPER_LEFT, FLIPPER_RIGHT)):
            renderer = SpriteRenderer(assets.Flipper(index * 2 - 1, 0, False), ORDER_FLIPPER)
            currentScene.CreateEntity("Flipper", list(position), [renderer])
            self._renderers.append(renderer)

    @staticmethod
    def LeftHeld():
        return Input.ActionPressed("flip left") or Input.KeyPressed(pygame.K_LEFT) or Input.MouseButtonPressed(0)

    @staticmethod
    def RightHeld():
        return Input.ActionPressed("flip right") or Input.KeyPressed(pygame.K_RIGHT) or Input.MouseButtonPressed(2)

    @staticmethod
    def NudgePressed():
        return Input.ActionDown("nudge") or Input.KeyDown(pygame.K_UP)

    def Update(self, currentScene : Scene):
        scene = currentScene
        flippers = scene.pinball.table.flippers
        isLong = scene.run.Has("longarm")
        self._sinceTurn += scene.clock.dt
        if not scene.clock.paused:
            held = [self.LeftHeld(), self.RightHeld()]
            if self.locked:
                if any(held) or Input.KeyPressed(pygame.K_SPACE) or Input.KeyPressed(pygame.K_RETURN):
                    held = [False, False]
                else:
                    self.locked = False
            elif not scene.director.AcceptsInput():
                held = [False, False]
            pressed = [held[i] and not self._wasHeld[i] for i in (0, 1)]
            launching = scene.director.state == "launch"
            if launching and not self.locked and (any(pressed) or Input.KeyDown(pygame.K_SPACE) or self.NudgePressed()):
                scene.director.Launch()
                # The press that launches doesn't swing until it is released and pressed again.
                self._wasHeld = held
                for flipper in flippers:
                    flipper.held = False
                pressed = [False, False]
                held = [False, False]
                self.locked = True
            else:
                self._wasHeld = held
                if self.NudgePressed() and not self.locked:
                    scene.pinball.Nudge()
            for i, flipper in enumerate(flippers):
                flipper.length = FLIPPER_LONG if isLong else FLIPPER_LENGTH
                if pressed[i]:
                    if self.webbed[i]:
                        self.webbed[i] = False
                        self._webShake[i] = 0.2
                        flipper.held = False
                        held[i] = False
                        Sfx("tear")
                        scene.fx.Burst(flipper.x - flipper.side * 20, flipper.y + 4, Pal.WHITE, 14, 70)
                        scene.fx.Float(flipper.x - flipper.side * 20, flipper.y - 14, "CUT FREE", Pal.FOG)
                    else:
                        flipper.held = True
                        Sfx("flip")
                    if self._sinceTurn > 0.09:
                        scene.turns.OnFlip()
                    self._sinceTurn = 0.0
                elif not held[i]:
                    flipper.held = False

        for i, (flipper, renderer) in enumerate(zip(flippers, self._renderers)):
            frame = round((flipper.angle + FLIPPER_REST) / (FLIPPER_REST + FLIPPER_UP) * 16)
            renderer.sprite = assets.Flipper(flipper.side, max(0, min(16, frame)), isLong)
            self._webShake[i] = max(0, self._webShake[i] - scene.clock.dt)
            renderer.offset = [1 if self._webShake[i] * 40 % 2 > 1 else 0, 0]
