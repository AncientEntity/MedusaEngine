"""Escape stops the music, and the clock goes with it. Coming back is counted in."""
import pygame

from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.noisecomplaint import pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.systems.effects import EffectsSystem
from game.noisecomplaint.systems.menusystem import Entry, MenuComponent, SettingsEntries
from game.noisecomplaint.systems.rendering import CanvasComponent, VIEW_H, VIEW_W
from game.noisecomplaint.systems.transition import TransitionSystem


class PauseSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.countdown = 0.0        # Seconds until the music restarts
        self.lastCount = 0
        self.hadFocus = False

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene
        self.menu = MenuComponent(240, 104, 17, 0.5, panel=True)
        currentScene.CreateEntity("Pause menu", [0, 0], [self.menu])
        currentScene.CreateEntity("Pause shade", [0, 0], [CanvasComponent(self.Draw, 800)])
        self.shade = pygame.Surface((VIEW_W, VIEW_H))
        self.shade.fill((20, 12, 34))
        self.shade.set_alpha(150)

    def SetPaused(self, paused):
        self.scene.match.paused = paused
        self.scene.GetSystemByClass(EffectsSystem).paused = paused

    def Open(self):
        match = self.scene.match
        self.SetPaused(True)
        conductor.Pause()
        self.countdown = 0.0
        self.menu.Close()
        entries = [Entry("RESUME", self.Resume), Entry("RESTART FIGHT" if not match.scripted else "RESTART LESSON", self.Restart)]
        if match.scripted:
            entries.append(Entry("SKIP LESSON", self.scene.SkipLesson))
        entries += [Entry("SETTINGS", lambda: self.menu.Open(SettingsEntries(self.game, self.menu), "SETTINGS")),
                    Entry("MAIN MENU", self.Leave)]
        self.menu.Open(entries, "PAUSED", self.Resume)
        Sfx("back")

    def Resume(self):
        self.menu.Close()
        self.countdown = conductor.beatLength * 3
        self.lastCount = 0

    def Restart(self):
        self.scene.GetSystemByClass(TransitionSystem).Go(type(self.scene))

    def Leave(self):
        from game.noisecomplaint.scenes.titlescene import TitleScene
        self.scene.GetSystemByClass(TransitionSystem).Go(TitleScene)

    def Update(self, currentScene: Scene):
        match = currentScene.match
        focused = pygame.key.get_focused()
        lostFocus = self.hadFocus and not focused
        self.hadFocus = focused
        if currentScene.GetSystemByClass(TransitionSystem).busy:
            return
        if not match.paused or self.countdown > 0:
            if match.phase != "over" and (Input.KeyDown(pygame.K_ESCAPE) or Input.KeyDown(pygame.K_p) or lostFocus):
                self.Open()
                return
        if self.countdown > 0:
            count = int(self.countdown / conductor.beatLength) + 1
            if count != self.lastCount:
                self.lastCount = count
                Sfx("count")
            self.countdown -= conductor.realDelta
            if self.countdown <= 0:
                self.SetPaused(False)
                conductor.Resume()

    def Draw(self, target):
        if not self.scene.match.paused:
            return
        if self.countdown > 0:
            pixelfont.Draw(target, str(self.lastCount or 3), VIEW_W / 2, 100, (255, 214, 96), 5, 0.5, (27, 18, 38), bold=True)
        else:
            target.blit(self.shade, (0, 0))
