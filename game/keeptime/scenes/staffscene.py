import pygame

from engine.components.recttransformcomponent import RectTransformComponent
from engine.ecs import Scene
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem
from game.keeptime.components.notecomponent import NoteComponent
from game.keeptime.components.restcomponent import RestComponent
from game.keeptime.constants import CELL, FromTopLeft, GRID_TOP, ORDER_PAGE, SCREEN_SIZE
from game.keeptime.prefabs.stageprefabs import CreateProp, CreateStack
from game.keeptime.prefabs.uiprefabs import CreatePicture
from game.keeptime.systems.bandsystem import BandSystem
from game.keeptime.systems.clicksystem import ClickSystem
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.fadesystem import FadeSystem
from game.keeptime.systems.metronomesystem import MetronomeSystem
from game.keeptime.systems.notesystem import NoteSystem
from game.keeptime.systems.pausesystem import PauseSystem
from game.keeptime.systems.restsystem import RestSystem
from game.keeptime.systems.soundsystem import SoundSystem
from game.keeptime.systems.stacksystem import StackSystem


class StaffScene(Scene):
    """A page of music on a desk, being played. The level, the menu and the concert are all one of these."""
    def __init__(self, stage, extraSystems=()):
        super().__init__()
        self.stage = stage
        self.page = None        # The surface of the page, which gets painted on
        self.keep = None        # Entity
        self.pause = None       # The PauseSystem
        self._removing = []

        rendering = RenderingSystem()
        rendering.overrideRenderScale = 1
        rendering.backgroundColor = (70, 40, 30)
        self.systems = [rendering, UISystem(), ClickSystem(), SoundSystem(), ConductorSystem(), RestSystem(), BandSystem(),
                        NoteSystem(), EffectSystem(), *extraSystems, MetronomeSystem(), FadeSystem(), PauseSystem(),
                        StackSystem()]

    def Init(self):
        self._pageRenderer = CreatePicture(self, None, SCREEN_SIZE[0] / 2, SCREEN_SIZE[1] / 2, ORDER_PAGE, "Page", False)
        self.CreateDesk()
        super().Init()

    def SetPage(self, index):
        self.page = pygame.image.load(f"game/keeptime/art/page{index}.png").convert()
        self._pageRenderer.sprite = self.page

    def CreateDesk(self):
        CreateProp(self, "inkwell", 38, 150, angle=20, sway=3)
        CreateProp(self, "books", 40, 560, angle=80)
        CreateProp(self, "candle", 1243, 160, sway=5)
        self.metronome = CreateProp(self, "metronome0", 1240, 580, angle=-14)

    def CreateKeep(self, row):
        self.keep = CreateStack(self, "Keep", "keep", FromTopLeft(124, GRID_TOP + (row + 0.5) * CELL), sway=10)

    def GetNotes(self):
        return [note for note in self.components.get(NoteComponent, []) if note.parentEntity not in self._removing]

    def GetRests(self):
        """The rests that can still be hit."""
        return [rest for rest in self.components.get(RestComponent, []) if rest.alive]

    def AnyRests(self):
        return bool(self.GetRests()) or any(isinstance(component, RestComponent) for component in self._newComponentQueue)

    def Remove(self, entity):
        """Deletes an entity at the end of the frame. The engine can't delete one on the frame it was created."""
        if entity not in self._removing:
            self._removing.append(entity)

    def Update(self):
        super().Update()
        removing, self._removing = self._removing, []
        for entity in removing:
            if not entity.IsAlive():
                continue
            if any(not component._registered for component in entity.components):
                self._removing.append(entity)  # Try again next frame
                continue
            for rect in entity.GetComponents(RectTransformComponent):
                rect.SetParent(None)
            self.DeleteEntity(entity)
