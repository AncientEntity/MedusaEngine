import pygame

from engine.constants import ALIGN_CENTERLEFT
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.keeptime.components.stackcomponent import StackComponent
from game.keeptime.constants import CELL, CellAt, CellCentre, FromTopLeft, GRID_HEIGHT, GRID_LEFT, GRID_TOP, GRID_WIDTH, INK, \
    INK_SOFT, ORDER_EFFECTS, ORDER_GROUND, ORDER_UI, RED, SCREEN_SIZE
from game.keeptime.datatypes.inkstack import InkStack
from game.keeptime.instruments import Damage, INSTRUMENTS, LEVEL_NAMES, MAX_LEVEL, Reach, TotalCost, UpgradeCost
from game.keeptime.performance import COMPOSING
from game.keeptime.prefabs.stageprefabs import CreateNote
from game.keeptime.prefabs.uiprefabs import CreateButton, CreateLabel, CreatePicture, DrawPanel
from game.keeptime.systems.clicksystem import ClickSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.soundsystem import SoundSystem

PANEL = (232, 136)


class ComposeSystem(EntitySystem):
    """Placing, upgrading and erasing instruments."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self._panel = []            # Entities of the panel for the selected note
        self._panelRect = None
        self._shown = None          # What the panel and preview were last drawn for

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._effects = currentScene.GetSystemByClass(EffectSystem)
        self._clicks = currentScene.GetSystemByClass(ClickSystem)
        self._ghost = CreatePicture(currentScene, None, 0, 0, ORDER_EFFECTS - 10, "Ghost", False)
        self._reach = CreatePicture(currentScene, None, 0, 0, ORDER_GROUND - 5, "Reach", False)

    # ---------------------------------------- What can be done

    def CanPlace(self, cell):
        return cell not in self._scene.stage.movement.pathCells and not self.NoteAt(cell)

    def NoteAt(self, cell):
        return next((note for note in self._scene.GetNotes() if (note.column, note.row) == cell), None)

    def Place(self, kind, cell):
        stage = self._scene.stage
        cost = INSTRUMENTS[kind].cost
        if stage.ink < cost or not self.CanPlace(cell):
            SoundSystem.Sound("no")
            return None
        stage.ink -= cost
        note = CreateNote(self._scene, kind, *cell)
        note.parentEntity.GetComponent(StackComponent).kick = 1.0
        SoundSystem.Sound("place")
        SoundSystem.Music(f"{'harp' if kind == 'fork' else kind}{cell[1]}", 0.6, SoundSystem.Pan(cell[0]))
        self._effects.Burst(CellCentre(*cell), INSTRUMENTS[kind].color, 8)
        if stage.ink < cost:
            stage.tool = None
        return note

    def Refund(self, note):
        """Between waves it's free to change your mind."""
        return int(TotalCost(note.kind, note.level) * (1 if self._scene.stage.phase == COMPOSING else 0.6))

    def Upgrade(self, note):
        stage = self._scene.stage
        if note.level >= MAX_LEVEL or stage.ink < UpgradeCost(note.kind, note.level):
            SoundSystem.Sound("no")
            return False
        stage.ink -= UpgradeCost(note.kind, note.level)
        note.level += 1
        stack = note.parentEntity.GetComponent(StackComponent)
        stack.stack.SetModel(f"{note.kind}{note.level}")
        stack.kick = 1.0
        SoundSystem.Sound("upgrade")
        self._effects.Burst(note.parentEntity.position, (232, 170, 60), 14)
        self._effects.Ring(note.parentEntity.position, 60, (232, 170, 60))
        return True

    def Erase(self, note):
        stage = self._scene.stage
        stage.ink += self.Refund(note)
        SoundSystem.Sound("erase")
        self._effects.Burst(note.parentEntity.position, (190, 170, 150), 10)
        self._scene.Remove(note.parentEntity)
        if stage.selected is note:
            stage.selected = None

    # ---------------------------------------- Input

    def ChooseTool(self, kind):
        stage = self._scene.stage
        if not stage.running:
            return
        stage.selected = None
        if stage.tool == kind:
            stage.tool = None
        elif stage.ink < INSTRUMENTS[kind].cost:
            stage.tool = None
            SoundSystem.Sound("no")
        else:
            stage.tool = kind

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        if not stage.running:
            if not stage.paused:
                stage.tool = stage.selected = None
            self._ghost.enabled = self._reach.enabled = False
            self.RefreshPanel(stage)
            return

        for i, kind in enumerate(stage.movement.instruments):
            if Input.KeyDown(pygame.K_1 + i):
                self.ChooseTool(kind)
        if stage.selected and Input.ActionDown("upgrade"):
            self.Upgrade(stage.selected)
        elif stage.selected and Input.ActionDown("erase"):
            self.Erase(stage.selected)

        mouse = RenderingSystem.instance.screenMousePosition
        overPanel = self._panelRect and self._panelRect.collidepoint(mouse)
        cell = CellAt(mouse) if not overPanel and not self._clicks.overButton and self._clicks.layer == 0 else None
        if self._clicks.rightClicked:
            stage.tool = stage.selected = None
        if self._clicks.leftClicked and not overPanel:
            note = self.NoteAt(cell) if cell else None
            if note:
                stage.tool = None
                stage.selected = note if note is not stage.selected else None
            elif stage.tool and cell:
                self.Place(stage.tool, cell)
            else:
                stage.selected = None

        self.ShowPreview(stage, cell)
        self.RefreshPanel(stage)

    # ---------------------------------------- Pictures

    def ShowPreview(self, stage, cell):
        """A ghost of the instrument being placed, and how far it (or the selected one) can reach."""
        self._ghost.enabled = bool(stage.tool and cell)
        if stage.tool and cell:
            allowed = self.CanPlace(cell)
            self._ghost.parentEntity.position = CellCentre(*cell)
            stack = InkStack(stage.tool + "1")
            stack.silenced = not allowed
            picture = stack.GetSprite().copy()
            picture.set_alpha(190 if allowed else 90)
            self._ghost.sprite = picture
            self._ghost.offset = [0, stack.lift]
            self.ShowReach(stage.tool, 1, cell, allowed)
        elif stage.selected:
            note = stage.selected
            self.ShowReach(note.kind, note.level, (note.column, note.row), True)
        else:
            self._reach.enabled = False

    def ShowReach(self, kind, level, cell, allowed):
        self._reach.enabled = True
        color = INSTRUMENTS[kind].color if allowed else RED
        if kind == "horn":
            surface = pygame.Surface((GRID_WIDTH + CELL, CELL), pygame.SRCALPHA)
            surface.fill(color + (60,))
            pygame.draw.rect(surface, color + (200,), surface.get_rect(), 2)
            position = [FromTopLeft(GRID_LEFT + (GRID_WIDTH + CELL) / 2, 0)[0], CellCentre(*cell)[1]]
        else:
            radius = int(Reach(kind, level, cell[1]) * CELL)
            surface = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(surface, color + (46,), (radius + 2, radius + 2), radius)
            pygame.draw.circle(surface, color + (200,), (radius + 2, radius + 2), radius, 2)
            position = CellCentre(*cell)
        self._reach.sprite = surface
        self._reach.parentEntity.position = position

    def RefreshPanel(self, stage):
        note = stage.selected
        shown = (id(note), note.level, stage.ink >= UpgradeCost(note.kind, note.level) if note.level < MAX_LEVEL else None,
                 stage.phase) if note else None
        if shown == self._shown:
            return
        self._shown = shown
        for entity in self._panel:
            self._scene.Remove(entity)
        self._panel = []
        self._panelRect = None
        if note:
            self.CreatePanel(note, stage)

    def CreatePanel(self, note, stage):
        width, height = PANEL
        x = GRID_LEFT + (note.column + 0.5) * CELL
        x = x + CELL * 0.8 + width / 2 if note.column < 10 else x - CELL * 0.8 - width / 2
        y = min(GRID_TOP + GRID_HEIGHT - height / 2, max(GRID_TOP + height / 2, GRID_TOP + (note.row + 0.5) * CELL))
        info = INSTRUMENTS[note.kind]
        left, top = x - width / 2, y - height / 2
        self._panelRect = pygame.Rect(left - SCREEN_SIZE[0] / 2, top - SCREEN_SIZE[1] / 2, width, height)
        add = lambda thing: self._panel.append(getattr(thing, "parentEntity", None) or thing)

        add(CreatePicture(self._scene, DrawPanel(width, height, border=info.color), x, y, ORDER_UI + 100))
        text = ORDER_UI + 120
        add(CreateLabel(self._scene, info.name, left + 14, top + 20, 20, info.color, ALIGN_CENTERLEFT, text, True))
        add(CreateLabel(self._scene, LEVEL_NAMES[note.level - 1], left + width - 26, top + 20, 22, INK, order=text, bold=True,
                        italic=True))
        if note.kind == "fork":
            stats = "Plays the notes to its left"
        else:
            stats = f"Damage {Damage(note.kind, note.level, note.row):.0f}"
            stats += "   Whole line" if note.kind == "horn" else f"   Reach {Reach(note.kind, note.level, note.row):.1f}"
        add(CreateLabel(self._scene, stats, left + 14, top + 44, 14, INK_SOFT, ALIGN_CENTERLEFT, text))

        if note.level < MAX_LEVEL:
            cost = UpgradeCost(note.kind, note.level)
            enough = stage.ink >= cost
            add(CreateButton(self._scene, x, top + 74, DrawPanel(width - 24, 30, (252, 222, 142) if enough else (214, 204, 186)),
                             lambda: self.Upgrade(note), 0, ORDER_UI + 110, f"Louder!  {cost} ink  [U]", 15,
                             INK if enough else INK_SOFT, quiet=True))
        else:
            add(CreateLabel(self._scene, "As loud as it gets", x, top + 74, 15, INK_SOFT, order=text, italic=True))
        add(CreateButton(self._scene, x, top + 110, DrawPanel(width - 24, 30, (240, 214, 206)), lambda: self.Erase(note), 0,
                         ORDER_UI + 110, f"Erase  +{self.Refund(note)} ink  [X]", 15, quiet=True))
