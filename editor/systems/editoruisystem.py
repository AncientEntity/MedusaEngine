import time

import pygame

from editor import theme, ui
from editor.embeddedengine import FILE_ENTITY
from editor.inspector import Inspector
from editor.pages import PAGE_BUILD, PAGE_PREFERENCES, PAGE_SHORTCUTS, Pages
from editor.propertytext import ShortenReference
from editor.systems.gameviewsystem import GameViewSystem
from editor.textinput import IsAltPressed, IsCtrlPressed, IsShiftPressed, KeyRepeat, TextInput
from editor.ui import Row
from engine.constants import ALIGN_BOTTOMLEFT, ALIGN_CENTER, ALIGN_CENTERLEFT, ALIGN_CENTERRIGHT, ALIGN_TOPLEFT, \
    ALIGN_TOPRIGHT, MODE_EDIT, MODE_PLAY
from engine.ecs import EntitySystem, Scene
from engine.input import Input

LIST_TOP = theme.TOOLBAR_HEIGHT + 6
DOUBLE_CLICK_TIME = 0.4
ARROW_KEYS = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}


# A list to choose from, which takes the place of the inspector. Typing filters it.
class Picker:
    def __init__(self, title, items, onPick, onTyped=None):
        self.title = title
        self.items = items # [(text, value)]
        self.onPick = onPick
        self.onTyped = onTyped # If set the typed text itself is what gets chosen.
        self.filter = TextInput()

    def GetMatches(self):
        words = self.filter.text.lower().split()
        return [(text, value) for text, value in self.items if all(word in text.lower() for word in words)]


# Creates the panels around the game view, keeps them up to date, and handles the keyboard.
class EditorUISystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.scene = None
        self.inspector = None
        self.pages = None
        self._repeat = KeyRepeat()

        self.picker : Picker = None
        self.typing : TextInput = None
        self._typingKey = None
        self._onTyped = None
        self._startedFrame = 0
        self.draggedPrefab = None # Pressed in the list. Releasing it in the scene adds it, otherwise it opens.
        self._lastClick = (None, 0) # (index of the entity in the list, time)

        self._wasMousePressed = False
        self._inspected = None

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.inspector = Inspector(currentScene, self)
        self.pages = Pages(currentScene, self, self.inspector)

        # The side panels are as high as the window, with the toolbar and status bar drawn over their ends.
        left = ui.CreatePanel(currentScene, "Left Panel", theme.COLOR_PANEL, ALIGN_TOPLEFT, (theme.LEFT_WIDTH, 1))
        right = ui.CreatePanel(currentScene, "Right Panel", theme.COLOR_PANEL, ALIGN_TOPRIGHT, (theme.RIGHT_WIDTH, 1))
        toolbar = ui.CreatePanel(currentScene, "Toolbar", theme.COLOR_BAR, ALIGN_TOPLEFT, (1, theme.TOOLBAR_HEIGHT), drawOrder=50)
        status = ui.CreatePanel(currentScene, "Status Bar", theme.COLOR_BAR, ALIGN_BOTTOMLEFT, (1, theme.STATUS_HEIGHT), drawOrder=50)

        self.titleLabel = ui.CreateLabel(currentScene, "", toolbar, (12, 0), (180, 30), ALIGN_CENTERLEFT, 14)
        self.saveButton = ui.Button(currentScene, "Save", toolbar, (200, 0), (60, 28), currentScene.Save, ALIGN_CENTERLEFT)
        self.buildButton = ui.Button(currentScene, "Build", toolbar, (266, 0), (60, 28), lambda: self.TogglePage(PAGE_BUILD), ALIGN_CENTERLEFT)
        self.preferencesButton = ui.Button(currentScene, "Preferences", toolbar, (332, 0), (92, 28),
                                           lambda: self.TogglePage(PAGE_PREFERENCES), ALIGN_CENTERLEFT)
        self.playButton = ui.Button(currentScene, "Play", toolbar, (-80, 0), (76, 28), self.TogglePlay, ALIGN_CENTER)
        self.pauseButton = ui.Button(currentScene, "Pause", toolbar, (0, 0), (76, 28), self.TogglePause, ALIGN_CENTER)
        self.stepButton = ui.Button(currentScene, "Step", toolbar, (80, 0), (76, 28), currentScene.embedded.Step, ALIGN_CENTER)
        self.viewButtons = {name: ui.Button(currentScene, text, toolbar, (x, 0), (width, 28), lambda name=name: self.ToggleView(name), ALIGN_CENTERRIGHT)
                            for name, text, x, width in (("showGrid", "Grid", -240, 56), ("snapToGrid", "Snap", -178, 56),
                                                         ("showColliders", "Colliders", -98, 74))}
        self.modeLabel = ui.CreateLabel(currentScene, "", toolbar, (-12, 0), (80, 30), ALIGN_CENTERRIGHT, 14, align=ALIGN_CENTERRIGHT)

        self.sceneList = ui.RowList(currentScene, left, LIST_TOP, theme.LEFT_WIDTH, 170)
        self.inspectorList = ui.RowList(currentScene, right, LIST_TOP, theme.RIGHT_WIDTH, 136)
        self.statusLabel = ui.CreateLabel(currentScene, "", status, (12, 0), (0.95, 22), ALIGN_CENTERLEFT, 12)
        self.viewLabel = ui.CreateLabel(currentScene, "", status, (-12, 0), (200, 22), ALIGN_CENTERRIGHT, 12, align=ALIGN_CENTERRIGHT)

    def Update(self, currentScene : Scene):
        currentScene.UpdateCode()
        currentScene.RefreshSelection()
        currentScene.UpdateBuilder()
        self.UpdateInput()
        if not self.typing:
            currentScene.UpdateAutosave()
        self.UpdateScrolling()
        self.UpdateToolbar()

        # Start at the top when something else is shown
        inspected = (currentScene.embedded.openScene, currentScene.selectedKey, currentScene.selectedSystem, self.picker, currentScene.page)
        if inspected != self._inspected:
            self._inspected = inspected
            self.inspectorList.scroll = 0

        height = self.game.display.get_height() - LIST_TOP - theme.STATUS_HEIGHT
        self.sceneList.Show(self.GetSceneListRows(), height)
        self.inspectorList.Show(self.GetRightRows(), height)

    def GetRightRows(self):
        if self.picker:
            return self.GetPickerRows()
        return self.pages.GetRows() if self.scene.page else self.inspector.GetRows()

    # ---- Input ----

    def UpdateInput(self):
        # ClickSystem runs before this, so clicking a row already started typing or picked something this frame.
        isMousePressed = Input.MouseButtonPressed(0)
        if self.typing and isMousePressed and not self._wasMousePressed and self._startedFrame != self.game.frameStartTime:
            self.CommitTyping()
        self._wasMousePressed = isMousePressed
        if self.draggedPrefab and not isMousePressed:
            self.DropPrefab()

        if Input.KeyDown(pygame.K_F5):
            self.TogglePlay()
        elif Input.KeyDown(pygame.K_F6):
            self.TogglePause()
        elif Input.KeyDown(pygame.K_F7):
            self.scene.embedded.Step()
        elif Input.KeyDown(pygame.K_F1):
            self.TogglePage(PAGE_SHORTCUTS)
        elif self.typing:
            self.typing.Update()
            if Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_KP_ENTER):
                self.CommitTyping()
            elif Input.KeyDown(pygame.K_ESCAPE):
                self.CancelInput()
        elif self.picker:
            self.picker.filter.Update()
            if Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_KP_ENTER):
                if self.picker.onTyped:
                    self.Pick(self.picker.onTyped, self.picker.filter.text)
                elif self.picker.GetMatches():
                    self.Pick(self.picker.onPick, self.picker.GetMatches()[0][1])
            elif Input.KeyDown(pygame.K_ESCAPE):
                self.CancelInput()
        elif self.scene.embedded.mode == MODE_EDIT: # While playing the keyboard belongs to the game.
            self.UpdateShortcuts()

    def UpdateShortcuts(self):
        gameView = self.scene.GetSystemByClass(GameViewSystem)
        if gameView.IsDragging() or IsAltPressed():
            return # Changing the scene halfway a drag would lose the drag.
        if IsCtrlPressed():
            self.UpdateCtrlShortcuts(gameView, IsShiftPressed())
            return

        scene, preferences = self.scene, self.scene.preferences
        if Input.KeyDown(pygame.K_DELETE):
            scene.DeleteSelected()
        elif Input.KeyDown(pygame.K_ESCAPE):
            if scene.page:
                self.OpenPage(None)
            elif scene.selectedComponent:
                scene.SelectComponent(*scene.selectedComponent)
            else:
                scene.Select(None)
        elif Input.KeyDown(pygame.K_F2):
            self.inspector.RenameSelected()
        elif Input.KeyDown(pygame.K_f):
            scene.ShowSelected()
        elif Input.KeyDown(pygame.K_g):
            self.ToggleView("snapToGrid" if IsShiftPressed() else "showGrid")
        elif Input.KeyDown(pygame.K_c):
            self.ToggleView("showColliders")
        else:
            distance = preferences.Get("gridSize" if IsShiftPressed() else "nudgeDistance")
            for key, direction in ARROW_KEYS.items():
                if self._repeat.IsTriggered(key):
                    scene.MoveSelected(direction[0] * distance, direction[1] * distance)

    def UpdateCtrlShortcuts(self, gameView, isShift):
        scene = self.scene
        if Input.KeyDown(pygame.K_s):
            scene.SaveAll() if isShift else scene.Save()
        elif Input.KeyDown(pygame.K_y) or (Input.KeyDown(pygame.K_z) and isShift):
            scene.Redo()
        elif Input.KeyDown(pygame.K_z):
            scene.Undo()
        elif Input.KeyDown(pygame.K_c):
            scene.Copy()
        elif Input.KeyDown(pygame.K_x):
            scene.Cut()
        elif Input.KeyDown(pygame.K_v):
            scene.Paste(gameView.GetPastePosition() if not isShift else None)
        elif Input.KeyDown(pygame.K_d):
            scene.DuplicateSelected()
        elif Input.KeyDown(pygame.K_a):
            scene.SelectAll()
        elif Input.KeyDown(pygame.K_n):
            self.OpenNewScenePicker()
        elif Input.KeyDown(pygame.K_p):
            files = scene.GetScenes() + scene.catalog.prefabFiles
            self.OpenPicker("Open scene or prefab", [(path.split("/")[-1].split(":")[-1], path) for path in files], self.OpenScene)
        elif Input.KeyDown(pygame.K_f):
            self.OpenFindPicker()
        elif Input.KeyDown(pygame.K_r):
            scene.ReloadCode()
        elif Input.KeyDown(pygame.K_b):
            self.TogglePage(PAGE_BUILD)
        elif Input.KeyDown(pygame.K_COMMA):
            self.TogglePage(PAGE_PREFERENCES)
        elif Input.KeyDown(pygame.K_0) or Input.KeyDown(pygame.K_KP0):
            scene.embedded.SetZoom(1)

    def ToggleView(self, name):
        self.scene.SetPreference(name, not self.scene.preferences.Get(name))

    def DropPrefab(self):
        prefab, self.draggedPrefab = self.draggedPrefab, None
        gameView, mouse = self.scene.GetSystemByClass(GameViewSystem), Input.MousePosition()
        if mouse[0] < theme.LEFT_WIDTH:
            self.OpenScene(prefab)
        elif gameView.worldPosition and self.scene.CanEditEntities():
            self.scene.AddFileEntity(prefab, gameView.Snap(self.scene, gameView.worldPosition))

    def PressPrefab(self, path):
        if self.scene.CanEditEntities():
            self.draggedPrefab = path
        else:
            self.OpenScene(path)

    def OpenNewScenePicker(self):
        self.OpenPicker("New scene, type its name", [], None, self.scene.CreateScene)

    def OpenFindPicker(self):
        scene = self.scene
        def Show(key):
            scene.SelectKey(key)
            scene.ShowSelected()
        entities = [(entity.name, scene.embedded.GetEntityKey(entity)) for entity in scene.GetGameEntities()]
        self.OpenPicker("Find entity", [(name, key) for name, key in entities if key], Show)

    # Pages take the place of the inspector. page is None to show the inspector.
    def OpenPage(self, page):
        self.CancelInput()
        self.scene.page = page

    def TogglePage(self, page):
        if self.typing:
            self.CommitTyping()
        self.OpenPage(None if self.scene.page == page else page)

    def UpdateScrolling(self):
        if Input.scroll:
            mouseX = Input.MousePosition()[0]
            if mouseX < theme.LEFT_WIDTH:
                self.sceneList.Scroll(Input.scroll)
            elif mouseX > self.game.display.get_width() - theme.RIGHT_WIDTH:
                self.inspectorList.Scroll(Input.scroll)

    # onCommit gets the typed text, and raises ValueError if it isn't valid.
    def StartTyping(self, key, text, onCommit):
        if self.typing:
            self.CommitTyping()
        self.typing = TextInput(text)
        self._typingKey = key
        self._onTyped = onCommit
        self._startedFrame = self.game.frameStartTime

    def IsTypingIn(self, key):
        return self.typing is not None and self._typingKey == key

    def CommitTyping(self):
        typing, self.typing = self.typing, None
        if typing.isUntouched:
            return
        try:
            self._onTyped(typing.text)
        except ValueError as error:
            self.scene.message = str(error)

    def OpenPicker(self, title, items, onPick, onTyped=None):
        self.CancelInput()
        self.picker = Picker(title, items, onPick, onTyped)

    def Pick(self, func, value):
        self.picker = None
        func(value)

    def CancelInput(self):
        self.typing = None
        self.picker = None

    def TogglePlay(self):
        if self.typing:
            self.CommitTyping()
        self.CancelInput()
        self.scene.message = None
        embedded = self.scene.embedded
        self.scene.Play() if embedded.mode == MODE_EDIT else embedded.Stop()

    def TogglePause(self):
        self.scene.embedded.SetPaused(not self.scene.embedded.paused)

    # ---- Panels ----

    def UpdateToolbar(self):
        scene, embedded = self.scene, self.scene.embedded
        isPlaying = embedded.mode == MODE_PLAY
        ui.SetFittedText(self.titleLabel, embedded.gameName, 175)
        self.playButton.text.SetText("Stop" if isPlaying else "Play")
        self.pauseButton.text.SetText("Resume" if embedded.paused else "Pause")
        self.pauseButton.text.SetColor(theme.COLOR_TEXT if isPlaying else theme.COLOR_TEXT_DIM)
        self.stepButton.text.SetColor(theme.COLOR_TEXT if embedded.paused else theme.COLOR_TEXT_DIM)
        for name, button in self.viewButtons.items():
            button.SetColor(theme.COLOR_ROW_SELECTED if scene.preferences.Get(name) else theme.COLOR_BUTTON)
        rendering, mouse = embedded.GetRendering(), scene.GetSystemByClass(GameViewSystem).worldPosition
        position = f"{round(mouse[0])}, {round(mouse[1])}   |   " if mouse else ""
        self.viewLabel.SetText(f"{position}{round(rendering._zoom * 100)}%" if rendering and not isPlaying else "")
        self.saveButton.text.SetColor(theme.COLOR_TEXT if scene.document and scene.document.IsUnsaved() else theme.COLOR_TEXT_DIM)

        if embedded.paused:
            mode, color = "PAUSED", theme.COLOR_PAUSED
        elif isPlaying:
            mode, color = "PLAYING", theme.COLOR_PLAY
        else:
            mode, color = "EDITING", theme.COLOR_EDIT
        self.modeLabel.SetText(mode)
        self.modeLabel.SetColor(color)

        isBuilding = scene.builder.IsRunning() and not scene.builder.isServing
        self.buildButton.text.SetText("Building" if isBuilding else "Build")
        self.buildButton.text.SetColor(theme.COLOR_PAUSED if isBuilding else theme.COLOR_TEXT)

        if embedded.lastError:
            text, color = embedded.lastError, theme.COLOR_ERROR
        elif scene.message:
            text, color = scene.message, theme.COLOR_PAUSED
        elif self.draggedPrefab:
            text, color = f"Drop {ShortenReference(self.draggedPrefab)} in the scene to add it", theme.COLOR_EDIT
        elif isPlaying:
            text, color = "F5 Stop   |   F6 Pause / Resume   |   F7 Step a frame while paused", theme.COLOR_TEXT_DIM
        else:
            text = "F1 Shortcuts   |   F5 Play scene   |   Ctrl+S Save prefab   |   Ctrl+Z Undo   |   Ctrl+Y Redo" if scene.IsEditingPrefab() else \
                "F1 Shortcuts   |   F5 Play   |   Left drag: move or select   |   Right drag: move camera   |   Scroll: zoom   |   Ctrl+S Save"
            color = theme.COLOR_TEXT_DIM
        ui.SetFittedText(self.statusLabel, text, self.game.display.get_width() - 190)
        self.statusLabel.SetColor(color)

    def GetSceneListRows(self):
        scene, embedded = self.scene, self.scene.embedded
        rows = [self.GetHeaderRow("SCENES")] + [self.GetFileRow(sceneId) for sceneId in scene.GetScenes()]
        rows.append(Row("+ New scene", onClick=self.OpenNewScenePicker, color=theme.COLOR_PLAY))
        rows += [Row("", ""), self.GetHeaderRow("PREFABS")] + [self.GetFileRow(path, self.PressPrefab) for path in scene.catalog.prefabFiles]
        rows.append(Row("+ New prefab", onClick=lambda: self.OpenPicker("New prefab, type its name", [], None, scene.CreatePrefab), color=theme.COLOR_PLAY))
        if scene.IsEditingPrefab():
            return rows

        entities = scene.GetGameEntities()
        fileEntities = scene.document.data["entities"] if scene.document and embedded.mode == MODE_EDIT else []
        fromFile = set()
        rows.append(Row("", ""))
        rows.append(self.GetHeaderRow(f"ENTITIES ({len(entities)})"))
        if scene.CanEdit():
            prefabs = [("Empty entity", None)] + [(ShortenReference(prefab), prefab) for prefab in scene.catalog.prefabs]
            rows.append(Row("+ Add entity", onClick=lambda: self.OpenPicker("Add entity", prefabs, scene.AddFileEntity), color=theme.COLOR_PLAY))

        # Also lists the entities in the file that couldn't be created.
        liveEntities, selected = embedded.GetFileEntities(), set(scene.selectedIndices)
        for i, entityData in enumerate(fileEntities):
            entity = liveEntities.get(i)
            fromFile.add(entity)
            name = entity.name if entity else (entityData.get("name") or entityData.get("prefab") or "Entity")
            rows.append(Row(name, onClick=lambda i=i: self.Select(lambda: self.SelectFromList(i)),
                            color=theme.COLOR_TEXT if entity else theme.COLOR_ERROR,
                            background=theme.COLOR_ROW_SELECTED if i in selected else theme.COLOR_ROW))
        for entity in entities:
            if entity not in fromFile:
                rows.append(Row(entity.name, onClick=lambda entity=entity: self.Select(lambda: scene.Select(entity)),
                                color=theme.COLOR_TEXT_DIM if fileEntities or scene.CanEdit() else theme.COLOR_TEXT,
                                background=theme.COLOR_ROW_SELECTED if entity is scene.selectedEntity else theme.COLOR_ROW))
        return rows

    def GetHeaderRow(self, text):
        return Row(text, color=theme.COLOR_TEXT_DIM, background=theme.COLOR_ROW_HEADER)

    # For a scene or prefab
    def GetFileRow(self, sceneId, onClick=None):
        document = self.scene.GetDocument(sceneId)
        return Row(ShortenReference(sceneId) + (" *" if document and document.IsUnsaved() else ""), onClick=lambda: (onClick or self.OpenScene)(sceneId),
                   background=theme.COLOR_ROW_SELECTED if sceneId == self.scene.embedded.openScene else theme.COLOR_ROW)

    def OpenScene(self, sceneId):
        self.CancelInput()
        self.scene.OpenScene(sceneId)

    def Select(self, select):
        self.CancelInput()
        select()

    def SelectFromList(self, index):
        if IsCtrlPressed():
            self.scene.ToggleSelected(index)
        elif IsShiftPressed():
            self.scene.SelectRangeTo(index)
        else:
            self.scene.SelectKey((FILE_ENTITY, index))
            if self._lastClick[0] == index and time.time() - self._lastClick[1] < DOUBLE_CLICK_TIME:
                self.scene.ShowSelected()
            self._lastClick = (index, time.time())

    def GetPickerRows(self):
        picker = self.picker
        rows = [Row(picker.title, onRemove=self.CancelInput, color=theme.COLOR_EDIT, background=theme.COLOR_ROW_HEADER),
                Row("name" if picker.onTyped else "search", picker.filter.GetShownText(), color=theme.COLOR_TEXT_DIM,
                    background=theme.COLOR_ROW_INPUT, isTyping=True)]
        if picker.onTyped:
            return rows + [Row("Press Enter to create it", color=theme.COLOR_TEXT_DIM)]
        matches = picker.GetMatches()
        rows += [Row(text, onClick=lambda value=value: self.Pick(picker.onPick, value)) for text, value in matches]
        return rows if matches else rows + [Row("Nothing found", color=theme.COLOR_TEXT_DIM)]
