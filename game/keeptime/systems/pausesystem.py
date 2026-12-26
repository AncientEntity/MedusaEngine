import math

import pygame

from engine.constants import ALIGN_CENTERRIGHT
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from game.keeptime.constants import GOLD, INK, INK_SOFT, ORDER_OVERLAY, PAPER_DARK, SCREEN_SIZE
from game.keeptime.performance import LOST, Performance, SHOW, WON
from game.keeptime.prefabs.uiprefabs import CreateLabel, CreatePicture, CreateTextButton, DrawPanel
from game.keeptime.save import save
from game.keeptime.systems.fadesystem import FadeSystem
from game.keeptime.systems.soundsystem import SoundSystem

LAYER = 5


class PauseSystem(EntitySystem):
    """The menus that cover the game: pausing, settings, and how it went at the end."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self._entities = []
        self._volumes = {}
        self._endTimer = 0.0
        self._ended = False
        self.isOpen = False

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._fade = currentScene.GetSystemByClass(FadeSystem)
        currentScene.pause = self

    def Add(self, thing):
        self._entities.append(getattr(thing, "parentEntity", None) or thing)
        return thing

    def Close(self):
        for entity in self._entities:
            self._scene.Remove(entity)
        self._entities = []
        self._volumes = {}
        self.isOpen = False
        self._scene.stage.paused = False

    def Cover(self, width, height, y=360, dim=130):
        shade = pygame.Surface(SCREEN_SIZE, pygame.SRCALPHA)
        shade.fill((30, 14, 20, dim))
        self.Add(CreatePicture(self._scene, shade, SCREEN_SIZE[0] / 2, SCREEN_SIZE[1] / 2, ORDER_OVERLAY))
        self.Add(CreatePicture(self._scene, DrawPanel(width, height, radius=14), SCREEN_SIZE[0] / 2, y, ORDER_OVERLAY + 10))

    def Text(self, text, x, y, size=20, color=INK, **options):
        return self.Add(CreateLabel(self._scene, text, x, y, size, color, order=ORDER_OVERLAY + 30, **options))

    def Button(self, text, x, y, onClick, width=240, **options):
        return self.Add(CreateTextButton(self._scene, x, y, text, onClick, width, layer=LAYER, order=ORDER_OVERLAY + 20,
                                         **options))

    # ---------------------------------------- Pausing

    def Open(self):
        """The pause menu, or just the settings in the main menu."""
        stage = self._scene.stage
        if self.isOpen or self._fade.leaving or stage.phase in (WON, LOST):
            return
        self.isOpen = True
        inLevel = stage.phase != SHOW
        stage.paused = inLevel
        self.Cover(460, 440 if inLevel else 300)
        top = 360 - (220 if inLevel else 150)
        self.Text("Paused" if inLevel else "Sound", 640, top + 48, 36, bold=True, italic=True)
        for i, (name, title) in enumerate((("music", "Music"), ("sounds", "Sounds"))):
            y = top + 112 + i * 54
            self.Text(title, 560, y, align=ALIGN_CENTERRIGHT)
            self.Button("-", 610, y, lambda name=name: self.ChangeVolume(name, -0.1), 44, height=40)
            self._volumes[name] = self.Text("", 680, y, bold=True)
            self.Button("+", 750, y, lambda name=name: self.ChangeVolume(name, 0.1), 44, height=40)
        self.ShowVolumes()
        if inLevel:
            self.Button("Resume", 640, top + 238, self.Close, fill=(252, 222, 142))
            self.Button("Start over", 640, top + 296, self.Retry)
            self.Button("Leave", 640, top + 354, self.GoToMenu)
            self.Text("[F11] fullscreen    [Right click] put down", 640, top + 404, 14, INK_SOFT)
        else:
            self.Button("Done", 640, top + 242, self.Close)

    def ChangeVolume(self, name, change):
        setattr(save, name, round(min(1, max(0, getattr(save, name) + change)), 1))
        save.Store()
        self.ShowVolumes()
        if name == "music":
            SoundSystem.Music("harp3")

    def ShowVolumes(self):
        for name, label in self._volumes.items():
            label.SetText(f"{round(getattr(save, name) * 100)}%")

    # ---------------------------------------- Leaving

    def Go(self, sceneClass):
        if not self._fade.leaving:
            save.Store()
            self._fade.GoTo(sceneClass)

    def GoToMenu(self):
        from game.keeptime.scenes.menuscene import MenuScene  # Scenes import this file
        self.Go(MenuScene)

    def GoToConcert(self):
        from game.keeptime.scenes.concertscene import ConcertScene
        self.Go(ConcertScene)

    def Retry(self):
        self.Play(self._scene.stage.movementIndex, self._scene.stage.endless)

    def Play(self, movement, endless=False):
        from game.keeptime.scenes.stagescene import StageScene
        Performance.nextMovement = movement
        Performance.nextEndless = endless
        self.Go(StageScene)

    # ---------------------------------------- The end

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        if Input.ActionDown("pause"):
            if self.isOpen:
                self.Close()
            elif stage.tool or stage.selected:
                stage.tool = stage.selected = None
            elif stage.phase != SHOW:
                self.Open()
        if stage.phase in (WON, LOST) and not self._ended:
            self._endTimer += self.game.deltaTime
            if self._endTimer > (1.5 if stage.phase == WON else 2.6):
                self._ended = True
                self.ShowResults()

    def ShowResults(self):
        stage = self._scene.stage
        won = stage.phase == WON
        self.Cover(560, 380, 330, 90 if won else 160)
        top = 140
        if won:
            self.Text(f"{stage.movement.title}: played to the end", 640, top + 46, 28, bold=True, italic=True)
            self.Add(CreatePicture(self._scene, DrawStars(stage.stars, 30), 640, top + 104, ORDER_OVERLAY + 30))
        else:
            self.Text("Silence.", 640, top + 52, 42, bold=True, italic=True)
            self.Text(f"The music lasted {stage.wave} wave{'s' if stage.wave != 1 else ''}." +
                      (f" Your best is {save.bestEndless}." if stage.endless else ""), 640, top + 104, 18, INK_SOFT)
        lines = [("Rests filled", stage.filled), ("Accents", stage.accents),
                 ("Biggest chord", stage.bestChord), ("Longest run", stage.bestRun)]
        for i, (name, value) in enumerate(lines):
            x = 640 - 195 + i * 130
            self.Text(str(value), x, top + 164, 30, bold=True)
            self.Text(name, x, top + 194, 15, INK_SOFT)
        if won and stage.movementIndex < 2:
            self.Button("Next movement", 640, top + 252, lambda: self.Play(stage.movementIndex + 1), 300, fill=(252, 222, 142))
        elif won:
            self.Button("To the concert!", 640, top + 252, self.GoToConcert, 300, fill=(252, 222, 142))
        else:
            self.Button("Try again", 640, top + 252, self.Retry, 300, fill=(252, 222, 142))
        if won:
            self.Button("Listen to it", 640 - 170, top + 318, self.Listen, 158)
            self.Button("Play it again", 640, top + 318, self.Retry, 170)
            self.Button("Leave", 640 + 170, top + 318, self.GoToMenu, 158)
        else:
            self.Button("Leave", 640, top + 318, self.GoToMenu, 300)

    def Listen(self):
        """Gets out of the way, as the piece is still playing."""
        self.Close()
        self.Button("Back", 640, 40, self.StopListening, 140, fill=PAPER_DARK)

    def StopListening(self):
        self.Close()
        self.ShowResults()


def DrawStars(count, size, total=3):
    surface = pygame.Surface((total * size * 2, size * 2), pygame.SRCALPHA)
    for i in range(total):
        for grow, color in ((1.0, INK), (0.74, GOLD if i < count else PAPER_DARK)):
            points = []
            for corner in range(10):
                reach = size * grow * (0.98 if corner % 2 == 0 else 0.46)
                angle = corner / 10 * math.tau - math.pi / 2
                points.append((size + i * size * 2 + math.cos(angle) * reach, size + math.sin(angle) * reach))
            pygame.draw.polygon(surface, color, points)
    return surface
